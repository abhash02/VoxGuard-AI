import { test, expect } from "@playwright/test";
import fs from "node:fs";

// Only public benchmark clips may appear in the documentation gallery.
test("capture documentation gallery from the isolated server", async ({
  page,
  request,
}) => {
  test.skip(process.env.VOX_GALLERY !== "1", "Opt in with VOX_GALLERY=1");
  const folder = "../docs/images";
  fs.mkdirSync(folder, { recursive: true });
  const clips = ["5785.wav", "26414.wav"].map((f) => "../datasets/pilot/" + f);
  expect(clips.every((path) => fs.existsSync(path))).toBeTruthy();
  await page.setViewportSize({ width: 1360, height: 900 });
  await page.goto("/");
  const stats = await (await request.get("/api/statistics")).json();
  expect(stats.total, "Use an empty test database for the gallery").toBe(0);
  await expect(page.getByText("Model online")).toBeVisible();
  await expect(page.getByText("Your analyses will appear here")).toBeVisible();
  await page.evaluate(() => document.fonts.ready);
  const capture = async (name: string, height: number, width = 1360) => {
    await page.setViewportSize({ width, height });
    await page.waitForTimeout(800);
    await page.screenshot({ path: folder + "/" + name + ".png" });
  };
  await capture("analyze", 794);
  await capture("mobile", 890, 390);
  await page.setViewportSize({ width: 1360, height: 900 });
  await page.goto("/#compare");
  await expect(page.getByText("Recording B")).toBeVisible();
  for (const clip of clips) {
    await page.locator('input[type="file"]').first().setInputFiles(clip);
  }
  await page.getByText("Compare recordings").click();
  await expect(page.getByText("Occlusion sensitivity")).toHaveCount(2, {
    timeout: 90000,
  });
  await expect(page.getByLabel("Play", { exact: true }).first()).toBeEnabled();
  await capture("comparison", 910);
  const plots = page.locator("article").first().locator("section").nth(2);
  await plots.screenshot({ path: folder + "/signals.png" });
  await page.goto("/#dashboard");
  await expect(page.getByText("2 saved analyses")).toBeVisible();
  await page.waitForTimeout(1400);
  await capture("dashboard", 875);
  await page.goto("/#performance");
  await expect(page.getByText("Confusion matrix")).toBeVisible();
  await page.waitForTimeout(1600);
  await capture("evaluation", 1180);
});
