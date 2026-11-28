#!/usr/bin/env bash
# Download the model files used in the study and verify their SHA-256 checksums.
# Usage: scripts/fetch_model.sh <m1_gbt|m2_mobilenetv2|m3_distilbert>
# M1 is not downloaded: it is trained by scripts/build_m1.py and committed (models/m1_gbt/).
set -euo pipefail
cd "$(dirname "$0")/.."

MODEL=${1:?model id}
case "$MODEL" in
  m1_gbt)
    echo "c48800e99a129c7e84a3962ff4224cf628abd74d2efba29caf52a4538837279b  models/m1_gbt/model.onnx" | shasum -a 256 -c -
    exit 0 ;;
  m2_mobilenetv2)
    # ONNX Model Zoo, MobileNetV2 1.0 (ImageNet), opset 12
    BASE="https://github.com/onnx/models/raw/main/validated/vision/classification/mobilenet/model"
    FILES=("mobilenetv2-12.onnx|model.onnx|c0c3f76d93fa3fd6580652a45618618a220fced18babf65774ed169de0432ad5") ;;
  m3_distilbert)
    BASE="https://huggingface.co/Xenova/distilbert-base-uncased-finetuned-sst-2-english/resolve/main"
    FILES=("onnx/model_quantized.onnx|model.onnx|79b45c7fd8c2673aa53615aba07caeb2de798f63a95a2393a365982429c94f7f"
           "tokenizer.json|tokenizer.json|d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66"
           "config.json|config.json|b0e9ec981125ef799f31847b1410053069e7708078bb2236ae05239efdd4d428") ;;
  *) echo "unknown model $MODEL" >&2; exit 1 ;;
esac

mkdir -p "models/$MODEL"
for entry in "${FILES[@]}"; do
  IFS='|' read -r src dst sha <<< "$entry"
  out="models/$MODEL/$dst"
  [ -f "$out" ] || curl -sSfL -o "$out" "$BASE/$src"
  echo "$sha  $out" | shasum -a 256 -c -
done
