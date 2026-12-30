# Measured results and discussion

All numbers are from local runs. No published model-card accuracy was copied into the application. Each reported accuracy uses a forced binary decision on quality-eligible recordings. The displayed uncertainty policy can withhold a decision. Coverage is the fraction of eligible files outside that band. No quality failure counts as a correct classification. Scores are unitless.

## ASVspoof 2019 LA sample

The official allocation was retained, then restricted to the sampled, provenance-screened files. Sampling used 128/48/64 train/dev/eval trials. Source checks removed 21 development trials and speech checks rejected another 7 training and 3 development files. We trained on 121 and selected with 24. All 64 evaluation recordings were eligible, with 32 per class and 40 target speakers.

| Detector | Binary correct | Accuracy | Precision | Recall | F1 | AUC | EER | Decided | Correct among decisions |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Forest | 57/64 | 89.06% | 1.000 | .781 | .877 | .950 | .109 | 62 | 57/62 |
| RBF SVM | 59/64 | 92.19% | .966 | .875 | .918 | .938 | .094 | 60 | 56/60 |
| Logistic | 52/64 | 81.25% | 1.000 | .625 | .769 | .954 | .125 | 55 | 46/55 |
| CNN | 48/64 | 75.00% | .735 | .781 | .758 | .884 | .219 | 0 | Undefined |
| Ensemble | 59/64 | 92.19% | .966 | .875 | .918 | .938 | .094 | 60 | 56/60 |
| Public Wav2Vec2* | 64/64 | 100% | 1.000 | 1.000 | 1.000 | 1.000 | .000 | 64 | 64/64 |

\* The public checkpoint has **unknown upstream overlap**. Its row is exploratory and cannot establish independent accuracy. The SVM made one false positive and four false negatives. The ensemble tied the SVM at the chosen thresholds. Its weights were learned on validation data by minimizing log loss. No ensemble promotion was made. The CNN had zero decisive coverage with the preset 0.10 margin. A strong ROC ranking can coexist with poor decision coverage. Preserve this result and investigate it on a new development cohort.

## Cross-dataset transfer

No recalibration was performed on In-the-Wild. Of 32 sampled files, 28 were eligible, 14 per class. On the original audio, the forest got 15/28 correct. SVM, logistic regression, CNN and ensemble each got 14/28. The SVM classified all 28 as synthetic, giving a false positive rate of 1.0. This is a failure of transfer. The experiment does not isolate whether speaker, channel, generator or corpus processing caused it. Device labels were unavailable.

## Pretrained checkpoint stress tests

| Condition | Input | Excluded | Correct / scored | FP | FN | AUC | EER | Coverage |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| In-the-Wild original | 32 | 4 | 27/28 | 1 | 0 | .929 | .071 | 100% |
| MP3, 64 kb/s | 32 | 3 | 28/29 | 1 | 0 | .950 | .071 | 100% |
| White noise, nominal 15 dB SNR | 32 | 3 | 14/29 | 0 | 15 | .312 | .620 | 100% |
| Hindi IndicTTS training rows | 32 | 0 | 17/32 | 10 | 5 | .602 | .438 | 75% |

The perturbations were generated after assignment to evaluation. Noise used an independent seed-42 NumPy generator with standard deviation equal to original RMS times 10 raised to −15/20. MP3 encoding used FFmpeg and a PCM intermediate. Codec delay and VAD explain why inclusion must be checked separately. Among the **same 28 files** passing all three gates, original and MP3 scored 27/28 and noisy speech scored 14/28. No improvement from MP3 is established. The noise failure is important because even the uncertainty rule missed the problem.

One short genuine file, 1298.wav, received an AI score of 0.999975. Scores near the endpoints can still be wrong. Among original clips below three seconds, 10/11 scored files were classified correctly. Among those at least three seconds long, 17/17 were correct. The maximum original duration was 21.212 seconds. This is not a long-form speech study.

Hindi confusion counts were TN 6, FP 10, FN 5 and TP 11. The provisional abstention band withheld 8 decisions and 14/24 decisive results were correct. These labeled training rows were not used to train the local model. They are not the hidden challenge test set. English, Hindi and Hinglish are not interchangeable populations. No reliable Hinglish evaluation, repeated microphone trial or independent claim about unseen upstream generators is available.

## Reproducibility and artifacts

- reports/asv-sample contains the training loss log, validation scores, selection metadata, feature importance, test and external score tables and comparison CSVs. Classifier weights remain local.
- reports/asv-sample-test-*/metrics.json and reports/asv-sample-external-*/metrics.json contain subgroup results and ROC, precision–recall and calibration coordinates.
- reports/asv-checkpoint, reports/pilot, reports/pilot-mp3, reports/pilot-noise15 and reports/hindi contain the separate checkpoint runs.
- See [Guide](Guide.md) for exact commands. Use fresh runs for future experiments. Preserve training and evaluation logs and identify any other selection attempts. A credible extension needs speaker-clustered intervals, an independent calibration partition and substantially larger, licensed cohorts.
