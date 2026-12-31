import { useRef, useEffect, useState } from "react";
import WaveSurfer from "wavesurfer.js";
import {
  Play,
  Pause,
  ZoomIn,
  ZoomOut,
  Mic,
  Square,
  RotateCcw,
  Upload,
  FileAudio2,
  X,
  FolderOpen,
  AudioLines,
  ShieldCheck,
} from "lucide-react";
import { formats, stamp, size } from "./api";

export function Player({
  file,
  seek,
  onTime,
}: {
  file: File;
  seek?: { at: number; end?: number };
  onTime?: (n: number) => void;
}) {
  const div = useRef<HTMLDivElement>(null),
    wave = useRef<WaveSurfer | null>(null);
  const [playing, setPlaying] = useState(false),
    [time, setTime] = useState(0),
    [duration, setDuration] = useState(0),
    [zoom, setZoom] = useState(0),
    [error, setError] = useState(false);
  const [rate, setRate] = useState(0);
  useEffect(() => {
    const w = WaveSurfer.create({
      container: div.current!,
      height: 88,
      sampleRate: 16000,
      barWidth: 2,
      barGap: 2,
      barRadius: 3,
      waveColor: "#5381b4",
      progressColor: "#1eddee",
      cursorColor: "#b999ff",
      normalize: true,
    });
    wave.current = w;
    w.on("ready", (d) => {
      setDuration(d);
      setRate(w.getDecodedData()?.sampleRate || 0);
    });
    w.on("timeupdate", (v) => {
      setTime(v);
      onTime?.(v);
    });
    w.on("play", () => setPlaying(true));
    w.on("pause", () => setPlaying(false));
    w.loadBlob(file).catch(() => setError(true));
    return () => {
      w.destroy();
    };
  }, [file]);
  useEffect(() => {
    if (seek && duration) void wave.current?.play(seek.at, seek.end);
  }, [seek, duration]);
  function magnify(dir: number) {
    const z = Math.min(6, Math.max(0, zoom + dir));
    setZoom(z);
    wave.current?.zoom((div.current!.clientWidth / duration) * 2 ** z);
  }
  return (
    <div className="player">
      <div ref={div} />
      {error ? (
        <p>
          Preview unavailable in this browser. FFmpeg can still try analysis.
        </p>
      ) : (
        <div className="row">
          <button
            aria-label={playing ? "Pause" : "Play"}
            disabled={!duration}
            className="circle"
            onClick={() => wave.current?.playPause()}
          >
            {playing ? <Pause /> : <Play />}
          </button>
          <span>
            {stamp(time)} / {stamp(duration)}
          </span>
          <small className="grow">{rate ? rate + " Hz preview" : ""}</small>
          <button
            aria-label="Zoom out"
            disabled={!zoom}
            onClick={() => magnify(-1)}
          >
            <ZoomOut />
          </button>
          <button
            aria-label="Zoom in"
            disabled={zoom === 6 || !duration}
            onClick={() => magnify(1)}
          >
            <ZoomIn />
          </button>
        </div>
      )}
    </div>
  );
}

