# Viva preparation · 70 questions and answers

**1. What does VoxGuard AI detect?**

It estimates whether speech resembles human or synthetic examples learned by a classifier.

**2. Can it identify the person who spoke?**

No. There is no speaker identity model.

**3. Can it prove that a voice was cloned?**

No. The supported classifiers have only human and synthetic labels.

**4. What is a deepfake voice?**

Speech generated or transformed by a model to sound like a human voice.

**5. What is the difference between TTS and voice conversion?**

TTS generates speech from text. Conversion changes characteristics of an existing recording.

**6. Why process audio locally?**

Voice data can reveal identity and private information. Local processing avoids sending it to a hosted classifier.

**7. Why is 16 kHz used?**

The selected checkpoint expects 16,000 audio samples per second.

**8. What is the Nyquist frequency here?**

Half of 16 kHz, or 8 kHz.

**9. Why convert to mono?**

The model expects one sequence of samples.

**10. Why keep the original for playback?**

It lets a reviewer hear what was submitted without listening to the model's resampled copy.

**11. What is FFmpeg doing?**

It decodes supported containers and codecs and produces mono float samples.

**12. Why inspect actual file contents?**

An extension can be incorrect. FFprobe checks the container and stream layout.

**13. What is VAD?**

Voice activity detection estimates which frames contain speech.

**14. What if a file contains silence?**

The system reports insufficient quality and returns no model score.

**15. What is clipping?**

The waveform reaches the recording limit and some of its shape is lost.

**16. How is background noise estimated?**

The system uses non-speech frame levels or a low energy percentile when few quiet frames exist.

**17. Why avoid aggressive denoising?**

It may remove useful artifacts or create new ones.

**18. What is a waveform?**

Amplitude plotted over time.

**19. What is a spectrogram?**

A view of frequency energy changing over time.

**20. What is the Mel scale?**

A frequency scale that approximates how listeners perceive pitch differences.

**21. What is an MFCC?**

A compact coefficient representing the broad shape of the log-Mel spectrum.

**22. What are delta features?**

They summarize how features change over time. Delta-delta features measure changes in that movement.

**23. What is spectral centroid?**

The frequency-weighted center of the spectrum.

**24. What is spectral bandwidth?**

The spread of frequency energy around the centroid.

**25. What is spectral rolloff?**

The frequency below which a specified fraction of spectral energy lies.

**26. What is spectral flatness?**

A comparison of geometric and arithmetic spectral means that helps describe noise-like texture.

**27. What does zero-crossing rate measure?**

How often the waveform changes sign.

**28. What is RMS?**

The square root of mean squared amplitude, a measure of signal strength.

**29. Is pitch the same as loudness?**

No. Pitch relates to periodic frequency. Loudness is influenced by signal level and hearing.

**30. Why 149 features?**

120 cepstral summaries, 14 contrast values, 12 other summaries and three pitch measures.

**31. How does a Random Forest work?**

Many decision trees learn from sampled data and combine their outputs.

**32. How does an SVM work?**

It finds a boundary with a large margin. An RBF kernel permits curved boundaries.

**33. Why standardize features?**

Features measured in large units could dominate distances or optimization.

**34. Why logistic regression?**

It gives a fast, interpretable linear baseline for a binary task.

**35. What does a CNN learn?**

Small filters learn local spectrogram patterns. Deeper layers combine them.

**36. Why use dropout?**

It randomly disables some activations during training to reduce dependence on a small set of features.

**37. What is batch normalization?**

It stabilizes intermediate feature distributions during training.

**38. Why use global average pooling?**

It summarizes each learned feature map while keeping the classifier small.

**39. What is Wav2Vec2?**

A model that learns speech representations from waveform data.

**40. Why is a classification head needed?**

A speech representation alone has no trained mapping to the human and synthetic classes.

**41. Which output is synthetic?**

The public model maps index zero to fake. The locally trained models use positive class one.

**42. Why use overlapping windows?**

A speech event near a boundary can be captured more completely in a neighboring window.

**43. Why can averaging miss a partial fake?**

A short synthetic passage can be diluted by many genuine windows.

**44. How does occlusion work?**

Mute one quarter of the most suspicious window and measure how the model score changes.

**45. Does a large occlusion change prove manipulation?**

No. It shows model sensitivity and may reflect the artificial silence.

**46. Why separate train, validation and test sets?**

Train fits parameters, validation selects settings, and test measures performance after selection.

**47. What is data leakage?**

Information shared across partitions can make an evaluation easier than real deployment.

**48. How did you check leakage?**

We checked speaker groups, VCTK source links and decoded hashes, and excluded later linked examples.

**49. What is class imbalance?**

One class is more frequent. Training uses class weights to address it.

**50. Why save the best epoch?**

Later training can reduce training loss while increasing validation loss. Epoch six had the best CNN validation loss.

**51. What is calibration?**

A method for aligning model outputs with observed frequencies on separate labeled data.

**52. What is the difference between score and accuracy?**

A score concerns one recording. Accuracy counts correct decisions over labeled recordings.

**53. What is a false positive?**

A genuine recording incorrectly called synthetic.

**54. What is a false negative?**

Synthetic speech incorrectly called genuine.

**55. What are precision and recall?**

Precision asks how many flagged files were synthetic. Recall asks how many synthetic files were found.

**56. What is F1?**

The harmonic mean of precision and recall.

**57. What is balanced accuracy?**

The average of sensitivity and specificity.

**58. What is ROC-AUC?**

A measure of how well scores rank positive examples above negatives across thresholds.

**59. What is EER?**

The operating point where the false positive and false negative rates are equal.

**60. What is coverage?**

The proportion of eligible files on which the uncertainty policy makes a decision.

**61. What happened to the CNN?**

It got 48 of 64 binary decisions correct but its scores all fell within the uncertainty band.

**62. Why keep the ensemble optional?**

It tied the SVM at 59 correct binary decisions out of 64 and transferred poorly.

**63. What did the external study show?**

The SVM called every eligible external recording synthetic, showing a serious domain shift.

**64. What happened with noise?**

At nominal 15 dB white noise the public model missed all 15 eligible synthetic examples.

**65. Can you claim 95% accuracy?**

No. The cohorts are small, and the public checkpoint's training overlap is unknown.

**66. Does it work in Hindi and Hinglish?**

The Hindi diagnostic was weak at 17 of 32 binary decisions correct. Hinglish remains untested.

**67. What is stored in SQLite?**

Optional metadata, scores, derived plots and interval summaries. Raw audio is discarded.

**68. Why FastAPI and React?**

FastAPI handles typed requests and documentation. React manages interactive playback and results.

**69. Why use Colab?**

The local computer lacks CUDA. A GPU can make larger fine-tuning runs practical.

**70. What would you improve first?**

Collect independent, device-matched multilingual recordings and test noise-aware training on unseen speakers.
