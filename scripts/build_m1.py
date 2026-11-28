"""Train and export model M1: a gradient-boosted tree classifier in ONNX format (about 1 MB).

Data: Breast Cancer Wisconsin (Diagnostic), bundled with scikit-learn (569 samples, 30 features,
binary label), so no download is needed. The fixed request payload is the first sample of the
held-out test split; it is written to models/m1_gbt/input.json.

Usage: .venv/bin/python scripts/build_m1.py
Pinned build stack (the exported bytes depend on it): see requirements-dev.txt.
"""
import hashlib
import json
from pathlib import Path

import numpy as np
import sklearn
import skl2onnx
from sklearn.datasets import load_breast_cancer
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.model_selection import train_test_split
from skl2onnx import to_onnx

SEED = 20261118
OUT = Path(__file__).resolve().parents[1] / "models" / "m1_gbt"


def main():
    X, y = load_breast_cancer(return_X_y=True)
    X = X.astype(np.float32)
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.25, random_state=SEED, stratify=y)
    clf = GradientBoostingClassifier(
        n_estimators=600, max_depth=6, learning_rate=0.05, subsample=0.8, random_state=SEED
    ).fit(Xtr, ytr)
    onx = to_onnx(clf, Xtr[:1], options={id(clf): {"zipmap": False}},
                  target_opset={"": 17, "ai.onnx.ml": 3})
    data = onx.SerializeToString()

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "model.onnx").write_bytes(data)
    (OUT / "input.json").write_text(json.dumps({
        "input_name": onx.graph.input[0].name,
        "features": [float(v) for v in Xte[0]],
        "expected_label": int(clf.predict(Xte[:1])[0]),
    }, indent=1))
    print(json.dumps({
        "model": "m1_gbt", "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
        "test_accuracy": round(float(clf.score(Xte, yte)), 4),
        "n_estimators": 600, "max_depth": 6, "input_name": onx.graph.input[0].name,
        "sklearn": sklearn.__version__, "skl2onnx": skl2onnx.__version__,
    }, indent=1))


if __name__ == "__main__":
    main()
