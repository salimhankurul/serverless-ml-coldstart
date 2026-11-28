#!/usr/bin/env bash
# Deploy one configuration as its own CloudFormation (SAM) stack.
# Usage: scripts/deploy.sh <model_id> <x86_64|arm64> <memory_mb> [zip|img]
#   zip: package from scripts/build_zip.sh, uploaded to the artifact bucket (infra/template.yaml)
#   img: container image from scripts/build_image.sh, already in ECR (infra/template-image.yaml)
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/env.sh

MODEL=${1:?model id}
ARCH=${2:?arch}
MEM=${3:?memory MB}
PACK=${4:-zip}
ARCH_SHORT=$([ "$ARCH" = "x86_64" ] && echo x86 || echo arm)
CONFIG_ID="${MODEL%%_*}-${ARCH_SHORT}-${PACK}-${MEM}"       # e.g. m3-x86-zip-512, m3-x86-img-512
FUNCTION_NAME="${NAME_PREFIX}-${CONFIG_ID}"
STACK_NAME="${NAME_PREFIX}-${CONFIG_ID}"

if [ "$PACK" = "img" ]; then
  URI_FILE="build/${MODEL}-${ARCH}/image_uri.txt"
  [ -f "$URI_FILE" ] || { echo "missing $URI_FILE - run scripts/build_image.sh $MODEL $ARCH" >&2; exit 1; }
  aws cloudformation deploy \
    --stack-name "$STACK_NAME" \
    --template-file infra/template-image.yaml \
    --capabilities CAPABILITY_IAM CAPABILITY_AUTO_EXPAND \
    --tags "$PROJECT_TAG_KEY=$PROJECT_TAG_VALUE" "config=$CONFIG_ID" \
    --parameter-overrides FunctionName="$FUNCTION_NAME" Architecture="$ARCH" \
        MemorySize="$MEM" ImageUri="$(cat "$URI_FILE")" \
    --no-fail-on-empty-changeset
  echo "deployed $FUNCTION_NAME (config $CONFIG_ID)"
  aws lambda get-function-configuration --function-name "$FUNCTION_NAME" \
    --query '{arch:Architectures[0],mem:MemorySize,package:PackageType,state:State}'
  exit 0
fi
[ "$PACK" = "zip" ] || { echo "unknown packaging $PACK" >&2; exit 1; }

ZIP="build/${MODEL}-${ARCH}/${MODEL}-${ARCH}.zip"
[ -f "$ZIP" ] || { echo "missing $ZIP - run scripts/build_zip.sh $MODEL $ARCH" >&2; exit 1; }
KEY="packages/$(shasum -a 256 "$ZIP" | cut -c1-16)/${MODEL}-${ARCH}.zip"

# Artifact bucket (private, encrypted, tagged). Removed by scripts/cleanup.sh.
# Several deploys may run in parallel: tolerate "bucket already created by us".
if ! aws s3api head-bucket --bucket "$ARTIFACT_BUCKET" >/dev/null 2>&1; then
  if aws s3api create-bucket --bucket "$ARTIFACT_BUCKET" \
      --create-bucket-configuration LocationConstraint="$AWS_REGION" >/dev/null 2>&1; then
    echo "created bucket $ARTIFACT_BUCKET"
  fi
  aws s3api head-bucket --bucket "$ARTIFACT_BUCKET"
  aws s3api put-public-access-block --bucket "$ARTIFACT_BUCKET" --public-access-block-configuration \
    BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
  aws s3api put-bucket-tagging --bucket "$ARTIFACT_BUCKET" \
    --tagging "TagSet=[{Key=$PROJECT_TAG_KEY,Value=$PROJECT_TAG_VALUE}]"
fi
# The key contains the package hash, so an existing object is the same package.
if ! aws s3api head-object --bucket "$ARTIFACT_BUCKET" --key "$KEY" >/dev/null 2>&1; then
  aws s3 cp --only-show-errors "$ZIP" "s3://$ARTIFACT_BUCKET/$KEY"
fi

aws cloudformation deploy \
  --stack-name "$STACK_NAME" \
  --template-file infra/template.yaml \
  --capabilities CAPABILITY_IAM CAPABILITY_AUTO_EXPAND \
  --tags "$PROJECT_TAG_KEY=$PROJECT_TAG_VALUE" "config=$CONFIG_ID" \
  --parameter-overrides FunctionName="$FUNCTION_NAME" Architecture="$ARCH" \
      MemorySize="$MEM" CodeBucket="$ARTIFACT_BUCKET" CodeKey="$KEY" \
  --no-fail-on-empty-changeset

echo "deployed $FUNCTION_NAME (config $CONFIG_ID)"
aws lambda get-function-configuration --function-name "$FUNCTION_NAME" \
  --query '{arch:Architectures[0],mem:MemorySize,runtime:Runtime,codeSize:CodeSize,sha:CodeSha256,state:State}'
