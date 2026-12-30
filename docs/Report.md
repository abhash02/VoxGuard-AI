# VoxGuard AI
## Intelligent AI-Generated Voice and Audio Deepfake Detection System

Final-year project report draft · Computer Science and Engineering

Add the institution, author, registration number, supervisor and submission date on the cover before college submission.

## Project synopsis

VoxGuard AI is a local web application and reproducible research pipeline for identifying evidence of synthesized speech. It supports an English benchmark experiment, a small Hindi diagnostic and an explicit plan for Hinglish. The main research question is how performance changes across speakers, synthesis systems and recording conditions. The engineering question is whether a student laptop can inspect recordings interactively without sending them to a third party.

## Abstract

Speech synthesis can produce recordings that listeners find difficult to verify. We built a CPU-based application that decodes audio, checks speech quality and aggregates overlapping window scores. We trained three acoustic baselines and a log-Mel convolutional network on 121 usable ASVspoof 2019 Logical Access trials. We used 24 development trials for model selection and tested on 64 evaluation trials. An SVM and a validation-weighted ensemble each classified 59 of 64 files correctly at their binary thresholds. Applied unchanged to 28 eligible In-the-Wild recordings, the SVM labeled every file synthetic. A separately downloaded Wav2Vec2 classifier achieved 27 correct decisions on these original recordings, but missed all 15 eligible synthetic examples under a white-noise perturbation. An exploratory Hindi diagnostic also showed weak discrimination. Results support local experimentation and illustrate the risk of extrapolating from a small benchmark.

## 1. Introduction and motivation

A forwarded audio message may have been generated, compressed, cropped or re-recorded before the listener receives it. A classifier can respond to any of these transformations. Mistaking recording conditions for synthesis artifacts can falsely implicate a genuine speaker. A useful teaching system should make this failure observable, retain enough experimental context to reproduce it and let a reviewer withhold judgment.

### Problem statement

Given a single audio track, estimate whether its speech resembles human or synthetic examples seen by a trained detector. Identify insufficient speech and uncertain evidence, preserve privacy during playback, and quantify errors on separately labeled recordings. Speech origins remain unverified without independent evidence.

### Objectives and scope

- Compare engineered features, learned spectrogram filters and pretrained representations.
- Keep training, calibration and independent evaluation distinct. Test a shifted domain.
- Show waveform, spectral views, score changes under controlled masking and uncertain windows.
- Support uploads, microphone capture, comparisons and downloadable records on a laptop.

The scope excludes speaker identification, voice-clone attribution, continuous surveillance, forensic certification and legal conclusions. Musical or multi-speaker content and partial forgeries were not validated. The project accepts speech in different languages without transcription. Reliability depends on language-specific data.

## 2. Literature survey and existing systems

ASVspoof 2019 formalized logical access for synthesis and conversion attacks, and physical access for replay [1, 2]. The 2021 challenge added a deepfake task under varied transmission conditions [3, 4]. These protocols motivate treating attack identity and codec as evaluation variables.

Wav2vec 2.0 learns latent speech representations from unlabeled waveforms [5]. A downstream discriminator needs labeled training. Tak et al. investigated a fine-tuned representation and augmentation for spoof detection [6]. AASIST combines temporal and spectral graph attention [7]. It is a relevant architectural comparison outside this implementation. Müller et al. studied the gap between controlled and internet recordings [8]. IndicSynth extends the study of multilingual synthesis for Indian languages [9]. Its use of conversion source and target metadata is relevant to leakage control.

Traditional pipelines summarize features and fit classifiers. They offer inexpensive training and interpretable statistics but can discard local timing. Deep models can exploit finer structure, including spurious cues. VoxGuard places both approaches behind shared decoding and file-level evaluation so their behavior can be compared consistently.

## 3. Proposed system and feasibility study

A browser provides capture, playback, graphs and navigation. A FastAPI server manages file limits, signal checks, model inference, SQLite transactions and report generation. The Python experiment pipeline writes immutable selection metadata and evaluation artifacts. See [architecture and flows](Diagrams.md).

**Technical feasibility.** The demonstration machine has a Core i5-1235U, approximately 12 GB RAM, Intel Iris Xe and no CUDA accelerator. The 94.6M-parameter checkpoint is about 378 MB. One process uses four PyTorch CPU threads and a single analysis slot. A 3.041 s private sample required 2.702 s in one production API check without occlusion. This single observation does not establish a service-level guarantee. Large Transformer experiments belong on a GPU.

**Economic feasibility.** The core workflow uses local open-source tools. No recurring paid inference API is required. Internet access is used for dependency, model and dataset acquisition. Colab availability and accelerator allocations vary.

**Operational feasibility.** The local desktop workflow avoids maintaining a hosted service. Users need audio permissions, storage controls and an understanding of false positives. The local setup has no separate accounts. A shared machine needs OS-level access controls.

## 4. Software requirements specification

