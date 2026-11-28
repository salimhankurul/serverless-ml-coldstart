#!/usr/bin/env bash
# Write a full inventory of the account resources this project could create (all of them, not
# only "citf7001-*"), so a before/after diff shows that nothing was added or left behind.
# The output contains the account ID: write it OUTSIDE the public repository.
# Usage: scripts/inventory.sh <output-file>
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/env.sh
OUT=${1:?output file (outside the repository)}

{
  echo "# AWS inventory - $(date -u +%Y-%m-%dT%H:%M:%SZ) - region $AWS_REGION (IAM/S3 are global)"
  section() { echo "## $1"; shift; "$@" 2>&1 | tr '\t' '\n' | sed '/^$/d' | sort; }
  section "lambda functions"      aws lambda list-functions --query 'Functions[].FunctionName' --output text
  section "lambda layers"         aws lambda list-layers --query 'Layers[].LayerName' --output text
  section "cloudformation stacks (not deleted)" aws cloudformation list-stacks \
      --query 'StackSummaries[?StackStatus!=`DELETE_COMPLETE`].[StackName,StackStatus]' --output text
  section "log groups"            aws logs describe-log-groups --query 'logGroups[].logGroupName' --output text
  section "s3 buckets"            aws s3api list-buckets --query 'Buckets[].Name' --output text
  section "iam roles"             aws iam list-roles --query 'Roles[].RoleName' --output text
  section "iam policies (local)"  aws iam list-policies --scope Local --query 'Policies[].PolicyName' --output text
  section "ecr repositories"      aws ecr describe-repositories --query 'repositories[].repositoryName' --output text
  section "resources tagged project=$PROJECT_TAG_VALUE" aws resourcegroupstaggingapi get-resources \
      --tag-filters "Key=$PROJECT_TAG_KEY,Values=$PROJECT_TAG_VALUE" --query 'ResourceTagMappingList[].ResourceARN' --output text
} > "$OUT"
echo "wrote $OUT ($(grep -c . "$OUT") lines)"
