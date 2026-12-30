import { mkdirSync } from "node:fs";
import { defineConfig } from "@playwright/test";
mkdirSync("../tmp", { recursive: true });
export default defineConfig({
  testDir: "./e2e",
  workers: 1,
  timeout: 120000,
  use: {
    baseURL: "http://127.0.0.1:8031",
    channel: "msedge",
    launchOptions: {
      args: [
        "--use-fake-device-for-media-stream",
        "--use-fake-ui-for-media-stream",
      ],
    },
  },
  webServer: {
    cwd: "..",
    command:
      ".venv\\Scripts\\python.exe -m uvicorn backend.app.main:app --port 8031",
    url: "http://127.0.0.1:8031/api/health",
    env: {
      VOX_DB:
        process.env.VOX_GALLERY === "1"
          ? `tmp/gallery-${process.pid}.sqlite`
          : "tmp/e2e.sqlite",
    },
    timeout: 120000,
  },
});