| ID | Functional requirement | Acceptance evidence |
|---|---|---|
| F1 | Accept a supported single-track file and validate actual contents | Six-format tests, wrong-extension and damaged file cases |
| F2 | Record, pause, resume, stop, preview and discard | Edge test with simulated input |
| F3 | Return quality, provenance, per-window and aggregate decisions | Real inference and empty-speech tests |
| F4 | Compare recordings and inspect time-aligned evidence | Two-file browser flow, occlusion and plot views |
| F5 | Retain optional metadata, query history and export PDF or CSV | SQLite tests, report rendering, private mode |
| F6 | Present dashboard counts and measured evaluation artifacts | Empty-history verification and metric consistency tests |
| F7 | Train, select, test and load supervised classifiers | Saved sample models, selection file and inference parity checks |

| ID | Non-functional requirement | Implementation |
|---|---|---|
| N1 | Keep recordings on the device | Local processing, temporary generated paths, browser session playback |
| N2 | Bound resource usage | Size, stream, duration, timeout and concurrency controls |
| N3 | Reproduce experiments | Pinned checkpoint, framework lock, source selection seed, manifests and run config |
| N4 | Communicate uncertainty | Explicit no-score state, binary and selective metrics, calibration labels and disclaimers |
| N5 | Support laptop and mobile layouts | Responsive browser tests and local fonts, with no CDN required |

## 5. Methodology and mathematical foundations

### Signal preparation

The backend probes each track, decodes to one 16 kHz float waveform and keeps the original sample rate as metadata. It avoids denoising and pitch correction. Thirty-millisecond WebRTC VAD frames are combined with an energy floor at −55 dBFS. Files with less than one second of detected speech or over 3% near-full-scale samples are rejected. The background estimate is median non-speech level when enough such frames exist, otherwise a low energy percentile. This is an approximate floor, not a measured environmental SNR.

For a frame of N samples, RMS equals the square root of the mean squared amplitude. Level in dBFS is 20 log10(max(RMS, 10⁻⁶)). The short-time Fourier transform measures frequency content in successive windows. A Mel filter bank pools spectral power into perceptually spaced bands. Log power compresses the dynamic range. Autocorrelation peaks provide a rough pitch period. Unvoiced or ambiguous frames can display zero. Plots are downsampled for reporting.

### Feature baseline

Twenty MFCCs summarize the spectral envelope. First and second temporal derivatives describe change and acceleration. Taking means and standard deviations gives 120 values. Seven contrast bands add 14. Centroid, bandwidth, rolloff, zero crossings, RMS and flatness add 12. Pitch mean, standard deviation and voiced fraction add three, for **149 features**.

Logistic regression fits a linear log-odds function. A radial-basis SVM finds a nonlinear separating surface with a large margin. Both use training-only standardization. A Random Forest aggregates 250 trees. In this pilot, high-band spectral contrast ranked highly by forest impurity decrease. This may reflect bandwidth or preprocessing shortcuts. Importance does not establish causal evidence about an individual voice.

### CNN and speech representation

The CNN accepts 64 × 400 log-Mel inputs. Four 3 × 3 convolution blocks use 16, 32, 64 and 128 channels, batch normalization, GELU, max pooling and dropout. Global average pooling reduces the final feature maps to one value per channel. A linear layer emits one logit. Weighted binary cross entropy penalizes errors according to the training class ratio. AdamW updates parameters. Validation loss controls learning-rate reduction, early stopping and best-weight saving.

