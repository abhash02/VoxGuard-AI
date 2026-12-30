![VoxGuard AI — Audio deepfake detection](docs/images/voxguard-banner.png)

<p align="center">
  <a href="#run-on-windows">Quick start</a> ·
  <a href="docs/Results.md">Experiments</a> ·
  <a href="docs/Diagrams.md">Architecture</a> ·
  <a href="notebooks">Colab notebooks</a> ·
  <a href="docs/Guide.md">User guide</a>
</p>

**VoxGuard AI** analyzes speech on your computer. Upload a recording or use your microphone, compare two voices side by side, and inspect which parts of a clip changed the model's decision.

![VoxGuard AI desktop showing audio upload and live recording](docs/images/analyze.png)

**[View the mobile interface](docs/images/mobile.png)** · Built with React, TypeScript, FastAPI, PyTorch and SQLite.

> [!IMPORTANT]
> This is a research tool. The default model produces an uncalibrated score and can make confident mistakes, particularly with background noise. Verify the recording independently before drawing conclusions.

## Run on Windows

Install Git, Python 3.12, Node.js 24 and FFmpeg with ffprobe. Open PowerShell and run

```powershell
git clone https://github.com/abhash02/VoxGuard-AI.git
cd VoxGuard-AI
.\setup.bat
.\start.bat
```

Setup builds the frontend and downloads a checksum-verified 378 MB classifier. For later sessions, double-click **start.bat**. Run **stop.bat** to shut down the server.

- [Frontend](http://127.0.0.1:8000/) · [API health](http://127.0.0.1:8000/api/health) · [Swagger API documentation](http://127.0.0.1:8000/docs)
- [Workflows and troubleshooting](docs/Guide.md) · [Training and dataset protocols](docs/Datasets.md) · [Testing](docs/Testing.md)
- [Measured results](docs/Results.md) · [Status and pending work](PROJECT_STATUS.md)

The production frontend is served by FastAPI on the same port. Vite is only needed during development. There is no paid API. Uploaded audio is processed locally and not retained by the application after processing. History stores derived measurements and images by default. Use Settings to opt out.

## Suggested five-minute demonstration

1. Open Analyze. Upload an authorized voice recording, or choose Record live. For a repeatable demonstration in the configured workspace use datasets/pilot/5785.wav and datasets/pilot/26414.wav. They are labeled human and synthetic respectively by the public In-the-Wild corpus. The source archive excludes all audio.
2. Compare the two, play individual windows, inspect the Mel spectrogram and explain why muting a quarter can change a score. Download a PDF.
3. Open the dashboard and delete a saved result. Disable history, analyze again and confirm no new history row appears.
4. Open Performance. Compare original versus noise15, then switch to the SVM held-out and cross-dataset studies. Explain how the same detector can behave differently on internet speech.
5. Discuss the Hindi diagnostic and missing Hinglish benchmark. Show [the limitations](docs/Results.md) before concluding.

## Models and experiments

The [default public model](https://huggingface.co/mo-thecreator/Deepfake-audio-detection) is pinned by revision and weight hash. Its score is uncalibrated. It cannot identify a specific clone. scripts/download_model.py fetches it. If weights are missing, the application retains signal analysis and clearly marks detection unavailable.

Local sample training produced forest, SVM, logistic and CNN checkpoints plus a validation-weighted ensemble. Their run lives in reports/asv-sample. They are optional. The SVM correctly classified 59/64 held-out ASVspoof LA files but only 14/28 eligible In-the-Wild files in binary mode. The public model failed the white-noise stress test. Neither a high score nor a small-sample accuracy is proof.

To train, activate the project environment, prepare a manifest with `python -m ml.data datasets/input.csv`, then run `python -m ml.experiment baseline`, `python -m ml.experiment cnn`, `python -m ml.experiment select` and `python -m ml.experiment test`. See [the exact sample and Colab instructions](docs/Guide.md) before running. All eight notebooks are in notebooks/. The separate transformer training path needs GPU validation.

## College materials

| Material | Location |
|---|---|
| Synopsis, SRS, mathematical foundations, methods and references | [Report draft](docs/Report.md) |
| Architecture, data flow, sequence, activity and data model | [Nine diagrams](docs/Diagrams.md) |
| IEEE-style manuscript | [Research paper draft](docs/Paper.md) |
| 18-slide content and speaker notes | [Presentation](docs/Presentation.md) |
| 70 viva questions with simple answers | [Viva](docs/Viva.md) |

## Source layout

- frontend/ contains React, TypeScript, Tailwind, Framer Motion, WaveSurfer, Recharts, Lucide icons and browser tests.
- backend/app/ contains FastAPI, request limits, history, local analysis and PDF generation. backend/tests and tests cover the backend and project.
- ml/ contains shared audio processing, detector, acoustic features, training, evaluation and configurations.
- scripts/ contains acquisition, experiment, inference, packaging and launcher utilities.
- reports/ contains local experiment outputs. The clean source ZIP includes measured metrics and a compact evidence snapshot. It excludes installed packages, application history, audio, credentials and model weights. Run setup.bat to restore the public model and follow the reproduction guide for locally trained models.
