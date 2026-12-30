import { useEffect, useState } from "react";
import {
  ArrowRight,
  FileAudio2,
  Trash2,
  FileDown,
  History,
  ArrowUpRight,
  Mic,
  Upload,
  ShieldCheck,
  Search,
  ChartSpline,
} from "lucide-react";
import {
  PieChart,
  Pie,
  Cell,
  ResponsiveContainer,
  AreaChart,
  Area,
  Tooltip,
  XAxis,
  YAxis,
  LineChart,
  Line,
  CartesianGrid,
} from "recharts";
import { api, type Metric, type Stats, type Row, score, tone, go } from "./api";

export function Rows({
  rows,
  remove,
}: {
  rows: Row[];
  remove?: (id: string) => void;
}) {
  return (
    <div>
      {!rows.length ? (
        <div className="empty">
          <FileAudio2 />
          {remove ? "No matching analyses" : "Your analyses will appear here"}
        </div>
      ) : (
        rows.map((r) => (
          <div className="entry row" key={r.id}>
            <button className="grow row" onClick={() => go("results/" + r.id)}>
              <FileAudio2 className="cyan" />
              <div className="grow truncate">
                <b>{r.filename}</b>
                <small>
                  {new Date(r.created).toLocaleString()} · {r.duration}s
                </small>
              </div>
              <span className={tone(r.prediction)}>{r.prediction}</span>
              <b>{score(r.score)}</b>
              <ArrowUpRight />
            </button>
            {remove && (
              <>
                <a aria-label="Download PDF" href={"/api/report/" + r.id}>
                  <FileDown />
                </a>
                <button
                  aria-label="Delete analysis"
                  onClick={() => remove(r.id)}
                >
                  <Trash2 />
                </button>
              </>
            )}
          </div>
        ))
      )}
    </div>
  );
}
export function Recent({ stats }: { stats?: Stats }) {
  return (
    <section className="recent">
      <div className="row between">
        <h3>
          <History />
          Recent analyses
        </h3>
        <a href="#history">
          View all <ArrowRight />
        </a>
      </div>
      {stats ? <Rows rows={stats.recent} /> : <div className="skeleton" />}
    </section>
  );
}
export function Archive({ notify }: { notify: (s: string) => void }) {
  const [rows, set] = useState<Row[]>(),
    [q, search] = useState(""),
    [filter, select] = useState(""),
    [sort, order] = useState("Newest");
  function refresh() {
    api<Row[]>("history")
      .then(set)
      .catch((e) => notify(e.message));
  }
  useEffect(refresh, []);
  async function remove(id: string) {
    if (
      !confirm(
        id ? "Delete this analysis?" : "Permanently clear all saved analyses?",
      )
    )
      return;
    try {
      await api("history" + (id ? "/" + id : "?confirm=true"), "DELETE");
      refresh();
      notify("History updated");
    } catch {
      notify("Could not remove history");
    }
  }
  const found = rows?.filter(
    (r) =>
      (!filter || r.prediction === filter) &&
      (r.filename + " " + r.id).toLowerCase().includes(q.toLowerCase()),
  );
  if (sort === "Oldest") found?.reverse();
  if (sort === "AI score")
    found?.sort((a, b) => (b.score ?? -1) - (a.score ?? -1));
  return (
    <section>
      <div className="row wrap">
        <label className="search row grow">
          <Search />
          <input
            placeholder="Search filename or ID"
            value={q}
            onChange={(e) => search(e.target.value)}
          />
        </label>
        <select
          aria-label="Prediction filter"
          onChange={(e) => select(e.target.value)}
        >
          <option value="">All predictions</option>
          {Array.from(new Set(rows?.map((r) => r.prediction))).map((x) => (
            <option key={x}>{x}</option>
          ))}
        </select>
        <select aria-label="Sort" onChange={(e) => order(e.target.value)}>
          {["Newest", "Oldest", "AI score"].map((x) => (
            <option key={x}>{x}</option>
          ))}
        </select>
        <a className="secondary" href="/api/export/csv">
          <FileDown />
          Export CSV
        </a>
        <button
          className="secondary red"
          disabled={!rows?.length}
          onClick={() => remove("")}
        >
          Clear history
        </button>
      </div>
      {found ? (
        <Rows rows={found} remove={remove} />
      ) : (
        <div className="skeleton" />
      )}
    </section>
  );
}
const colors = ["#3bdfa0", "#fb7383", "#ffc164", "#9991ff"];
export function Dashboard({
  stats,
  ready,
}: {
  stats?: Stats;
  ready?: boolean;
}) {
  if (!stats) return <p>Waiting for database…</p>;
  const slices = Object.entries(stats.counts).map(([name, value]) => ({
    name,
    value,
  }));
  return (
    <>
      <section className="row wrap">
        <div className="grow">
          <h3>{stats.total} saved analyses</h3>
          <small>Local model {ready ? "online" : "unavailable"}</small>
        </div>
        <a className="primary" href="#analyze">
          <Upload />
          Upload audio
        </a>
        <a className="secondary" href="#record">
          <Mic />
          Start recording
        </a>
      </section>
      <div className="cols">
        <section>
          <h3>Detection distribution</h3>
          <div className="row wrap distribution">
            {stats.total > 0 && (
              <PieChart width={148} height={160}>
                <Pie
                  data={slices}
                  dataKey="value"
                  innerRadius={46}
                  outerRadius={70}
                >
                  {slices.map((s, i) => (
                    <Cell key={i} fill={colors[i]} stroke="none" />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            )}
            <div className="grow">
              {slices.map((s, i) => (
                <div key={i} className="row between impact">
                  <span style={{ color: colors[i] }}>{s.name}</span>
                  <b>{s.value}</b>
                </div>
              ))}
            </div>
          </div>
        </section>
        <section>
          <h3>7-day activity · UTC</h3>
          <ResponsiveContainer width="100%" height={180}>
            <AreaChart data={stats.activity}>
              <XAxis dataKey="date" tickFormatter={(v) => v.slice(5)} />
              <YAxis width={30} allowDecimals={false} />
              <Tooltip />
              <Area dataKey="count" fill="#00d4ff33" stroke="#00d4ff" />
            </AreaChart>
          </ResponsiveContainer>
        </section>
      </div>
      <Recent stats={stats} />
    </>
  );
}
export function Performance() {
  const [items, set] = useState<Metric[]>(),
    [index, select] = useState(0),
    [error, fail] = useState(false);
  useEffect(() => {
    api<Metric[]>("metrics")
      .then(set)
      .catch(() => fail(true));
  }, []);
  if (error) return <p>Could not load evaluation files.</p>;
  if (!items) return <div className="skeleton" />;
  const m = items[index];
  if (!m)
    return (
      <section>
        No evaluation runs saved yet. Run a labeled test to populate these
        charts.
      </section>
    );
  return (
    <>
      <section>
        <div className="row between wrap">
          <h3>
            <ChartSpline />
            {m.model}
          </h3>
          <select
            aria-label="Evaluation"
            onChange={(e) => select(+e.target.value)}
          >
            {items.map((it, i) => (
              <option key={i} value={i}>
                {it.title}
              </option>
            ))}
          </select>
        </div>
        <p>{m.note}</p>
        <p>
          {m.n} scored files · positive class is synthetic · binary threshold{" "}
          {score(m.threshold)} · abstention band ±{score(m.margin)}. Coverage
          and selective accuracy apply the band. Other metrics use all scored
          files.
        </p>
        <div className="keygrid">
          {Object.entries(m.values).map(([k, v]) => (
            <div key={k}>
              <small>{k}</small>
              <b>{score(v)}</b>
            </div>
          ))}
        </div>
      </section>
      <div className="cols">
        <section>
          <h3>Confusion matrix</h3>
          <table>
            <thead>
              <tr>
                <th>Actual ↓</th>
                <th>Predicted real</th>
                <th>Predicted AI</th>
              </tr>
            </thead>
            <tbody>
              {m.matrix.map((row, i) => (
                <tr key={i}>
                  <th>{i ? "AI" : "Real"}</th>
                  {row.map((n, j) => (
                    <td className={i === j ? "green" : "red"} key={j}>
                      {n}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </section>
        {Object.entries(m.curves).map(([k, line]) => (
          <section key={k}>
            <h3>{k}</h3>
            <small>
              {k === "ROC"
                ? "False positive rate → True positive rate"
                : k === "Calibration"
                  ? "Mean score → Observed synthetic fraction"
                  : "Recall → Precision"}
            </small>
            <ResponsiveContainer width="100%" height={200}>
              <LineChart data={line} margin={{ top: 12, right: 15 }}>
                <CartesianGrid stroke="#56648255" />
                <XAxis dataKey="x" type="number" domain={[0, 1]} />
                <YAxis width={40} domain={[0, 1]} />
                <Tooltip />
                <Line
                  dataKey="y"
                  stroke="#00cce5"
                  strokeWidth={2}
                  dot={{ r: 2 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </section>
        ))}
      </div>
      <section>
        <h3>Evaluation groups</h3>
        <div className="overflow-x-auto">
          <table>
            <thead>
              <tr>
                <th>Group</th>
                <th>Files</th>
                <th>Accuracy</th>
                <th>FPR</th>
                <th>FNR</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(m.groups).map(([k, v]) => (
                <tr key={k}>
                  <td>{k}</td>
                  <td>{v.n}</td>
                  <td>{score(v.Accuracy)}</td>
                  <td>{score(v.FPR)}</td>
                  <td>{score(v.FNR)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}
export function Info({ page }: { page: string }) {
  return (
    <section className="prose">
      <h2>
        <ShieldCheck /> VoxGuard AI
      </h2>
      <p>Intelligent AI-Generated Voice and Audio Deepfake Detection System</p>
      {page === "home" && (
        <>
          <h3>Explore a recording</h3>
          <p>
            Inspect speech, test a second recording and review the evidence
            behind each estimate.
          </p>
          <div className="row wrap">
            <a href="#analyze" className="primary">
              Analyze audio <ArrowRight />
            </a>
            <a href="#guide" className="secondary">
              How it works
            </a>
          </div>
        </>
      )}
      {page === "guide" &&
        [
          [
            "01 · Check the recording",
            "Upload one audio track or use the microphone. FFmpeg converts the signal to mono at 16 kHz. WebRTC checks for speech. Very short or clipped samples can produce no decision.",
          ],
          [
            "02 · Score speech",
            "The default Wav2Vec2 speech classifier examines up to four seconds at a time. It estimates synthetic speech, including possible clones, without identifying speakers or proving cloning.",
          ],
          [
            "03 · Inspect evidence",
            "The app averages overlapping window scores. The amber band indicates uncertainty. Play a segment and compare its signal with the others. Muting each quarter measures sensitivity to that region.",
          ],
          [
            "04 · Verify independently",
            "Request the original recording and confirm its source through an independent channel. Never rely solely on a detector to accuse someone.",
          ],
        ].map(([title, body]) => (
          <div key={title}>
            <h3>{title}</h3>
            <p>{body}</p>
          </div>
        ))}
      {page === "about" && (
        <>
          <h3>Final-year research project</h3>
          <p>
            Compare classical acoustic features, log-Mel CNNs and pretrained
            speech representations under speaker and recording changes. Check
            the performance page for local evaluation results.
          </p>
          <a
            href="https://huggingface.co/mo-thecreator/Deepfake-audio-detection"
            target="_blank"
            rel="noreferrer"
          >
            Default model card ↗
          </a>
        </>
      )}
      <h3>Research limitations</h3>
      <p>
        English and Hindi results are exploratory. Hindi performance was weak in
        the IndicTTS pilot. Hinglish evaluation is pending. Unseen generators,
        noise, microphones and codecs can produce confident mistakes.
      </p>
      <a href="#performance">Review model performance →</a>
    </section>
  );
}
