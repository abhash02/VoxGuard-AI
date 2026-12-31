"""Bounded local decoding and measurements shared by serving and experiments."""

import base64
import io
import json
import os
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import webrtcvad
from PIL import Image
from scipy.signal import find_peaks

SR = 16000
FORMATS = {
    "wav": ("wav",),
    "mp3": ("mp3",),
    "flac": ("flac",),
    "ogg": ("ogg",),
    "m4a": ("mov", "m4a"),
    "webm": ("webm",),
}
MAX_BYTES = int(os.getenv("VOX_MAX_MB", "32")) * 1024**2
LIMIT = int(os.getenv("VOX_SECONDS", "45" if os.getenv("RENDER") == "true" else "300"))
PREFIX = [
    "-v",
    "error",
    "-protocol_whitelist",
    "file",
    "-format_whitelist",
    "wav,mp3,flac,ogg,mov,matroska,webm",
    "-threads",
    "1",
]


class InvalidAudio(ValueError):
    pass


def command(args, timeout=40):
    try:
        return subprocess.run(
            args,
            check=True,
            capture_output=True,
            timeout=timeout,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        ).stdout
    except (subprocess.SubprocessError, OSError) as exc:
        raise InvalidAudio(
            "Cannot decode this recording. Check the file and FFmpeg installation."
        ) from exc


def decode(path, extension=None):
    ext = extension or Path(path).suffix.lower()[1:]
    if ext not in FORMATS:
        raise InvalidAudio("Choose WAV, MP3, FLAC, OGG, WEBM or M4A.")
    if ext == "flac" and extension is None:
        # Fast path for curated 16 kHz training FLACs only, never user uploads.
        import soundfile as sf

        with sf.SoundFile(path) as audio:
            if (
                audio.format == "FLAC"
                and audio.samplerate == SR
                and audio.channels == 1
                and SR // 10 <= len(audio) <= LIMIT * SR
            ):
                return audio.read(dtype="float32"), SR, 1
    raw = command(
        [
            "ffprobe",
            *PREFIX,
            "-show_entries",
            "format=format_name:stream=codec_type,sample_rate,channels",
            "-of",
            "json",
            str(path),
        ]
    )
    info = json.loads(raw)
    streams = info.get("streams", [])
    if (
        not set(info["format"]["format_name"].split(",")) & set(FORMATS[ext])
        or len(streams) != 1
        or streams[0]["codec_type"] != "audio"
    ):
        raise InvalidAudio("Expected one audio stream matching the file extension.")
    data = command(
        [
            "ffmpeg",
            "-nostdin",
            "-xerror",
            *PREFIX,
            "-i",
            str(path),
            "-t",
            str(LIMIT + 0.2),
            "-ac",
            "1",
            "-ar",
            str(SR),
            "-f",
            "f32le",
            "pipe:1",
        ]
    )
    wave = np.frombuffer(data, dtype="<f4")
    if len(wave) > SR * LIMIT:
        raise InvalidAudio(f"Recording exceeds {LIMIT} seconds.")
    if len(wave) < SR // 10 or not np.isfinite(wave).all() or np.max(np.abs(wave)) > 10:
        raise InvalidAudio("Empty, damaged or extremely short audio.")
    return wave, int(streams[0]["sample_rate"]), int(streams[0]["channels"])


def unpack(data, ext):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "input.bin"
        path.write_bytes(data)
        return decode(path, ext)


def db(value):
    return 20 * np.log10(np.maximum(value, 1e-6))


