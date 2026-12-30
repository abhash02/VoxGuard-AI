import { useState } from "react";
import { Download, Play, Clock, ChartNoAxesCombined } from "lucide-react";
import { type Result, score, size, tone } from "./api";
import { Player } from "./Audio";

function Graph({
  data,
  at = 0,
  bars = false,
}: {
  data: number[];
  at?: number;
  bars?: boolean;
}) {
  const min = Math.min(...data, 0),
    max = Math.max(...data);
  const points = data.map((v, i) => [
    (i * 1000) / (data.length - 1),
    92 - ((v - min) * 84) / (max - min || 1),
  ]);
  return (
    <svg
      viewBox="0 0 1000 100"
      preserveAspectRatio="none"
      className="signal"
      role="img"
      aria-label="Audio graph"
    >
      {bars ? (
        points.map(([x, y], i) => (
          <path
            key={i}
            d={"M" + x + " " + y / 2 + "V" + (100 - y / 2)}
            stroke="#27dafa"
          />
        ))
      ) : (
        <polyline
          points={points.map((p) => p.join(",")).join(" ")}
          fill="none"
          stroke="#4cdcef"
          strokeWidth="2"
        />
      )}
      {!!at && (
        <path d={"M" + at * 1000 + " 0V100"} stroke="white" strokeWidth="3" />
      )}
    </svg>
  );
}
export function Analysis({ r, file }: { r: Result; file?: File }) {
  const [seek, jump] = useState<{ at: number; end?: number }>(),
    [time, setTime] = useState(0);
  const q = r.quality,
    v = r.visual,
    m = r.model,
    x = r.sensitivity;
  const position = time / r.duration;
  const click = (e: React.MouseEvent<HTMLDivElement>) => {
    if (file) {
      const b = e.currentTarget.getBoundingClientRect();
      jump({ at: ((e.clientX - b.left) / b.width) * r.duration });
    }
  };
  return (
    <article className="analysis">
      <section>
        <div className="row between">
          <b className="truncate">{r.filename}</b>
          <a
            className="secondary"
            download={"VoxGuard-" + r.id + ".pdf"}
            href={
              r.pdf
                ? "data:application/pdf;base64," + r.pdf
                : "/api/report/" + r.id
            }
          >
            <Download />
            PDF
          </a>
        </div>
        <small>
          {r.duration} s · {size(r.size)} · {r.rate} Hz · {r.channels} ch ·{" "}
          {new Date(r.created).toLocaleString()}
        </small>
        <h2 className={tone(r.prediction)}>{r.prediction}</h2>
        {m.name === "wav2vec2" && (
          <p className="amber">
            Use caution with noise and Hindi speech. This model struggled in
            both pilots. Hinglish remains untested.
          </p>
        )}
        {m.message && <p className="amber">{m.message}</p>}
        <div className="row between">
          <span>AI score</span>
          <strong>{score(r.score)}</strong>
        </div>
        {r.score != null && (
          <div className="meter">
            <i style={{ width: r.score * 100 + "%" }} />
          </div>
        )}
        <p>
          {m.calibrated
            ? "Calibrated on validation recordings"
            : "Uncalibrated score"}{" "}
          · higher favors synthetic speech. Threshold {score(m.threshold)} ±{" "}
          {score(m.margin)}. This score does not measure accuracy.
        </p>
        <div className="row tags">
          <span>
            {m.name} · {m.version}
          </span>
          <span>
            <Clock />
            {r.elapsed} s
          </span>
        </div>
      </section>
      <section>
        <h3>Signal quality</h3>
        <div className="keygrid">
          {Object.entries({
            Speech: q.speech + " s",
            "Noise estimate": q.noise + " dBFS",
            Clipping: q.clipping + "%",
            RMS: q.rms + " dBFS",
          }).map(([k, val]) => (
            <div key={k}>
              <small>{k}</small>
              <b>{val}</b>
            </div>
          ))}
        </div>
        <p>
          {q.issues.join(" · ") ||
            "Passed speech duration and clipping checks."}
        </p>
      </section>
      <section>
        <h3>Waveform</h3>
        {file ? (
          <Player file={file} seek={seek} onTime={setTime} />
        ) : (
          <>
            <Graph data={v.peaks} bars />
            <small>Playback ended with the original session.</small>
          </>
        )}
        <h3>
          Mel spectrogram <small>0 – 8 kHz</small>
        </h3>
        <div className={file ? "interactive" : ""} onClick={click}>
          <div className="mel">
            <img
              src={"data:image/png;base64," + v.mel}
              alt="Mel spectrogram, time left to right, higher frequencies at top"
            />
            <i style={{ left: position * 100 + "%" }} />
          </div>
          <h3>
            Pitch contour <small>0 – {Math.max(...v.pitch)} Hz</small>
          </h3>
          <Graph data={v.pitch} at={position} />
          <h3>
            Energy{" "}
            <small>
              {Math.min(...v.energy).toFixed(1)} to{" "}
              {Math.max(...v.energy).toFixed(1)} dBFS
            </small>
          </h3>
          <Graph data={v.energy} at={position} />
          <div className="between row">
            <small>0 s</small>
            <small>{r.duration} s</small>
          </div>
        </div>
        <h3>
          Average spectrum <small>Relative dB</small>
        </h3>
        <Graph data={v.spectrum} />
        <div className="row between">
          <small>0 Hz</small>
          <small>8 kHz</small>
        </div>
      </section>
      {r.segments.length > 0 && (
        <section>
          <h3>Segment estimates</h3>
          <p>Overlapping speech windows. Gaps indicate skipped audio.</p>
          <div className="timeline">
            {r.segments.map((s, i) => (
              <button
                key={i}
                disabled={!file}
                aria-label={"Play at " + s.start}
                className={tone(s.prediction)}
                onClick={() => jump({ at: s.start, end: s.end })}
                style={{
                  left: (s.start / r.duration) * 100 + "%",
                  width: ((s.end - s.start) / r.duration) * 100 + "%",
                  top: (i % 3) * 12,
                }}
              />
            ))}
            <i style={{ left: position * 100 + "%" }} />
          </div>
          <div className="segments">
            {r.segments.map((s, i) => (
              <button
                key={i}
                className={
                  "row " +
                  (time >= s.start && time < s.end && time > 0 ? "current" : "")
                }
                disabled={!file}
                onClick={() => jump({ at: s.start, end: s.end })}
              >
                {file && <Play />}
                {s.start.toFixed(1)} – {s.end.toFixed(1)} s
                <span className={"grow " + tone(s.prediction)}>
                  {s.prediction}
                </span>
                {score(s.score)}
              </button>
            ))}
          </div>
        </section>
      )}
      {x && (
        <section>
          <h3>
            <ChartNoAxesCombined /> Occlusion sensitivity
          </h3>
          <p>
            Change in AI score when each quarter of the highest-scoring window
            is muted. Positive values mean muting lowered the score. Silence can
            itself influence the model.
          </p>
          {x.changes.map((v, i) => (
            <div className="row between impact" key={i}>
              <span>
                {(x.start + (i * (x.end - x.start)) / 4).toFixed(2)} –{" "}
                {(x.start + ((i + 1) * (x.end - x.start)) / 4).toFixed(2)} s
              </span>
              <b>
                {v > 0 ? "+" : ""}
                {v.toFixed(5)}
              </b>
            </div>
          ))}
        </section>
      )}

      <small>
        Detection is probabilistic. Language, new generators and recording
        quality can affect results. Never use a score alone to accuse someone.
      </small>
    </article>
  );
}
