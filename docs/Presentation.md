# VoxGuard AI · 18-slide presentation content

Use one slide per section. Allow 12–15 minutes including the demonstration. Add your own name and institutional details.

## 1. VoxGuard AI

Can a laptop detect synthetic speech and show when its prediction may be wrong?

**Speaker notes**

Introduce the project, department, team and supervisor. Open Analyze so the audience sees the working application first.

---

## 2. A voice message is difficult to verify

A listener hears a familiar voice. The original recorder, generator, microphone and forwarding history are unknown.

**Speaker notes**

Ask what an incorrect accusation would cost. This motivates measuring false positives.

---

## 3. Research question

How does discrimination change across generators, recording domains, languages and noise?

**Speaker notes**

Define synthetic speech as the positive class. Explain why the classifier cannot identify a clone or its source person.

---

## 4. What earlier work tells us

ASVspoof supplies controlled comparisons. Wav2Vec2 learns speech representations. In-the-Wild challenges transfer to internet recordings.

**Speaker notes**

Cite Wang et al., Tak et al. and Müller et al. Use the references in Report.md.

---

## 5. User workflow

Choose a file or microphone, inspect the recording, run analysis, review intervals and export a PDF.

**Speaker notes**

Show the privacy switch. The raw audio is temporary. The reviewer can also disable retained summaries.

---

## 6. System architecture

React and WaveSurfer talk to FastAPI. The server connects FFmpeg, PyTorch, SQLite and ReportLab.

**Speaker notes**

Show Diagram 1. The default local server uses a single inference slot to bound CPU and memory.

---

## 7. Speech preparation

Decode to 16 kHz mono, screen speech, inspect clipping and use four-second overlapping windows.

**Speaker notes**

Point out that VAD can reject authentic speech. The original session file remains available for listening.

---

## 8. Protecting the experiment

Use official partitions and inspect VCTK source links. Keep edited versions of one file together.

**Speaker notes**

We sampled 240 LA trials. Source checks removed 21 linked dev recordings. Signal checks excluded a further ten files.

---

## 9. Training cohort

121 usable training files, 24 validation files and 64 test files. The selected test set includes 40 target speakers.

**Speaker notes**

The test attack IDs A07–A19 are absent from fitting. This is a small, filtered protocol subset.

---

## 10. Three acoustic baselines

149 features measure spectral envelope, movement, energy, pitch and texture. Train a forest, SVM and logistic classifier.

**Speaker notes**

Explain why standardization is fitted inside the training pipeline. Use high-frequency contrast as a possible channel shortcut.

---

## 11. Learned representations

A log-Mel CNN learns local patterns. The default Wav2Vec2 model has a trained real-versus-fake head.

**Speaker notes**

Show the CNN training log. Epoch six had the lowest validation loss. The additional base-encoder fine-tuning experiment is pending.

---

## 12. Thresholds and abstention

Separate raw score, decision threshold, uncertain interval and benchmark accuracy.

**Speaker notes**

Explain validation calibration, ensemble log loss and how withholding decisions changes coverage. The public model uses a provisional band.

---

## 13. Held-out LA evaluation

SVM and ensemble each classified 59/64 correctly. The CNN scored 48/64 in binary mode but abstained on every test file.

**Speaker notes**

Display the confusion matrix for SVM. The ensemble did not improve accuracy. Keep the public checkpoint comparison separate because its training lineage is unclear.

---

## 14. A change of domain

The unchanged SVM scored 14/28 on eligible In-the-Wild files. It called all 28 synthetic.

**Speaker notes**

Explain why perfect recall can coexist with a detector that rejects all genuine speech.

---

## 15. Controlled noise test

On 28 matched files, public Wav2Vec2 got 27 correct on original and MP3 audio and 14 correct under 15 dB white noise.

**Speaker notes**

Compare the three saved evaluations. One additional clip passed screening in each altered condition. State the denominator clearly.

---

## 16. Hindi and Hinglish

Hindi diagnostic yielded 17/32 binary decisions correct. Eight predictions were uncertain. A paired Hinglish study remains open.

**Speaker notes**

These were labeled training rows for a fixed public model. They cannot support a deployment claim.

---

## 17. Demonstration

Open Compare with two authorized files. Seek an estimated segment, review occlusion and download a report.

**Speaker notes**

Show how a muted quarter changes a score. Explain that masking introduces its own artifact. Use the dashboard only for saved application history.

---

## 18. Conclusion and next experiment

Performance depends on the recording domain. Prioritize matched speakers and devices, stronger noise tests and an independent calibration cohort.

**Speaker notes**

Close with the example of a high-scoring genuine clip. Take questions. Keep the results table and source list available.