type PickProps = {
  file?: File;
  pick: (f?: File) => void;
  fail: (s: string) => void;
  limit: number;
  seconds: number;
  record?: boolean;
};
export function Picker({
  file,
  pick,
  fail,
  limit,
  seconds,
  record,
}: PickProps) {
  const input = useRef<HTMLInputElement>(null),
    [drag, setDrag] = useState(false);
  function choose(f?: File) {
    if (!f) return;
    if (!formats.some((ext) => f.name.toUpperCase().endsWith("." + ext)))
      return fail("Unsupported file type. Select a supported audio recording.");
    if (f.size > limit || !f.size)
      return fail("Select a non-empty file up to " + size(limit));
    pick(f);
  }
  if (file)
    return (
      <div className="preview">
        <div className="row">
          <FileAudio2 className="cyan" />
          <b className="grow truncate">{file.name}</b>
          <small>{size(file.size)}</small>
          <button
            aria-label={record ? "Record again" : "Remove file"}
            onClick={() => pick()}
          >
            {record ? <RotateCcw /> : <X />}
          </button>
        </div>
        <Player key={file.name} file={file} />
      </div>
    );
  if (record) return <Recorder pick={choose} fail={fail} seconds={seconds} />;
  return (
    <div
      className={"drop " + (drag ? "drag" : "")}
      onDragOver={(e) => {
        e.preventDefault();
        setDrag(true);
      }}
      onDragLeave={() => setDrag(false)}
      onDrop={(e) => {
        e.preventDefault();
        setDrag(false);
        choose(e.dataTransfer.files[0]);
      }}
      onClick={() => input.current?.click()}
    >
      <input
        hidden
        ref={input}
        type="file"
        accept={formats.map((f) => "." + f).join(",")}
        onChange={(e) => {
          choose(e.target.files?.[0]);
          e.target.value = "";
        }}
      />
      <div className="fileart">
        <Bars />
        <div>
          <FileAudio2 strokeWidth={1.6} />
        </div>
        <Bars />
      </div>
      <h2>Drop your audio file here</h2>
      <p>or select a file from your device</p>
      <button className="primary">
        <FolderOpen />
        Browse files
      </button>
    </div>
  );
}
function Bars() {
  return (
    <div className="bars">
      {[4, 9, 5, 16, 24, 10, 16, 32, 54, 26, 12, 21, 9, 32, 16, 7].map(
        (h, i) => (
          <i key={i} style={{ height: h, opacity: 0.2 + (0.8 * i) / 16 }} />
        ),
      )}
    </div>
  );
}
export function UploadFoot({
  limit,
  seconds,
}: {
  limit: number;
  seconds: number;
}) {
  return (
    <div className="foot row">
      <div className="formats">
        {formats.map((f) => (
          <span key={f}>{f}</span>
        ))}
      </div>
      <small>
        Max {limit / 1048576} MB <em>·</em> {seconds / 60} min
      </small>
    </div>
  );
}
export function Local() {
  return (
    <div className="local row">
      <ShieldCheck />
      Audio is sent to the server for analysis. Results may be saved.
    </div>
  );
}
export function Tabs({
  record,
  navigate,
}: {
  record: boolean;
  navigate: (p: string) => void;
}) {
  return (
    <div className="tabs">
      <button aria-pressed={!record} onClick={() => navigate("analyze")}>
        <Upload />
        Upload audio
      </button>
      <button aria-pressed={record} onClick={() => navigate("record")}>
        <Mic />
        Record live
      </button>
    </div>
  );
}
function Recorder({
  pick,
  fail,
  seconds,
}: Pick<PickProps, "pick" | "fail" | "seconds">) {
  const mic = useRef<MediaRecorder | null>(null),
    canvas = useRef<HTMLCanvasElement>(null),
    alive = useRef(true);
  const [state, set] = useState("idle"),
    [ms, tick] = useState(0);
  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
      if (mic.current?.state && mic.current.state !== "inactive")
        mic.current.stop();
      mic.current?.stream.getTracks().forEach((t) => t.stop());
    };
  }, []);
  async function begin() {
    set("waiting");
    let stream: MediaStream | undefined;
    try {
      stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          echoCancellation: false,
          noiseSuppression: false,
          autoGainControl: false,
        },
      });
      if (!alive.current) {
        stream.getTracks().forEach((t) => t.stop());
        return;
      }
      const r = new MediaRecorder(stream),
        chunks: Blob[] = [];
      mic.current = r;
      const ctx = new AudioContext(),
        a = ctx.createAnalyser(),
        samples = new Uint8Array(1024);
      ctx.createMediaStreamSource(stream).connect(a);
      const c = canvas.current!.getContext("2d")!;
      let last = performance.now(),
        elapsed = 0;
      function draw() {
        if (r.state === "inactive") return;
        const now = performance.now();
        if (r.state === "recording") {
          elapsed += now - last;
          tick(elapsed);
          a.getByteTimeDomainData(samples);
          c.clearRect(0, 0, 800, 100);
          c.strokeStyle = "#19d9f6";
          c.lineWidth = 2;
          c.beginPath();
          samples.forEach((v, i) =>
            c.lineTo((i * 800) / 1024, 50 + (v - 128) * 0.7),
          );
          c.stroke();
        }
        last = now;
        if (elapsed > seconds * 1000 - 400) r.stop();
        else requestAnimationFrame(draw);
      }
      r.ondataavailable = (e) => chunks.push(e.data);
      r.onstop = () => {
        void ctx.close();
        r.stream.getTracks().forEach((t) => t.stop());
        if (alive.current) {
          set("idle");
          pick(
            new File(
              chunks,
              "Recording-" +
                Date.now() +
                (r.mimeType.includes("mp4")
                  ? ".m4a"
                  : r.mimeType.includes("ogg")
                    ? ".ogg"
                    : ".webm"),
              { type: r.mimeType },
            ),
          );
        }
      };
      r.start();
      set("recording");
      draw();
    } catch {
      stream?.getTracks().forEach((t) => t.stop());
      fail("Enable microphone access on localhost and try again.");
      set("idle");
    }
  }
  return (
    <div className="drop recorder">
      <AudioLines className="cyan" />
      <h2>{stamp(ms / 1000)}</h2>
      <canvas width="800" height="100" ref={canvas} />
      {state === "idle" || state === "waiting" ? (
        <>
          <p>Allow microphone access to record on this device.</p>
          <button
            className="primary"
            disabled={state === "waiting"}
            onClick={begin}
          >
            <Mic />
            Start recording
          </button>
        </>
      ) : (
        <div className="row">
          <button
            className="secondary"
            onClick={() => {
              const r = mic.current!;
              if (r.state === "paused") r.resume();
              else r.pause();
              set(r.state);
            }}
          >
            {state === "paused" ? "Resume" : "Pause"}
          </button>
          <button className="primary" onClick={() => mic.current?.stop()}>
            <Square />
            Stop
          </button>
        </div>
      )}
    </div>
  );
}
