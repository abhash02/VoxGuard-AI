# VoxGuard AI development record

## Phase 1 · Environment
Empty working directory, no Git repository. Windows 11, Python 3.12.5, Node 24.18.0, npm 11.16.0, FFmpeg 9.1. Get-CimInstance and Get-PSDrive identified i5-1235U (10 cores, 12 threads), 11.7 GiB usable RAM, 2.4 GiB initially free, Iris Xe without CUDA and 256 GiB free disk. Selected CPU with limited threads and single inference slot. Use Colab GPU for fine-tuning. Created folder structure, .gitignore, .env.example, backend/requirements.txt and frontend/package.json. Ran python -m venv .venv, pip install -r backend/requirements.txt and npm install. Network needed outside sandbox.

## Phase 2 · Checkpoint
Compared HF models via API and cards. Selected mo-thecreator/Deepfake-audio-detection for CPU. scripts/download_model.py pins the revision and verifies SHA-256. Checked config.json (fake 0, real 1) and preprocessor_config.json (normalize, mono 16 kHz). Upstream training provenance incomplete. Local independent benchmarking pending.

Checkpoint download and SHA-256 verification passed. pip check passed after pip completed. Early import before installation ended failed and was retried successfully. Saved the environment with pip freeze. Ran scripts/pilot_data.py and python -m scripts.pilot on actual weights. See Phase 7 for results.

## Phase 3 · Processing and backend
Implemented ml/audio.py, ml/detector.py, backend/app/{main,service,report}.py, local FFmpeg files, VAD, bounded windows, model lock, FastAPI and SQLite. A service smoke call on 5785.wav returned 2.322 s duration, 1.77 s speech, 0.000016 synthetic score, four occlusion measurements and real plots. No live-user testing yet. Default thresholds remain provisional.

## Phase 4 · Client
Implemented frontend/src, mark.svg, TS and Vite configuration. npm install completed, tsc --noEmit and npm run build passed. Client and API share the same origin in production. Analyze is the initial view, logo opens Home.

## Phase 5 · Workflows
Added WaveSurfer, recording, comparison, report, private mode, settings, history and evaluation pages. Created frontend/e2e/app.spec.ts, playwright.config.ts and scripts/launch.py plus setup, start and stop batch files. Started npm run e2e on port 8028 with a separate SQLite database. Hardware microphone validation remains manual.

## Phase 6 · Data and training
Fetched the ASVspoof 2019 LA license, official ASVspoof 2019/2021 source map, CM protocols and 240 CRC-checked files using scripts/asv_sample.py. Ran python -m scripts.asv_manifest. The VCTK speaker and source audit removed 21 development trials. Speech checks rejected 7 training and 3 validation files. Remaining 121 train, 24 validation and 64 independent test files. Only a small English sample. Added ml/{data,features,neural,experiment}.py, ml/configs and scripts/pilot*.py. Started python -m ml.experiment features, baseline, cnn, select and test with --config ml/configs/sample.json. Full corpus training and Transformer fine-tuning pending.

## Phase 7 · Evaluation
ml/evaluation.py implements metrics, curves, calibration and grouped reports. Real CPU python -m scripts.pilot used exactly 32 In-the-Wild files with seed 42. Original 27/28 correct, 4 excluded. MP3 28/29, 3 excluded. White noise at 15 dB SNR 14/29, 3 excluded and 15 synthetic misses. No tuning on those labels. Outputs in reports/pilot*/. Noise sensitivity warning added to the result view. A larger independent test is necessary.

## Phase 8 · QA in progress
Installed dependencies, pip check clean, tsc --noEmit, npm test (4 passed) and npm run build passed. Automated browser launch failed under sandbox, retried in headless Edge. Fixed overflowing hero graphic, precision of energy labels and score rounding. npm run e2e passed 3 tests across 1440, 390 and 320 px in 38.9 s. Verified real comparison, simulated microphone, private result, history deletion and rendered PDF. Created backend/tests/test_api.py and test_core.py. Running python -m pytest backend/tests -q.

### Final training and evaluation outcomes

- CNN trained for eight epochs. Epoch 6 had the lowest validation loss. The sample run in reports/asv-sample contains logs, trained artifacts, validation scores, selection and test comparisons. All local models were reloaded and checked against saved predictions.
- scripts.cross_data plus ml.experiment external completed without changing settings. SVM and ensemble tied at 59/64 binary decisions on the filtered LA evaluation and fell to 14/28 on external In-the-Wild. The CNN abstained on every test file under the configured policy. The default remains the public Wav2Vec2 classifier.
- scripts.eval_checkpoint gave 64/64 on the LA subset, but upstream training overlap cannot be ruled out. scripts.hindi --download followed by scripts.hindi gave 17/32 binary decisions correct, 8 withheld, 14/24 correct among decisive results. No claims for Hinglish.
- Corrected the 149-feature test count. Python final suite passed 29 tests in 26.67 s, including a 300-second silent file and multi-page PDF checks. One Starlette HTTPX deprecation warning. Ruff and pip check passed. Final browser suite with study switching and theme persistence passed 4/4 in 53.1 s. npm test passed 4/4. TypeScript and optimized production build passed.

## Phase 9 · Academic and user materials

Created README.md, docs/Report.md, Guide.md, Datasets.md, Diagrams.md, Results.md, Testing.md, Paper.md, Presentation.md and Viva.md. Compiled measured metrics from the saved JSON and CSV files and verified the matched 28-file comparison using pandas. Added eight ordered Colab notebooks and checked all Python cells with ast.parse. Included nine Mermaid diagrams, 18 slide sections and 70 viva answers. Add student and institution details before submission. GPU execution, official full-corpus benchmarking, physical device trials and Hinglish validation remain pending. Materials are editable Markdown drafts.

## Phase 10 · Local delivery

Ran start.bat --no-browser. An initial process-path shutdown check failed because Windows forwarded to the system Python executable. Replaced it with a PID-matched stop signal and verified stop.bat graceful completion and restart. Local root, /docs, health, statistics and metrics returned HTTP 200. Private POST on 26414.wav gave 0.999970 at 3.041 s audio length and left the database empty. Rechecked server status and all 15 evaluation reports. Created scripts/package.py to assemble the clean source archive without weights, personal settings, recordings or databases. Run python -m scripts.package to rebuild. The existing local environment was exercised directly. A separate fresh-machine install was not performed.

## Remaining work

Independent external validation on larger consented cohorts, Hindi and Hinglish data collection, matched microphones, real multi-minute speech, GPU training, calibration on a separate cohort and noise-aware development. See docs/Testing.md for remaining manual checks. Do not rely on this research demonstrator for attribution.
