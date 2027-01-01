# -*- coding: utf-8 -*-
"""Rebuild the ONNX models shipped in models/ (only needed if you change vocab.py / knowledge.py).

    pip install ultralytics open_clip_torch onnx onnxslim transformers sentencepiece
    pip install git+https://github.com/ultralytics/CLIP.git
    python tools/build_models.py detector | identifier | names | all
"""
import os, sys
import numpy as np
import torch
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tpov import vocab, knowledge
OUT = os.path.join(ROOT, "models")


def detector():
    from ultralytics import YOLOE
    m = YOLOE("yoloe-26l-seg.pt")
    m.set_classes(vocab.PROMPTS, m.get_text_pe(vocab.PROMPTS))
    f = m.export(format="onnx", imgsz=960, dynamic=True, simplify=True, opset=17)
    os.replace(f, os.path.join(OUT, "detector.onnx"))


class Vision(torch.nn.Module):
    def __init__(self, m):
        super().__init__()
        self.m = m

    def forward(self, x):
        return torch.nn.functional.normalize(self.m.encode_image(x), dim=-1)


NAME = "ViT-B-16-SigLIP2-256"


def identifier():
    """Image encoder (fp16)."""
    import open_clip, onnx
    from onnxruntime.transformers.float16 import convert_float_to_float16
    model = Vision(open_clip.create_model(NAME, pretrained="webli").eval())
    tmp = os.path.join(OUT, "identifier32.onnx")
    torch.onnx.export(model, torch.zeros(2, 3, 256, 256), tmp, input_names=["image"],
                      output_names=["emb"], dynamic_axes={"image": {0: "n"}, "emb": {0: "n"}},
                      opset_version=17, dynamo=False)
    onnx.save(convert_float_to_float16(onnx.load(tmp), keep_io_types=True),
              os.path.join(OUT, "identifier.onnx"))
    os.remove(tmp)


def names():
    """Text side: one embedding per name in knowledge.py / vocab.py."""
    import open_clip
    model = open_clip.create_model(NAME, pretrained="webli").eval()
    tok = open_clip.get_tokenizer(NAME)
    data = {"scale": np.float32(model.logit_scale.exp().item())}
    cats = knowledge.catalogs()
    cats["label"] = [(n, [f"a photo of a {p}", f"a close-up of a {p}", p])
                     for n, p in zip(vocab.LABELS, vocab.PROMPTS)]
    for cat, items in cats.items():
        k = max(len(p) for _, p in items)
        flat = [p[j % len(p)] for _, p in items for j in range(k)]
        embs = []
        with torch.no_grad():
            for i in range(0, len(flat), 192):
                embs.append(torch.nn.functional.normalize(
                    model.encode_text(tok(flat[i:i + 192])), dim=-1))
        e = torch.cat(embs).view(len(items), k, -1).mean(1)
        data[cat] = torch.nn.functional.normalize(e, dim=-1).numpy().astype(np.float16)
        data[cat + "_names"] = np.array([n for n, _ in items])
    np.savez_compressed(os.path.join(OUT, "knowledge.npz"), **data)


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    for fn in (detector, identifier, names):
        if what in (fn.__name__, "all"):
            fn()