def activity(wave):
    frames = wave[: len(wave) // 480 * 480].reshape(-1, 480)
    vad = webrtcvad.Vad(2)
    pcm = (np.clip(frames, -1, 1) * 32767).astype("<i2")
    levels = db(np.sqrt(np.mean(frames**2, axis=1)))
    flags = np.array([vad.is_speech(row.tobytes(), SR) for row in pcm]) & (levels > -55)
    noise = np.percentile(levels[~flags], 50) if (~flags).sum() > 5 else np.percentile(levels, 10)
    speech = round(float(flags.sum() * 0.03), 2)
    clipping = float(np.mean(abs(wave) >= 0.999))
    issues = []
    if speech < 1:
        issues.append("Less than one second of detectable speech")
    if clipping > 0.03:
        issues.append("Severe clipping")
    return flags, dict(
        speech=speech,
        noise=round(float(noise), 1),
        clipping=round(100 * clipping, 2),
        rms=round(float(db(np.sqrt(np.mean(wave**2)))), 1),
        issues=issues,
    )


def windows(wave, flags):
    width = min(len(wave), 4 * SR)
    starts = list(range(0, len(wave) - width + 1, 2 * SR))
    if starts[-1] + width < len(wave):
        starts.append(len(wave) - width)
    for i in starts:
        if flags[i // 480 : (i + width) // 480].sum() >= 25:
            yield i, wave[i : i + width]


def pitch(frame):
    x = frame - frame.mean()
    ac = np.fft.irfft(abs(np.fft.rfft(x, n=2048)) ** 2)[:260]
    peaks = find_peaks(ac)[0]
    peaks = peaks[peaks >= 40]
    if not peaks.size or ac[0] < 0.001:
        return 0.0
    lag = peaks[np.argmax(ac[peaks])]
    return round(SR / float(lag), 1) if ac[lag] > 0.35 * ac[0] else 0.0


def hosted_mel_filter():
    """Slaney-normalized 80-band mel filter, equivalent to librosa defaults."""
    fft_hz = np.fft.rfftfreq(1024, 1 / SR)
    logstep = np.log(6.4) / 27
    max_mel = 15 + np.log((SR / 2) / 1000) / logstep
    mel = np.linspace(0, max_mel, 82)
    hz = mel * (200 / 3)
    log_region = mel >= 15
    hz[log_region] = 1000 * np.exp(logstep * (mel[log_region] - 15))
    spacing = np.diff(hz)
    ramps = hz[:, None] - fft_hz[None, :]
    weights = np.maximum(
        0, np.minimum(-ramps[:-2] / spacing[:-1, None],
                      ramps[2:] / spacing[1:, None])
    ).astype(np.float32)
    weights *= (2 / (hz[2:] - hz[:-2]))[:, None]
    return weights


def visual(wave, flags):
    if os.getenv("RENDER") == "true":
        mel_filter = hosted_mel_filter()
    else:
        import librosa

        mel_filter = librosa.filters.mel(sr=SR, n_fft=1024, n_mels=80)

    # Bound visualization memory, even for long files.
    offsets = np.linspace(0, len(wave) - 1, min(720, 1 + len(wave) // 160), dtype=int)
    frames = np.lib.stride_tricks.sliding_window_view(np.pad(wave, (512, 512)), 1024)[offsets]
    mag = abs(np.fft.rfft(frames * np.hanning(1024), axis=1))
    power = mel_filter @ (mag.T**2)
    scale = np.clip(1 + (db(np.sqrt(power)) - db(max(np.sqrt(power.max()), 0.001))) / 75, 0, 1)
    palette = np.array(
        [
            [8, 14, 33],
            [34, 33, 97],
            [111, 70, 201],
            [38, 174, 243],
            [111, 255, 235],
            [255, 240, 183],
        ]
    )
    rgb = np.stack(
        [np.interp(scale[::-1], np.linspace(0, 1, len(palette)), c) for c in palette.T], axis=-1
    )
    buf = io.BytesIO()
    Image.fromarray(rgb.astype("uint8")).save(buf, format="PNG")
    return dict(
        mel=base64.b64encode(buf.getvalue()).decode(),
        peaks=[round(float(np.max(abs(a))), 4) for a in np.array_split(wave, 600)],
        pitch=[
            pitch(f) if flags[min(t // 480, len(flags) - 1)] else 0
            for t, f in zip(offsets, frames, strict=False)
        ],
        energy=db(np.sqrt(np.mean(frames**2, axis=1))).round(1).tolist(),
        spectrum=db(mag.mean(axis=0) / 512).round(1).tolist(),
    )
