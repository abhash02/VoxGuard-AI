# Installation guide and user manual

## Windows setup

Use 64-bit Python 3.12, Node 24 with npm, and a Windows FFmpeg build that includes ffprobe, MP3, AAC, Vorbis and Opus. Install from [Python](https://www.python.org/downloads/windows/), [Node](https://nodejs.org/en/download) and [FFmpeg](https://ffmpeg.org/download.html). Reopen the terminal after changing PATH. Python 3.12.5, Node 24.18.0 and FFmpeg 9.1 were used here.

From the project root in PowerShell, run these once on a new machine.

~~~powershell
.\setup.bat
.\start.bat
~~~

Setup creates .venv, installs pinned Python packages and npm dependencies, builds the bundled frontend and downloads a verified 378 MB model. Allow several GB for the environment and caches. Training corpora are separate. The included project workspace is already set up. The server binds only to 127.0.0.1:8000. Visit [VoxGuard](http://127.0.0.1:8000), [Swagger](http://127.0.0.1:8000/docs) or [health](http://127.0.0.1:8000/api/health). Start without opening a browser using `start.bat --no-browser`. Use Ctrl+C in the server terminal or run `stop.bat` in another. Finish active analyses before closing the server.

Copy .env.example to .env for custom limits, origins, database path or model. Restart after edits. Keep the server on loopback. There is no authentication or multi-user isolation. Anyone with access to this desktop can read local history. Do not expose the API to a network.

### Development and verification

~~~powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --port 8000
# In another terminal
Set-Location frontend
npm.cmd run dev
npm.cmd test
npm.cmd run build
npm.cmd run e2e
~~~

The Vite server proxies /api to 8000. Production uses the built application at the API origin, with no Node process. Restart the backend if the first production build happened after it launched. The browser suite uses Microsoft Edge, a test microphone and a project-local test database on port 8031. Only the test database is cleared. Some tests need the optional sample data.

## Using the application

1. Open Analyze. Drop a file with one audio track or click Browse files. Supported extensions are WAV, MP3, FLAC, OGG, M4A and WEBM. Video and files with additional tracks including artwork may be rejected. Default limits are 32 MiB and 300 seconds per file. Preview uses browser decoding at 16 kHz. Original sample rate is reported by ffprobe after analysis.
2. For live speech, choose Record live and Start recording. Grant permission only for a recording you are authorized to analyze. Pause and resume as needed. Stop ends capture. Use the circular arrow to discard and repeat. Record several seconds in a quiet place. A hardware microphone was not used in automated checks.
3. Choose Analyze audio. The progress percentage covers transfer to the local server. CPU analysis continues after upload. The app averages scores from overlapping speech windows. Scores near the threshold are uncertain. An unsuccessful quality check or missing model yields no score. The model cannot identify a speaker or prove cloning.
4. Play, seek and zoom the waveform. Click the Mel, pitch or energy plots to play from that time. Click a segment to play just its interval. Amber indicates uncertainty. The occlusion table records score changes after muting quarters of the highest-scoring window. An edit changes the signal itself, so interpret this as a sensitivity test.
5. Select Compare, choose two recordings and run both together. Use the same utterance and similar gain where possible. Two simultaneous players can overlap. Pause one before listening to the other.
6. Dashboard counts saved files, including two per saved comparison. Activity uses UTC. History supports filename or UUID search, outcome filtering, sorting, CSV export of all records, individual PDF downloads, deletion and confirmed clearing. The logo opens Home. How it works and About explain intended use.
7. Settings controls local retention, occlusion and theme. With retention enabled, SQLite stores the filename, analysis metadata, scores, derived waveform peaks and images. Those still reveal information. No raw audio is retained by the app after processing. The browser retains the selected File for playback until leaving results or closing the page. Private mode skips database insertion and offers an in-session PDF. Existing entries, browser downloads, operating-system caches and backups require independent management.
8. Performance reads saved metrics for each run. Scores are unitless. Threshold metrics include every scored file. Coverage reports the decisive fraction after abstention among scored files. Selective accuracy is conditional on a decision. A dash represents undefined or missing data. Always review exclusions as well.

## Repeat the sample experiments

Use a fresh workspace or change the run field in a copy of ml/configs/sample.json before retraining a locked experiment. Avoid replacing the saved run. Downloading datasets is optional and separate from normal use. See [Datasets](Datasets.md) for attribution and conditions. The research scripts never upload application audio.

~~~powershell
$python = '.\.venv\Scripts\python.exe'
New-Item -ItemType Directory -Force datasets, reports
curl.exe -fL https://www.asvspoof.org/asvspoof2019/ASVspoof2019_2021_VCTK_VCC_MetaInfo.tar.gz -o datasets/map.tar.gz
& $python -m scripts.asv_sample
& $python -m scripts.asv_manifest
& $python -m ml.experiment features --config ml/configs/sample.json
& $python -m ml.experiment baseline --config ml/configs/sample.json
& $python -m ml.experiment cnn --config ml/configs/sample.json
& $python -m ml.experiment select --config ml/configs/sample.json --models forest,svm,logistic,cnn
& $python -m ml.experiment test --config ml/configs/sample.json
& $python -m scripts.eval_checkpoint
& $python -m scripts.pilot_data
& $python -m scripts.pilot
& $python -m scripts.cross_data
& $python -m ml.experiment external --external datasets/external.csv --config ml/configs/sample.json
& $python -m scripts.hindi --download
& $python -m scripts.hindi
~~~

To use your own audited data, create datasets/input.csv, then run `python -m ml.data datasets/input.csv` with the environment interpreter. Use the feature, baseline, cnn, select and test commands above without --config. The default run is reports/experiment. The optional `python -m ml.experiment transformer` step goes before select. Include transformer in --models only if its training succeeded. Run the notebooks in numerical order on Colab for GPU training. The default batch size is eight. For memory-constrained GPUs set batch to two before starting the run. The notebook runtime installs Python dependencies while preserving GPU PyTorch. Colab needs an uploaded source tree including ml, scripts and backend/requirements.txt, plus an authorized research dataset. Use a fresh folder without local audio history or credentials.

Test an exported run by copying its entire run directory into reports, setting VOX_RUN=reports/asv-sample and VOX_MODEL=svm in .env and restarting. Other supported names are forest, logistic, cnn, transformer and ensemble when present in selection.json. The default wav2vec2 uses the separate pinned checkpoint. Never load third-party joblib artifacts. Only use models produced by your own trusted runs. For a local one-file test without history run `python -m scripts.infer datasets/pilot/5785.wav --pdf tmp/demo.pdf` using the venv. PDF paths must be new.

## Troubleshooting

- If startup fails, run start.bat from a terminal, verify PATH with `where.exe ffprobe`, check port 8000 and run `python -m pip check` inside .venv. Keep a single server worker. With limited RAM close unrelated large applications and turn off occlusion.
- A missing or corrupt model disables scoring. Run `.venv\Scripts\python.exe scripts\download_model.py` with internet access and restart. A checksum failure requires a fresh download. Never bypass verification. Charts and signal inspection remain available without weights.
- If Vite and API origins differ, use the configured proxy. Browser microphones require localhost or a secure context. Review Windows privacy and browser permissions. Browser playback may lack a codec that FFmpeg supports. Use audio-only PCM WAV for consistent demonstrations.
- If a range request fails, retry the dataset download. The scripts check published archive sizes and ZIP checksums. Do not treat a changed archive as the pinned release. For a locked run use a fresh run folder. To diagnose overlap, inspect source lineage before removing linked records from later partitions. Never shuffle individual clips to override the check.
- A negative validation calibration slope stops selection. Investigate the labels and properties on training and development data. Exclude a failed model and document that decision before opening test results. A zero-coverage model should remain experimental.