The default detector loads a [trained Wav2Vec2 classifier](https://huggingface.co/mo-thecreator/Deepfake-audio-detection) under Apache 2.0, revision e4d9874b493362149cec96ced85f00b00b1a04c0. Its feature extractor normalizes mono 16 kHz input. Softmax over its two logits gives the synthetic score at index **0**. The custom training pipeline instead uses **1** as synthetic, including its separate [base encoder](https://huggingface.co/facebook/wav2vec2-base) fine-tuning implementation. The downloaded model card omits essential training-data details. Its checkpoint score is uncalibrated.

### Aggregation, calibration and explainability

Use windows up to four seconds long with a two-second stride and a final end-aligned interval. Require at least 25 detected speech frames per interval. For K usable windows, the file score is their arithmetic mean. Overlap creates correlated estimates. Do not treat the windows as independent votes. Mixed-origin clips may be diluted.

The public checkpoint uses a provisional threshold of 0.5 and abstains within 0.15 of it. These settings were fixed before the pilot. Local supervised runs fit a sigmoid 1 / (1 + exp(−a·s−b)) to validation window scores with inherited file labels. This requires homogeneous files. Mean calibrated window scores are still not independently verified file probabilities. Nonnegative ensemble weights sum to one and minimize development log loss. Choose each file threshold by maximizing TPR minus FPR on development data. Reuse of the small validation set increases selection variance.

Occlusion sensitivity uses the highest-scoring interval. Four copies each mute a different quarter. For quarter j, report the original synthetic score minus the modified score. A positive difference means the removed interval contributed to a higher score under this intervention. Masking itself can introduce unnatural jumps. No single cue proves manipulation.

## 6. Dataset description and model training

See [dataset provenance and protocols](Datasets.md). The sample used the ASVspoof 2019/2021 VCTK metadata mapping to recover underlying identities and conversion source utterances. The training pool included 62 human and 59 synthetic files from 20 target speakers. Validation included 10 human and 14 synthetic files from 10 target speakers. The test contained 32 per class and 40 target speakers. Source and target links were screened across splits. The test system IDs A07–A19 were absent from development. This does not prove all architectural families were unseen.

The baseline used a central eligible window per training recording. The CNN sampled a random eligible training window each epoch. Eight epochs ran with seed 42 and batch size eight. Epoch six had the lowest validation loss, approximately 0.669. Validation selected ensemble weights of about 0.979 for SVM and 0.021 for forest, with the others numerically negligible. The local models remain optional. Fine-tuning the separate Transformer is pending.

## 7. Implementation and testing

[Guide](Guide.md) describes installation, the API, inference, reproducibility and Colab integration. [Testing](Testing.md) records the actual checks. Each analysis carries its own UUID, model revision, threshold, time, quality and decision. The waveform, plot summaries and segment metadata are sufficient for the PDF after the original browser session ends. They cannot restore playback. The server stores both comparison results atomically when retention is enabled.

## 8. Results and discussion

[Experimental results](Results.md) distinguish binary decisions, rejected audio and abstention. Synthetic is positive. With TP, TN, FP and FN as confusion counts, accuracy is (TP + TN) / N. Precision is TP / (TP + FP), recall is TP / (TP + FN), and F1 is their harmonic mean. Balanced accuracy averages recall and specificity. FPR is FP / (FP + TN), FNR is one minus recall. ROC-AUC measures ranking over thresholds. EER interpolates the crossing of FPR and FNR. The precision–recall curve shows the precision cost of retaining more positives. A reliability plot compares mean scores with observed positive frequency in bins. Small bins are unstable.

The principal finding is sensitivity to domain shift. Binary SVM accuracy fell from 92.19% on the selected LA trials to 50% on external speech. The pretrained model also failed under additive noise. A high score on any one sample therefore requires independent corroboration. No 95% target is established for general use.

## 9. Limitations, future enhancements and conclusion

The studies are small, with correlated speaker and content observations. Training lineage for the downloaded model cannot be verified. The quality gate is heuristic. Sampling, language, device and source effects are entangled. Calibration can drift outside its development distribution. Hinglish, controlled microphone changes, multi-minute speech, partial-spoof localization and new generator families require dedicated tests.

Prioritize independent bilingual and code-switching cohorts, device-matched experiments and noise-aware training confined to training data. Add a dedicated calibration split, speaker-clustered confidence intervals, score drift monitoring and more efficient inference after measuring accuracy changes. Compare AASIST and XLS-R under the same locked protocol.

The system demonstrates how to build, test and challenge an audio detector. Its most useful contribution is the reproducible comparison between laboratory performance and errors under realistic changes.

## References

1. X. Wang et al., [ASVspoof 2019, a large-scale public database of synthesized, converted and replayed speech](https://doi.org/10.1016/j.csl.2020.101114), Computer Speech & Language, 64, 2020.
2. M. Todisco et al., [ASVspoof 2019, Future Horizons in Spoofed and Fake Audio Detection](https://doi.org/10.21437/Interspeech.2019-2249), Interspeech, 2019.
3. J. Yamagishi et al., [ASVspoof 2021, Accelerating Progress in Spoofed and Deepfake Speech Detection](https://doi.org/10.21437/ASVSPOOF.2021-8), ASVspoof Challenge Workshop, 2021.
4. X. Liu et al., [ASVspoof 2021, Towards Spoofed and Deepfake Speech Detection in the Wild](https://arxiv.org/abs/2210.02437), 2022.
5. A. Baevski et al., [wav2vec 2.0, A Framework for Self-Supervised Learning of Speech Representations](https://arxiv.org/abs/2006.11477), 2020.
6. H. Tak et al., [Automatic speaker verification spoofing and deepfake detection using wav2vec 2.0 and data augmentation](https://arxiv.org/abs/2202.12233), 2022.
7. J. Jung et al., [AASIST, Audio Anti-Spoofing using Integrated Spectro-Temporal Graph Attention Networks](https://arxiv.org/abs/2110.01200), 2021 preprint.
8. N. M. Müller et al., [Does Audio Deepfake Detection Generalize?](https://arxiv.org/abs/2203.16263), 2022.
9. D. V. Sharma, V. Ekbote and A. Gupta, [IndicSynth](https://aclanthology.org/2025.acl-long.1070/), ACL, 2025.
10. T. Javed et al., [IndicSUPERB](https://doi.org/10.1609/aaai.v37i11.26521), AAAI, 2023.
