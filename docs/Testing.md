# Verification record

## Automated checks

| Check | Actual outcome |
|---|---|
| Python 3.12.5, pip check | No broken requirements |
| python -m pytest -q | 29 passed in 26.67 seconds, one Starlette warning about future HTTPX test-client support |
| Ruff on backend, ml, scripts and tests | All checks passed |
| npm test | Four component and utility tests passed |
| npm run build | TypeScript checking and optimized Vite build passed |
| npm run e2e | Four Edge tests passed in 53.1 seconds using an isolated database and test microphone |
| Live Windows start and stop | Startup, model load, graceful stop and restart passed |
| Local HTTP | Root, /docs, /api/health, /api/statistics and /api/metrics returned 200. Fifteen saved evaluations were available |
| Private POST | A 3.041 s source file returned 0.999970 with history still empty |
| PDF | Downloaded through the browser, parsed for UUID and image data, rendered and inspected |

Backend coverage includes malformed files, mismatched extensions, 32 MiB request handling, six audio containers, duration bounds, stereo resampling, silence, clipping, short inputs, overlapping windows, pitch, 149 feature values, CNN tensor shapes, label orientation, thresholding, EER, abstention, calibration, model failure caching, screenable leakage, history, comparison rollback, CSV injection precautions, private reports and real classifier inference. A five-minute silent WAV and pagination fixture with 149 windows also passed. The test suite reloads each fitted model and checks scores against saved predictions. The eight notebooks were JSON-parsed and Python cells syntax-checked. Colab runtimes were not executed.

The browser tests exercise 1440, 390 and 320 pixel widths, navigation, actual checkpoint analysis, preview playback, PDF download, reopening a saved result, private comparison, deletion, simulated capture with pause, resume and repeat, saved study selection, and light theme persistence. They do not certify all browsers or accessibility tools.

## Corrections made during testing

An early import was attempted during installation and passed after dependencies finished. The first sandbox Edge launch failed. The successful tests used a separate headless Edge profile. The responsive check found a decorative waveform exceeding the content box. The hero now clips decorative paths at the viewport. Energy labels are rounded and extreme scores are displayed with inequalities. A test expected 147 instead of 149 values. Recounting seven contrast bands and all time and frequency statistics resolved the test. Windows virtual environment forwarding prevented process-path matching in the original stop script. The replacement uses an app-specific stop signal and graceful shutdown.

## Pending manual checks

1. On two physical microphones, capture the same authorized content at several distances, confirm permission denial recovery and check that indicators stop after capture. Record device IDs only with consent.
2. Run native WAV and phone codec recordings at 30 seconds, two minutes and five minutes. Measure peak RAM, throughput, UI responsiveness and segment seeking. Do not count correlated windows as files.
3. Verify an independent clean installation and Colab GPU execution. Redo timing after dependency updates. Check the current model and dataset licenses before redistribution.
4. Test keyboard and screen-reader navigation, mixed-script filenames, browser-specific codecs, interrupted uploads, offline startup and recovery after forced termination. Inspect multi-page PDF typography manually.
5. Before any networked use, perform a separate privacy and deployment review. The current single-user server is intended for localhost.
