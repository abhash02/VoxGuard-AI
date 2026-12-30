# VoxGuard AI · A Local Study of Audio Deepfake Detection Under Domain and Noise Shift

IEEE-style research manuscript draft  
Author, affiliation and correspondence to be completed by the student

**Abstract** — This study evaluates a local speech authenticity screening application using a filtered ASVspoof 2019 Logical Access subset, a small external corpus and a Hindi diagnostic. Three feature classifiers and a convolutional model are trained on 121 usable recordings. A separate public Wav2Vec2 checkpoint is evaluated without adaptation. An SVM achieves 59 correct binary decisions on 64 held-out LA files but labels all 28 eligible external files synthetic. On matched external examples, additive white noise reduces the checkpoint's correct count from 27 to 14. The findings motivate separate reporting of eligibility, abstention and discrimination. Small cohorts and incomplete upstream model provenance limit inference.

**Index Terms** — speech anti-spoofing, deepfake detection, domain shift, selective classification, calibration.

## I. Introduction

Synthetic speech detection is often evaluated on labeled corpora whose acquisition pipeline differs from consumer recordings. A reviewer may also lack sufficient speech for classification. This study asks whether controlled performance transfers to another corpus and whether an abstention band prevents confident errors under acoustic perturbations. The project contributes an executable local evaluation workflow and a descriptive comparison on small public samples. It does not propose a new neural architecture.

## II. Related work

ASVspoof supports protocol-based testing against synthesis and conversion [1]. Self-supervised speech encoders can be adapted using supervised classification objectives [2, 3]. Graph attention provides another approach to time–frequency modeling [4]. In-the-Wild motivates cross-domain testing [5]. IndicSynth highlights multilingual data and conversion metadata as research needs [6].

## III. Methods

### A. Signal processing

A single audio stream is resampled to mono at 16 kHz. A WebRTC detector operates on 30 ms frames with a −55 dBFS floor. Clips with less than one second of detected speech or excessive clipping are excluded. Up to four seconds per window are evaluated at a two-second stride, supplemented by an end-aligned window. File scores average eligible windows.

### B. Models

MFCCs, temporal derivatives, spectral statistics, energy and pitch form a 149-dimensional vector. We train a balanced Random Forest, a standardized RBF SVM and standardized logistic regression. A four-block CNN processes 64-band log-Mel inputs. The lowest validation loss determines the saved epoch. For these local models, a validation-fitted sigmoid maps window outputs before aggregation. The file threshold maximizes TPR minus FPR. A weighted ensemble minimizes validation log loss subject to nonnegative weights summing to one.

The public classifier [7] uses normalized audio and a two-logit head with the synthetic label at index zero. The training corpus is insufficiently documented. We use the predeclared binary cutoff 0.5 with an optional 0.15 abstention margin. No calibration curve is fitted to evaluation labels.

### C. Study design

We sample 128 train, 48 dev and 64 evaluation recordings from the published LA partitions using seed 42. Source and target identities, VCTK source utterances and available TTS prompt hashes from the official ASVspoof 2019/2021 mapping [8] are checked before feature extraction. We exclude 21 linked development examples. Quality filtering leaves 121, 24 and 64 recordings respectively. Attack IDs A07–A19 are absent from training. External testing uses an independent In-the-Wild sample of 16 files per class, selected before scoring. Source lineage of public online videos is incomplete.

We compare originals, 64 kb/s MP3 and nominal 15 dB white-noise variants, with no training augmentation on test recordings. A separate convenience sample comprises 32 explicitly labeled Hindi rows from the public IndicTTS training partition [9]. Hidden challenge labels are not inferred. Only the public classifier is tested in the Hindi diagnostic.

## IV. Results

**Table I. Performance of fitted classifiers.** Accuracy uses the binary threshold. Coverage applies the additional abstention margin.

| Model | LA accuracy | LA coverage | LA AUC | External accuracy |
|---|---:|---:|---:|---:|
| Random Forest | .891 | .969 | .950 | .536 |
| SVM | .922 | .938 | .938 | .500 |
| Logistic | .813 | .859 | .954 | .500 |
| CNN | .750 | .000 | .884 | .500 |
| Ensemble | .922 | .938 | .938 | .500 |

Four external files failed screening on original audio. The public classifier scored 27/28, with one false positive. MP3 and noise variants each retained 29 files. On the common set of 28, the correct counts were 27, 27 and 14 for original, MP3 and noise conditions. All 15 synthetic files passing the noisy gate were missed. The Hindi binary confusion matrix was [[6,10],[5,11]], with true classes as rows and human first. The checkpoint decided on 24 of 32 recordings under abstention, with 14 correct among those 24.

## V. Discussion and threats to validity

The change from 87.5% positive recall on LA to universal positive prediction in the external SVM evaluation illustrates why both error rates are required. The CNN showed that a score distribution may permit ranking without any decisive predictions under a preset margin. The public model's sensitivity to additive noise suggests that confidence-based rejection alone is insufficient.

This is a descriptive study. Repeated speakers, limited sampling, corpus confounding and reuse of a small validation cohort constrain generalization. The public model's upstream overlap is unknown, including for its 64/64 LA diagnostic. No claim of significance, population-level accuracy or calibrated certainty follows. The study lacks a controlled microphone matrix and a verified Hinglish cohort.

## VI. Conclusion

The local implementation supports repeatable comparison of classifiers with optional abstention. Future work should reserve independent calibration speakers, use matched device and language cohorts, evaluate stronger pretrained baselines and quantify uncertainty by resampling speakers. Individual outputs require independent verification.

## References

[1] X. Wang et al., [ASVspoof 2019](https://doi.org/10.1016/j.csl.2020.101114), Computer Speech & Language, vol. 64, 2020.  
[2] A. Baevski et al., [wav2vec 2.0](https://arxiv.org/abs/2006.11477), 2020.  
[3] H. Tak et al., [Automatic speaker verification spoofing and deepfake detection using wav2vec 2.0 and data augmentation](https://arxiv.org/abs/2202.12233), 2022.  
[4] J. Jung et al., [AASIST](https://arxiv.org/abs/2110.01200), 2021.  
[5] N. M. Müller et al., [Does Audio Deepfake Detection Generalize?](https://arxiv.org/abs/2203.16263), 2022.  
[6] D. V. Sharma et al., [IndicSynth](https://aclanthology.org/2025.acl-long.1070/), ACL, 2025.  
[7] mo-thecreator, [Deepfake audio detection model and configuration](https://huggingface.co/mo-thecreator/Deepfake-audio-detection/tree/e4d9874b493362149cec96ced85f00b00b1a04c0).  
[8] ASVspoof contributors, [2019/2021 source mapping](https://www.asvspoof.org/index2019.html), and X. Liu et al., [ASVspoof 2021](https://arxiv.org/abs/2210.02437), 2022.  
[9] SherryT997, [IndicTTS Deepfake Challenge Data](https://huggingface.co/datasets/SherryT997/IndicTTS-Deepfake-Challenge-Data).
