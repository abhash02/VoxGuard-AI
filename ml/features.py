import librosa
import numpy as np

from .audio import SR, pitch


def mel(x):
    spec = librosa.feature.melspectrogram(y=x, sr=SR, n_fft=512, hop_length=160, n_mels=64, power=2)
    image = librosa.power_to_db(spec, ref=np.max)
    # Fixed input geometry for stacked CNN batches.
    return (
        np.pad(image[:, :400], ((0, 0), (0, max(0, 400 - image.shape[1]))), constant_values=-80)
        / 80
    )


def features(x):
    mag = abs(librosa.stft(x, n_fft=1024, hop_length=256))
    spec = dict(S=mag, sr=SR)
    mfcc = librosa.feature.mfcc(y=x, sr=SR, n_mfcc=20, n_fft=512, hop_length=256)
    f = librosa.feature
    arrays = dict(
        mfcc=mfcc,
        delta=f.delta(mfcc),
        delta2=f.delta(mfcc, order=2),
        centroid=f.spectral_centroid(**spec),
        bandwidth=f.spectral_bandwidth(**spec),
        rolloff=f.spectral_rolloff(**spec),
        contrast=f.spectral_contrast(**spec),
        zcr=f.zero_crossing_rate(x),
        rms=f.rms(y=x),
        flatness=f.spectral_flatness(S=mag),
    )
    out = {}
    for name, arr in arrays.items():
        for i, row in enumerate(arr):
            out[f"{name}_{i}_mean"] = row.mean()
            out[f"{name}_{i}_sd"] = row.std()
    f0 = np.array(
        [pitch(frame) for frame in librosa.util.frame(x, frame_length=1024, hop_length=320).T]
    )
    voiced = f0[f0 > 0]
    out.update(
        pitch_mean=voiced.mean() if voiced.size else 0,
        pitch_sd=voiced.std() if voiced.size else 0,
        voiced_fraction=voiced.size / len(f0),
    )
    return out
