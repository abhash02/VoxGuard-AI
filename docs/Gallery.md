# VoxGuard AI gallery

The [desktop](images/analyze.png) and [mobile](images/mobile.png) views show a clean session. The [comparison](images/comparison.png), [signal plots](images/signals.png) and [dashboard](images/dashboard.png) use only two examples from the [In-the-Wild dataset by Müller et al.](https://huggingface.co/datasets/mueller91/In-The-Wild), with credit to the original contributors including VocalSynthesis. The [performance view](images/evaluation.png) shows the full eligible pilot subset. See the [study results](Results.md) for exclusions.

## Reproduce the screenshots

Run the Windows setup and install Microsoft Edge. Review the [dataset terms](Datasets.md) and follow the [pilot preparation guide](Guide.md) for permitted noncommercial research. The test expects `5785.wav` (human) and `26414.wav` (synthetic) in `datasets/pilot/`.

From the repository root in PowerShell, run

```powershell
cd frontend
$env:VOX_GALLERY = "1"
npm.cmd run e2e -- gallery.spec.ts
Remove-Item Env:VOX_GALLERY
cd ..
```

Playwright starts a separate server on port 8031 with a test database under `tmp/`. The test checks for an empty history before capturing any screens. It writes six PNGs to `docs/images/`. Dates, inference times and browser rendering may vary.

## Cover artwork

The [VoxGuard AI banner](images/voxguard-banner.png) was generated with the built-in OpenAI ImageGen tool. The interface screenshots come directly from the running application.

<details>
<summary>View the banner prompt</summary>

Create a final ultra-wide cinematic 3:1 open-source software repository masthead banner, 2400x800 or similar, for a professional audio deepfake detection research project. Edge to edge near-black midnight navy #080D19 background, seamless across canvas, precisely art directed. Left side: large impeccably typeset white modern geometric sans-serif bold wordmark "VoxGuard AI" with just the AI letters in electric cyan, set on one line vertically just above center. Directly below it, smaller, neatly aligned, legible medium weight pale cool grey text "Audio deepfake detection" on one line. Left margin 7 percent. No other text. Right side centerpiece: a stunning realistic physical translucent dark sapphire glass shield, beveled glass edges with iridescent cyan and violet rim reflections, in three-quarter view, with a delicately inlaid illuminated vertical bar audio waveform cut into its face. The elegant shield floats in front of a flowing topographical sound wave made of hundreds of ultra-fine luminous cyan dots rippling into violet, filling only the right side and running off the right edge. Restrained premium studio lighting, deep blacks, subtle grain, sparse microdots, expertly crafted tech product visualization. Balanced crisp, spacious. No extra logos, no buttons, no badges, no charts, no UI, no rules, no watermark. No text outside of the two requested lines. Preserve margins top bottom and left.

</details>
