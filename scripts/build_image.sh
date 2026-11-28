#!/usr/bin/env bash
# Build and push the Lambda container image for one model and one architecture, without Docker.
# The package directory of the zip build (build/<model>-<arch>/pkg from scripts/build_zip.sh: the
# same handler, libraries and model files) is added as one layer under /var/task on top of the AWS
# base image for Python 3.12, pinned by digest. Equivalent Dockerfile:
#   FROM public.ecr.aws/lambda/python:3.12-<arch>@<digest>
#   COPY pkg/ ${LAMBDA_TASK_ROOT}/
#   CMD ["handler.lambda_handler"]      (set as ImageConfig.Command in infra/template-image.yaml)
# Needs: crane (go-containerregistry). Credentials go to build/docker-config (deleted by cleanup).
# Usage: scripts/build_image.sh <m1_gbt|m2_mobilenetv2|m3_distilbert> <x86_64|arm64>
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/env.sh

MODEL=${1:?model id}
ARCH=${2:?x86_64 or arm64}
case "$ARCH" in   # retrieved 2026-11-29
  arm64)  BASE="public.ecr.aws/lambda/python@sha256:6a85625dcd11cf36782ae736d8ebb86289d730e824320c09429c40edf27cd09e" ;;
  x86_64) BASE="public.ecr.aws/lambda/python@sha256:553b38b6a4155d6d111320f8b2494405d3e622f63cee95c063051b02c4eeeb52" ;;
  *) echo "unknown arch $ARCH" >&2; exit 1 ;;
esac
PKG="build/${MODEL}-${ARCH}/pkg"
[ -d "$PKG" ] || { echo "missing $PKG - run scripts/build_zip.sh $MODEL $ARCH" >&2; exit 1; }

export DOCKER_CONFIG="$PWD/build/docker-config"
mkdir -p "$DOCKER_CONFIG"; [ -f "$DOCKER_CONFIG/config.json" ] || echo '{}' > "$DOCKER_CONFIG/config.json"
REPO="${NAME_PREFIX}-coldstart"
REGISTRY="${ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com"
if ! aws ecr describe-repositories --repository-names "$REPO" >/dev/null 2>&1; then
  aws ecr create-repository --repository-name "$REPO" \
    --tags "Key=$PROJECT_TAG_KEY,Value=$PROJECT_TAG_VALUE" >/dev/null 2>&1 || true
  aws ecr describe-repositories --repository-names "$REPO" >/dev/null
fi
aws ecr get-login-password | crane auth login "$REGISTRY" -u AWS --password-stdin >/dev/null

LAYER="build/${MODEL}-${ARCH}/layer.tar"
.venv/bin/python scripts/make_layer.py "$PKG" "$LAYER" >/dev/null
TAG="${MODEL}-${ARCH}-$(shasum -a 256 "$LAYER" | cut -c1-12)"
crane append --base "$BASE" --new_layer "$LAYER" --new_tag "$REGISTRY/$REPO:$TAG" >/dev/null
DIGEST=$(crane digest "$REGISTRY/$REPO:$TAG")
echo "$REGISTRY/$REPO@$DIGEST" > "build/${MODEL}-${ARCH}/image_uri.txt"
SIZE=$(crane manifest "$REGISTRY/$REPO@$DIGEST" | .venv/bin/python -I -c \
  "import json,sys; m=json.load(sys.stdin); print(sum(l['size'] for l in m['layers']))")
echo "image: $REPO:$TAG  digest: $DIGEST  compressed_bytes: $SIZE"
echo "$SIZE" > "build/${MODEL}-${ARCH}/image_bytes.txt"
