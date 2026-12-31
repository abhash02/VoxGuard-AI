import { useState, useEffect, lazy, Suspense } from "react";
import { createRoot } from "react-dom/client";
import { motion } from "framer-motion";
import {
  AudioLines,
  LayoutDashboard,
  Columns2,
  History,
  ChartNoAxesCombined,
  Settings,
  Menu,
  X,
  ArrowRight,
  LoaderCircle,
  CircleHelp,
  ShieldCheck,
  Plus,
  LockKeyhole,
} from "lucide-react";
import "@fontsource-variable/inter";
import "@fontsource-variable/manrope";
import {
  type Result,
  type Stats,
  type Model,
  api,
  pages,
  go,
  upload,
} from "./api";
import { Picker, Tabs, UploadFoot, Local } from "./Audio";
import { Analysis } from "./Results";
import "./style.css";

const sections = () => import("./Pages");
const Recent = lazy(() => sections().then((x) => ({ default: x.Recent })));
const Dashboard = lazy(() =>
  sections().then((x) => ({ default: x.Dashboard })),
);
const Archive = lazy(() => sections().then((x) => ({ default: x.Archive })));
const Performance = lazy(() =>
  sections().then((x) => ({ default: x.Performance })),
);
const Info = lazy(() => sections().then((x) => ({ default: x.Info })));
const nav = [
  ["analyze", "Analyze", AudioLines],
  ["dashboard", "Dashboard", LayoutDashboard],
  ["compare", "Compare", Columns2],
  ["history", "History", History],
  ["performance", "Performance", ChartNoAxesCombined],
] as const;
const titles: Record<string, string> = {
  dashboard: "Dashboard",
  history: "Detection history",
  compare: "Compare audio",
  performance: "Model performance",
  guide: "How it works",
  about: "About project",
  settings: "Settings",
  home: "Voice intelligence",
  results: "Analysis results",
};
function Ribbon({ side }: { side: string }) {
  const paths = Array.from({ length: 34 }, (_, j) => {
    const b = j / 33;
    return Array.from({ length: 210 }, (_, i) => {
      const x = i * 2;
      const y =
        125 +
        (Math.sin(i / 19 + b * 2.7) * 53 +
          Math.sin(i / 35 - b * 2.9) * 32 +
          Math.cos(i / 11 + b) * 10) *
          (1 - i / 240) +
        b * 10;
      return x + "," + y.toFixed(2);
    }).join(" ");
  });
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 420 250"
      preserveAspectRatio="none"
      className={"ribbon " + side}
    >
      <defs>
        <linearGradient id={side}>
          <stop stopColor="currentColor" />
          <stop offset=".56" stopColor="currentColor" stopOpacity=".66" />
          <stop offset="1" stopColor="currentColor" stopOpacity="0" />
        </linearGradient>
      </defs>
      {paths.map((p, i) => (
        <polyline
          key={i}
          points={p}
          fill="none"
          stroke={"url(#" + side + ")"}
          strokeWidth={i % 7 === 0 ? 1.3 : 0.7}
          opacity={i % 7 === 0 ? 0.85 : 0.42}
        />
      ))}
      {Array.from({ length: 85 }, (_, i) => (
        <circle
          key={i}
          fill="currentColor"
          opacity={0.45 - i / 220}
          cx={(i * 17) % 340}
          cy={24 + ((i * i * 17) % 196)}
          r={i % 4 === 0 ? 2.2 : 1.25}
        />
      ))}
    </svg>
  );
}
const hero = (
  <div className="hero">
    <Ribbon side="left" />
    <Ribbon side="right" />
    <h1>
      Audio Deepfake <span>Detection</span>
    </h1>
    <p>Analyze a voice recording for signs of AI-generated speech.</p>
  </div>
);
function route() {
  return location.hash.slice(1) || "analyze";
}
function App() {
  const [url, setUrl] = useState(route),
    [menu, toggle] = useState(false),
    [toast, notify] = useState(""),
    [model, setModel] = useState<Model>(),
    [stats, setStats] = useState<Stats>(),
    [offline, setOffline] = useState(false);
  const [page0, id] = url.split("/"),
    page = pages.includes(page0) ? page0 : "analyze";
  const [prefs, update] = useState<Record<string, boolean>>(() =>
    JSON.parse(
      localStorage.voxPrefs || '{"save":true,"explain":false,"light":false}',
    ),
  );
  const [limits, limit] = useState({ max_bytes: 33554432, max_seconds: 300 });
  const [files, pick] = useState<(File | undefined)[]>([]),
    [results, show] = useState<Result[]>([]),
    [progress, setProgress] = useState(-1);
  const [waitSeconds, setWaitSeconds] = useState(0);
  const busy = progress >= 0,
    compare = page === "compare",
    record = page === "record",
    studio = page === "analyze" || record;
  useEffect(() => {
    document.documentElement.classList.toggle("light", prefs.light);
    localStorage.voxPrefs = JSON.stringify(prefs);
  }, [prefs]);
  useEffect(() => {
    function change() {
      setUrl(route());
      toggle(false);
      window.scrollTo(0, 0);
    }
    window.addEventListener("hashchange", change);
    return () => window.removeEventListener("hashchange", change);
  }, []);
  useEffect(() => {
    let active = true;
    function sync() {
      Promise.all([
        api<Model>("model/status"),
        api<Stats>("statistics"),
        api<typeof limits>("health"),
      ])
        .then(([m, s, l]) => {
          if (active) {
            setModel(m);
            setStats(s);
            limit(l);
            setOffline(false);
          }
        })
        .catch(() => {
          if (active) setOffline(true);
        });
    }
    sync();
    const retry = setInterval(sync, 30000);
    if (page !== "results") {
      pick([]);
      show([]);
    } else if (id) {
      pick([]);
      show([]);
      api<Result>("history/" + id)
        .then((d) => {
          if (active) show([d]);
        })
        .catch(() => {
          notify("Analysis unavailable");
          go("history");
        });
    }
    return () => {
      active = false;
      clearInterval(retry);
    };
  }, [url]);
  useEffect(() => {
    if (toast && !toast.startsWith('Analysis error: ')) {
      const t = setTimeout(() => notify(""), 4500);
      return () => clearTimeout(t);
    }
  }, [toast]);
  useEffect(() => {
    if (!busy) { setWaitSeconds(0); return; }
    const started = Date.now();
    const timer = setInterval(() => setWaitSeconds(Math.floor((Date.now() - started) / 1000)), 1000);
    return () => clearInterval(timer);
  }, [busy]);
  async function submit() {
    const audio = files.filter((f): f is File => !!f);
    if (busy || audio.length !== (compare ? 2 : 1)) return;
    notify('');
    setProgress(0);
    try {
      const data = await upload(audio, prefs.save, prefs.explain, setProgress);
      pick(audio);
      show(data);
      go("results");
    } catch (e) {
      notify('Analysis error: ' + (e as Error).message);
    } finally {
      setProgress(-1);
    }
  }
  const ready = files[0] && (!compare || files[1]);
  const settings = [
    [
      "save",
      "Save analysis history",
      "Store filenames, measurements and downsampled plots in SQLite. Turn off for private results. Existing records remain until you delete them.",
    ],
    [
      "explain",
      "Occlusion sensitivity",
      "Run four additional predictions per recording to inspect the most suspicious window.",
    ],
    ["light", "Light theme", "Use a brighter interface on this device."],
  ];
  return (
    <>
      <header>
        <div className="bar">
          <a className="brand" href="#home">
            <img src="/mark.svg" alt="" />
            VoxGuard <span>AI</span>
          </a>
          <nav className={menu ? "open" : ""}>
            {nav.map(([target, name, Icon]) => (
              <a
                key={name}
                href={"#" + target}
                onClick={() => toggle(false)}
                aria-current={
                  page === target ||
                  (target === "analyze" && (studio || page === "results"))
                    ? "page"
                    : undefined
                }
              >
                <Icon />
                {name}
              </a>
            ))}
          </nav>
          <div className="tools">
            <span
              className={
                "badge " + (model?.available && !offline ? "online" : "")
              }
            >
              <i />
              {offline
                ? "Offline"
                : model?.available
                  ? "Model online"
                  : model
                    ? "Unavailable"
                    : "Loading"}
            </span>
            <a href="#settings" aria-label="Settings">
              <Settings />
            </a>
            <button
              className="hamburger"
              aria-label="Menu"
              onClick={() => toggle(!menu)}
            >
              {menu ? <X /> : <Menu />}
            </button>
          </div>
        </div>
      </header>
      <main className={studio ? "studio" : ""}>
        {studio ? (
          hero
        ) : (
          <div className="heading row between wrap">
            <h1>{titles[page]}</h1>
            {page === "results" && (
              <a
                className="secondary"
                href={results.length > 1 ? "#compare" : "#analyze"}
              >
                <Plus />
                New analysis
              </a>
            )}
          </div>
        )}
        {offline && (
          <section className="red">
            Cannot connect to VoxGuard. Check the server and try again.
          </section>
        )}
        {model?.message && <section className="amber">{model.message}</section>}
        <Suspense fallback={<div className="skeleton" />}>
          <motion.div
            key={url}
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.22 }}
          >
            {(studio || compare) && (
              <>
                <section className="uploadbox">
                  {studio && <Tabs record={record} navigate={go} />}
                  <div className={compare ? "cols" : ""}>
                    {Array.from({ length: compare ? 2 : 1 }, (_, i) => (
                      <div key={i}>
                        {compare && <h3>Recording {i ? "B" : "A"}</h3>}
                        <Picker
                          file={files[i]}
                          record={record}
                          limit={limits.max_bytes}
                          seconds={limits.max_seconds}
                          pick={(f) =>
                            pick((prev) => {
                              const a = prev.slice();
                              a[i] = f;
                              return a;
                            })
                          }
                          fail={notify}
                        />
                      </div>
                    ))}
                  </div>
                  {!record && (
                    <UploadFoot
                      limit={limits.max_bytes}
                      seconds={limits.max_seconds}
                    />
                  )}
                  {ready && (
                    <button
                      className="primary action"
                      disabled={busy || offline}
                      onClick={submit}
                    >
                      {compare
                        ? "Compare recordings"
                        : model?.available
                          ? "Analyze audio"
                          : "Inspect signal only"}
                      <ArrowRight />
                    </button>
                  )}
                </section>
                <div className="under row between">
                  <Local />
                  <a href="#guide">
                    <CircleHelp />
                    How it works
                  </a>
                </div>
                {studio && prefs.save && <Recent stats={stats} />}
              </>
            )}
            {page === "results" &&
              (results.length ? (
                <div className={results.length === 2 ? "cols" : ""}>
                  {results.map((r, i) => (
                    <Analysis r={r} key={r.id} file={files[i]} />
                  ))}
                </div>
              ) : (
                <section>
                  Open a saved result in <a href="#history">History</a> or{" "}
                  <a href="#analyze">analyze audio</a>.
                </section>
              ))}
            {page === "dashboard" && (
              <Dashboard stats={stats} ready={model?.available} />
            )}
            {page === "history" && <Archive notify={notify} />}
            {page === "performance" && <Performance />}
            {page === "settings" && (
              <section>
                <h3>
                  <LockKeyhole />
                  Privacy & preferences
                </h3>
                {settings.map(([k, name, body]) => (
                  <label key={k} className="pref row between">
                    <div>
                      <b>{name}</b>
                      <p>{body}</p>
                    </div>
                    <input
                      type="checkbox"
                      checked={prefs[k]}
                      onChange={() => update({ ...prefs, [k]: !prefs[k] })}
                    />
                  </label>
                ))}
                <p>
                  <ShieldCheck /> Raw recordings are temporary. Downloaded
                  reports and exported CSV files remain on your device.
                </p>
              </section>
            )}
            {["guide", "about", "home"].includes(page) && <Info page={page} />}
          </motion.div>
        </Suspense>
      </main>
      <footer>
        <span>VoxGuard AI · Research edition</span>
        <a href="#about">About project</a>
        <a href="#guide">How it works</a>
        <a href="/docs" target="_blank" rel="noreferrer">
          API docs
        </a>
      </footer>
      {toast && (
        <div role="alert" className="toast">
          {toast}
          <button aria-label="Dismiss" onClick={() => notify("")}>
            <X />
          </button>
        </div>
      )}
      {busy && (
        <div className="busy" role="status">
          <section>
            <LoaderCircle className="animate-spin cyan" />
            <h2>
              {progress < 100
                ? "Uploading " + progress + "%"
                : "Analyzing speech…"}
            </h2>
            <p>
              {progress < 100
                ? "Sending audio to the server"
                : "Processing audio on the server. " + waitSeconds + "s elapsed. Longer recordings may take a few minutes."}
            </p>
          </section>
        </div>
      )}
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
