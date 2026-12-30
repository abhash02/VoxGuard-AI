![VoxGuard AI — Audio deepfake detection](docs/images/voxguard-banner.png)

<p align="center">
  <a href="#run-on-windows">Quick start</a> ·
  <a href="#inside-the-app">Screenshots</a> ·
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

## Inside the app

**Compare two recordings.** The example below shows a human recording and a synthetic clip from the In-the-Wild research dataset. Both passed the signal quality checks. Each score describes one clip and cannot establish who spoke.

![Comparison of two public benchmark clips with quality checks and model scores](docs/images/comparison.png)

| Dashboard | Model performance |
|:---:|:---:|
| [![Two saved analyses and their detection categories](docs/images/dashboard.png)](docs/images/dashboard.png) | [![Evaluation metrics, confusion matrix and ROC curve](docs/images/evaluation.png)](docs/images/evaluation.png) |

<details>
<summary>Explore the audio plots and mobile view</summary>

<p align="center">
  <img src="docs/images/signals.png" width="46%" alt="Waveform, Mel spectrogram, pitch, energy and average spectrum">
  <img src="docs/images/mobile.png" width="39%" alt="Mobile recording and file upload controls">
</p>

The waveform shows amplitude over time. The spectrogram shows where energy falls across frequencies, while the pitch and energy plots track changes in the voice. The average spectrum summarizes the whole clip.

</details>

[How the screenshots were captured](docs/Gallery.md)

## Try a five-minute demo

1. Open Analyze. Upload an authorized voice recording, or choose Record live. To reproduce the comparison above, follow the [dataset instructions](docs/Datasets.md) to obtain the research samples separately.
2. Compare the two, play individual windows, inspect the Mel spectrogram and explain why muting a quarter can change a score. Download a PDF.
3. Open the dashboard and delete a saved result. Disable history, analyze again and confirm no new history row appears.
4. Open Performance. Compare original versus noise15, then switch to the SVM held-out and cross-dataset studies. Explain how the same detector can behave differently on internet speech.
5. Discuss the Hindi diagnostic and missing Hinglish benchmark. Show [the limitations](docs/Results.md) before concluding.

## Models and experiments

The [default public model](https://huggingface.co/mo-thecreator/Deepfake-audio-detection) is pinned by revision and weight hash. Its score is uncalibrated. It cannot identify a specific clone. scripts/download_model.py fetches it. If weights are missing, the application retains signal analysis and clearly marks detection unavailable.

**How much does the recording environment matter?** The default model missed all 15 eligible synthetic clips in a small white-noise stress test. The locally trained SVM also struggled when tested on a different dataset.

| Model | Evaluation sample | Correct / eligible |
|---|---|---:|
| Wav2Vec2 | In-the-Wild, original | 27 / 28 |
| Wav2Vec2 | In-the-Wild, added white noise at 15 dB SNR | 14 / 29 |
| Wav2Vec2 | Hindi IndicTTS diagnostic | 17 / 32 |
| RBF SVM | ASVspoof 2019 LA, held out | 59 / 64 |
| RBF SVM | In-the-Wild, original | 14 / 28 |

These small studies use forced binary decisions. Quality checks can change the denominator, and the app can return an uncertain result. Overlap with the public model's training data is unknown. See the [full results and limitations](docs/Results.md) and [experiment files](docs/evidence).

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
- `reports/` contains aggregate metrics. The repository excludes installed packages, application history, audio, credentials and model weights. Run `setup.bat` to restore the public model and follow the [training guide](docs/Guide.md) to reproduce locally trained models.
