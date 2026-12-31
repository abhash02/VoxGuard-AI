export type Model = {
  name: string;
  version: string;
  available: boolean;
  message: string;
  calibrated: boolean;
  threshold: number;
  margin: number;
};
export type Row = {
  id: string;
  filename: string;
  created: string;
  model: Model;
  size: number;
  rate: number;
  channels: number;
  duration: number;
  elapsed: number;
  prediction: string;
  score: number | null;
};
export type Result = Row & {
  segments: { start: number; end: number; prediction: string; score: number }[];
  quality: {
    speech: number;
    rms: number;
    noise: number;
    clipping: number;
    issues: string[];
  };
  visual: {
    mel: string;
    peaks: number[];
    pitch: number[];
    energy: number[];
    spectrum: number[];
  };
  pdf?: string;
  sensitivity?: { start: number; end: number; changes: number[] };
};
export type Stats = {
  total: number;
  counts: Record<string, number>;
  recent: Row[];
  activity: { date: string; count: number }[];
};
export type Metric = {
  title: string;
  model: string;
  note: string;
  n: number;
  threshold: number;
  margin: number;
  values: Record<string, number | null>;
  curves: Record<string, { x: number; y: number }[]>;
  matrix: number[][];
  groups: Record<string, Record<string, number | null>>;
};
export const formats = ["WAV", "MP3", "FLAC", "M4A", "OGG", "WEBM"];
export const stamp = (s: number) =>
  Math.floor(s / 60) + ":" + String(Math.floor(s % 60)).padStart(2, "0");
export const size = (n: number) =>
  n >= 1048576 ? (n / 1048576).toFixed(2) + " MB" : Math.ceil(n / 1024) + " KB";
export const score = (s: number | null | undefined) =>
  s == null
    ? "—"
    : s > 0 && s < 0.001
      ? "<0.001"
      : s < 1 && s > 0.999
        ? ">0.999"
        : s.toFixed(3);
export const tone = (label: string) =>
  label.includes("Real") ? "green" : label.includes("AI-") ? "red" : "amber";
export const pages = [
  "home",
  "analyze",
  "record",
  "results",
  "compare",
  "dashboard",
  "history",
  "performance",
  "settings",
  "guide",
  "about",
];
export const go = (page: string) => {
  window.location.hash = page;
};
export async function api<T>(url: string, method = "GET"): Promise<T> {
  const r = await fetch("/api/" + url, { method });
  if (!r.ok) throw Error((await r.json()).detail || "Request failed");
  return r.json();
}
type AnalysisJob = { job_id: string; token: string };
type JobStatus = { state: "queued" | "running" | "done" | "failed"; result?: Result[]; detail?: string };

async function waitForAnalysis(job: AnalysisJob): Promise<Result[]> {
  const deadline = Date.now() + 15 * 60 * 1000;
  while (Date.now() < deadline) {
    await new Promise((resolve) => setTimeout(resolve, 2500));
    let response: Response;
    try {
      response = await fetch("/api/jobs/" + encodeURIComponent(job.job_id), {
        headers: { "X-Vox-Job-Token": job.token }, cache: "no-store",
        signal: AbortSignal.timeout(15000),
      });
    } catch {
      continue; // A temporary network interruption does not resubmit the job.
    }
    if (response.status >= 500) continue;
    const data: JobStatus = await response.json();
    if (!response.ok) throw Error(data.detail || "Analysis is unavailable.");
    if (data.state === "failed") throw Error(data.detail || "Analysis failed.");
    if (data.state === "done" && data.result) return data.result;
  }
  throw Error("Analysis is taking longer than expected. Wait a little before trying again.");
}

export function upload(
  files: File[],
  save: boolean,
  explain: boolean,
  onProgress: (n: number) => void,
) {
  return new Promise<Result[]>((resolve, reject) => {
    const send = (background: boolean) => {
      const req = new XMLHttpRequest(), body = new FormData();
      files.forEach((f, i) => body.append(i ? "other" : "file", f));
      const endpoint = background ? "jobs" : files.length > 1 ? "compare" : "analyze";
      req.open("POST", "/api/" + endpoint + "?save=" + save + "&explain=" + explain);
      req.upload.onprogress = (e) => {
        if (e.lengthComputable) onProgress(Math.round((100 * e.loaded) / e.total));
      };
      req.timeout = 120000;
      req.ontimeout = () => reject(Error("Analysis timed out. The server may still be processing; wait before retrying."));
      req.responseType = "json";
      req.onerror = () => reject(Error("Connection lost. Check the server and try again."));
      req.onload = () => {
        if (background && req.status === 202 && req.response?.job_id && req.response?.token) {
          onProgress(100);
          waitForAnalysis(req.response).then(resolve, reject);
        } else if (background && (req.status === 404 || req.status === 405)) {
          send(false); // Local or older backend keeps its original synchronous API.
        } else if (req.status === 200) {
          resolve([req.response].flat());
        } else {
          reject(Error(req.response?.detail || "Analysis failed."));
        }
      };
      req.send(body);
    };
    send(true);
  });
}
