"""Build a CPU-only INT8 ONNX copy of the pinned Wav2Vec2 model."""
from pathlib import Path
import tempfile

from scripts.download_model import DIGEST, MODEL, digest


def main():
    import torch
    from transformers import Wav2Vec2ForSequenceClassification
    from onnxruntime.quantization import QuantType, quantize_dynamic

    if digest(MODEL / "model.safetensors") != DIGEST:
        raise ValueError("Unexpected checkpoint")
    torch.set_num_threads(2)
    model = Wav2Vec2ForSequenceClassification.from_pretrained(
        str(MODEL), local_files_only=True, use_safetensors=True,
        attn_implementation="eager",
    ).eval()
    if model.config.id2label != {0: "fake", 1: "real"}:
        raise ValueError("Unexpected labels")

    class Logits(torch.nn.Module):
        def __init__(self, classifier):
            super().__init__()
            self.classifier = classifier

        def forward(self, input_values):
            return self.classifier(input_values).logits

    with tempfile.TemporaryDirectory() as folder:
        raw = Path(folder) / "baseline.onnx"
        with torch.inference_mode():
            torch.onnx.export(
                Logits(model).eval(), (torch.zeros((1, 64000)),), str(raw),
                input_names=["input_values"], output_names=["logits"],
                dynamic_axes={"input_values": {1: "samples"}},
                opset_version=17, dynamo=False, external_data=False,
            )
        del model
        target = MODEL / "model.int8.onnx"
        quantize_dynamic(
            str(raw), str(target), weight_type=QuantType.QInt8,
            per_channel=True, op_types_to_quantize=["MatMul", "Gemm"],
        )
    print("INT8 model generated:", target.stat().st_size, "bytes", flush=True)


if __name__ == "__main__":
    main()
