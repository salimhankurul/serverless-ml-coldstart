"""AWS Lambda handler for the cold-start benchmark: one handler for all three ONNX models.

Everything that belongs to the cold start (library import, tokenizer/input preparation and
model loading) runs at module level, i.e. in the Lambda INIT phase. No warm-up inference is run.

The model is described by model/spec.json:
  kind = "tabular" (M1): fixed feature vector from model/input.json
  kind = "image"   (M2): fixed seeded tensor of the given shape
  kind = "text"    (M3): request text (or a default sentence) tokenized per request;
                         tokenizers is imported only for this kind
"""
import json
import os
import time

_t0 = time.perf_counter()
import numpy as np  # noqa: E402
import onnxruntime as ort  # noqa: E402

MODEL_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "model")
with open(os.path.join(MODEL_DIR, "spec.json"), encoding="utf-8") as _f:
    SPEC = json.load(_f)
KIND = SPEC["kind"]
if KIND == "text":
    from tokenizers import Tokenizer  # noqa: E402

_t_import = time.perf_counter()

_tokenizer = None
_fixed_feeds = None
if KIND == "text":
    _tokenizer = Tokenizer.from_file(os.path.join(MODEL_DIR, "tokenizer.json"))
    _tokenizer.enable_truncation(max_length=SPEC.get("max_length", 128))
elif KIND == "tabular":
    with open(os.path.join(MODEL_DIR, "input.json"), encoding="utf-8") as _f:
        _inp = json.load(_f)
    _fixed_feeds = {_inp["input_name"]: np.array([_inp["features"]], dtype=np.float32)}
elif KIND == "image":
    _rng = np.random.default_rng(SPEC["seed"])
    _fixed_feeds = {SPEC["input_name"]: _rng.standard_normal(SPEC["shape"]).astype(np.float32)}
else:
    raise ValueError(f"unknown model kind {KIND}")

_session = ort.InferenceSession(
    os.path.join(MODEL_DIR, "model.onnx"), providers=["CPUExecutionProvider"]
)
_input_names = {i.name for i in _session.get_inputs()}
_t_load = time.perf_counter()

INIT_INFO = {
    "model_id": SPEC["model_id"],
    "import_ms": round((_t_import - _t0) * 1000, 2),
    "load_ms": round((_t_load - _t_import) * 1000, 2),
    "ort_version": ort.__version__,
    "numpy_version": np.__version__,
    "cpu_count": os.cpu_count(),
}
_invocations = 0

DEFAULT_TEXT = "The service answered quickly and the result was correct."


def lambda_handler(event, context):
    global _invocations
    _invocations += 1
    if KIND == "text":
        text = (event or {}).get("text", DEFAULT_TEXT)
        enc = _tokenizer.encode(text)
        feeds = {
            "input_ids": np.array([enc.ids], dtype=np.int64),
            "attention_mask": np.array([enc.attention_mask], dtype=np.int64),
        }
        feeds = {k: v for k, v in feeds.items() if k in _input_names}
    else:
        feeds = _fixed_feeds
    t = time.perf_counter()
    out = _session.run(None, feeds)[0]
    infer_ms = (time.perf_counter() - t) * 1000
    # M1 returns a label vector; M2/M3 return logits (batch x classes).
    label = int(out[0]) if out.ndim == 1 else int(np.argmax(out[0]))
    return {
        "label": label,
        "infer_ms": round(infer_ms, 3),
        "invocation_in_env": _invocations,
        **INIT_INFO,
    }
