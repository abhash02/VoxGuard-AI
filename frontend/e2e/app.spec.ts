import { test, expect } from "@playwright/test";
import fs from "node:fs";
const sample = "../datasets/pilot/5785.wav";
test("responsive layout and navigation", async ({ page, request }) => {
  await request.delete("/api/history?confirm=true");
  await page.goto("/");
  await expect(page.getByText("Model online")).toBeVisible();
  await expect(page.getByText("Your analyses will appear here")).toBeVisible();
  for (const width of [1440, 390, 320]) {
    await page.goto("/#analyze");
    await page.setViewportSize({ width, height: width > 900 ? 960 : 844 });
    await page.evaluate(() => document.fonts.ready);
    await page.waitForTimeout(400);
    await page.screenshot({
      path: "../tmp/ui" + width + ".png",
      fullPage: true,
    });
    for (const name of [
      "analyze",
      "compare",
      "dashboard",
      "performance",
      "history",
      "record",
      "settings",
      "guide",
      "about",
      "home",
    ]) {
      await page.goto("/#" + name);
      await page.waitForTimeout(300);
      const over = await page
        .locator("main,section,.bar")
        .evaluateAll((els) =>
          els
            .filter((e) => e.scrollWidth > e.clientWidth + 2)
            .map(
              (e) => e.className + " " + e.scrollWidth + " > " + e.clientWidth,
            ),
        );
      expect.soft(over, name + width).toEqual([]);
    }
  }
});
test("real checkpoint upload, comparison, history and private mode", async ({
  page,
}) => {
  test.skip(!fs.existsSync(sample), "Requires optional pilot data");
  await page.goto("/");
  await page.locator("input[type=file]").setInputFiles(sample);
  await page.getByRole("button", { name: "Analyze audio" }).click();
  await expect(page.getByText("Occlusion sensitivity")).toBeVisible({
    timeout: 60000,
  });
  await page.waitForTimeout(500);
  await page.screenshot({ path: "../tmp/result.png", fullPage: true });
  await page.getByRole("button", { name: "Play", exact: true }).click();
  await expect(page.getByLabel("Pause")).toBeVisible();
  const pdf = page.waitForEvent("download");
  await page.getByText("PDF", { exact: true }).click();
  await (await pdf).saveAs("../tmp/pdfs/test.pdf");
  await page.getByText("History", { exact: true }).click();
  await page.getByText("5785.wav").click();
  await expect(page.getByText(/Playback ended/)).toBeVisible();
  await page.getByLabel("Settings").click();
  await page.getByRole("checkbox").first().uncheck();
  await page.getByText("Compare", { exact: true }).click();
  await page.locator("input[type=file]").first().setInputFiles(sample);
  await page
    .locator("input[type=file]")
    .last()
    .setInputFiles("../datasets/pilot/26414.wav");
  await page.getByText("Compare recordings").click();
  await expect(page.getByText("Occlusion sensitivity")).toHaveCount(2, {
    timeout: 60000,
  });
  await expect(page.getByRole("link", { name: "PDF" }).first()).toHaveAttribute(
    "href",
    /^data:application/,
  );
  await page.setViewportSize({ width: 360, height: 780 });
  await page.waitForTimeout(400);
  await page.screenshot({ path: "../tmp/mobile-results.png", fullPage: true });
  await page.getByLabel("Menu").click();
  await page.getByText("History", { exact: true }).click();
  await expect(page.getByLabel("Delete analysis")).toHaveCount(1);
  page.on("dialog", (d) => d.accept());
  await page.getByLabel("Delete analysis").click();
  await expect(page.getByText("No matching analyses")).toBeVisible();
});
test("record, pause, resume, stop and re-record using browser test microphone", async ({
  page,
}) => {
  await page.goto("/#record");
  for (const name of ["Start recording", "Pause", "Resume", "Stop"]) {
    await page.getByRole("button", { name, exact: true }).click();
    await page.waitForTimeout(600);
  }
  await page.getByLabel("Record again").click();
  await expect(page.getByText("Start recording")).toBeVisible();
});

test("saved evaluations and secondary pages", async ({page}) => {
 await page.goto("/#performance");
 const run=page.getByLabel("Evaluation",{exact:true})
 if(fs.existsSync('../reports/pilot/metrics.json')) {
 await expect(run).toBeVisible()
 await expect(page.getByText("Confusion matrix")).toBeVisible()
 if(fs.existsSync('../reports/hindi/metrics.json')){
 await run.selectOption({label:'Hindi · IndicTTS diagnostic'})
 await expect(page.getByText(/32 labeled training rows/)).toBeVisible()
 }
 }
 await page.goto("/#settings");
 await page.getByRole("checkbox").last().check()
 await expect(page.locator("html")).toHaveClass(/light/)
 await page.reload()
 await expect(page.getByRole("checkbox").last()).toBeChecked()
 await page.goto("/#analyze")
 await expect(page.getByText("Browse files")).toBeVisible()
})
