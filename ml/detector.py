"""CPU runtime. The classifier is loaded only once per server process."""

import logging
import os
import threading

import numpy as np

from scripts.download_model import DIGEST, MODEL, REV, digest

UNAVAILABLE = "AI model unavailable. Please configure a trained model to enable voice detection."
REAL, FAKE, UNKNOWN, POOR = (
    "Likely Real Human Voice",
    "Likely AI-Generated Voice",
    "Uncertain Result",
    "Insufficient Audio Quality",
)


def decide(score, threshold=0.5, margin=0.15):
    if score is None or abs(score - threshold) < margin:
        return UNKNOWN
    return FAKE if score >= threshold else REAL


class Detector:
    def __init__(self):
        self.lock = threading.Lock()
        self.loaded = False
        self.predict = None
        self.name = os.getenv("VOX_MODEL", "wav2vec2")
        self.version = REV[:10]
        self.threshold = 0.5
        self.margin = 0.15
        self.calibrated = False

    def load(self):
        with self.lock:
            if not self.loaded:
                try:
                    if self.name == "wav2vec2" and os.getenv("RENDER") == "true":
                        self._onnx()
                        self.loaded = True
                        return self
                    import torch

                    torch.set_num_threads(int(os.getenv("VOX_THREADS", "4")))
                    if self.name == "wav2vec2":
                        self._pretrained()
                    else:
                        from ml.experiment import deployment

                        self.predict, self.threshold, self.margin, self.version = deployment(
                            self.name
                        )
                        self.calibrated = True
                except Exception:
                    logging.exception("Could not initialize local model")
                self.loaded = True
        return self

    def _onnx(self):
        import onnxruntime as ort

        options = ort.SessionOptions()
        options.intra_op_num_threads = 1
        options.inter_op_num_threads = 1
        options.enable_cpu_mem_arena = False
        options.enable_mem_pattern = False
        options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_BASIC
        options.add_session_config_entry("session.disable_prepacking", "1")
        session = ort.InferenceSession(
            str(MODEL / "model.int8.onnx"), sess_options=options,
            providers=["CPUExecutionProvider"],
        )

        def predict(wave):
            wave = np.asarray(wave, dtype=np.float32)
            x = ((wave - wave.mean()) / np.sqrt(wave.var() + 1e-7))[None, :]
            logits = session.run(["logits"], {"input_values": x})[0][0]
            probabilities = np.exp(logits - logits.max())
            return float(probabilities[0] / probabilities.sum())

        self.predict = predict
        self.version = REV[:10] + "-int8"

    def _pretrained(self):
        import torch
        from transformers import Wav2Vec2FeatureExtractor, Wav2Vec2ForSequenceClassification

        if digest(MODEL / "model.safetensors") != DIGEST:
            raise ValueError("Unexpected checkpoint")
        extract = Wav2Vec2FeatureExtractor.from_pretrained(str(MODEL), local_files_only=True)
        dtype = torch.float16 if os.getenv("RENDER") == "true" else torch.float32
        model, info = Wav2Vec2ForSequenceClassification.from_pretrained(
            str(MODEL), local_files_only=True, use_safetensors=True, output_loading_info=True, dtype=dtype
        )
        if (
            model.config.id2label != {0: "fake", 1: "real"}
            or extract.sampling_rate != 16000
            or not extract.do_normalize
            or info["missing_keys"]
            or info["mismatched_keys"]
        ):
            raise ValueError(f"Incompatible classifier {info}")
        model.eval()

        @torch.inference_mode()
        def predict(wave):
            x = extract(wave, sampling_rate=16000, return_tensors="pt").input_values.to(dtype=dtype)
            return float(model(x).logits.float().softmax(-1)[0, 0])

        self.predict = predict

    def status(self):
        return dict(
            name=self.name,
            version=self.version,
            available=self.predict is not None,
            message="" if self.predict else UNAVAILABLE,
            calibrated=self.calibrated,
            threshold=self.threshold,
            margin=self.margin,
        )

    def score(self, wave):
        if not self.predict:
            return None
        value = self.predict(wave)
        if not np.isfinite(value) or not 0 <= value <= 1:
            raise ValueError("Invalid model score")
        return float(value) if self.calibrated else round(float(value), 6)

    def explain(self, wave, score):
        """Local temporal sensitivity on one actual window."""
        impacts = []
        for chunk in np.array_split(np.arange(len(wave)), 4):
            altered = wave.copy()
            altered[chunk] = 0
            impacts.append(round(score - self.score(altered), 5))
        return impacts


engine = Detector()
