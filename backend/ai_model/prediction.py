"""Reconnaissance d'un signe à partir des points MediaPipe : NumPy et ONNX Runtime."""
from pathlib import Path
import json
import numpy as np
import onnxruntime as ort
from .pretraitement_video import pretraiter_points

EXPORT = Path(__file__).resolve().parent / "export_modele"
LABELS = json.loads((EXPORT / "metadata.json").read_text(encoding="utf-8"))["labels"]
SESSION = ort.InferenceSession(EXPORT / "modele_tcn.onnx", providers=["CPUExecutionProvider"])


def predire(points, valid, fps, top=3):
    """Renvoie les `top` signes les plus probables : [{"signe": str, "score": float}, ...]."""
    entree = pretraiter_points(points, valid, fps, EXPORT / "metadata.json")
    logits = SESSION.run(["logits"], {"entree": entree})[0][0]
    scores = np.exp(logits - logits.max())
    scores /= scores.sum()
    return [{"signe": LABELS[i], "score": float(scores[i])} for i in np.argsort(-scores)[:top]]
