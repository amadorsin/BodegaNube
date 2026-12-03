#!/bin/bash
set -e

REGION="us-east-1"
QUEUE_NAME="bodeganube-ordenes-cola"
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
BUCKET_NAME="bodeganube-respaldos-${ACCOUNT_ID}"

echo "=== 1. Provisionando cola Amazon SQS: ${QUEUE_NAME} ==="
QUEUE_URL=$(aws sqs create-queue \
  --queue-name "${QUEUE_NAME}" \
  --region "${REGION}" \
  --query QueueUrl \
  --output text)
echo "Cola SQS disponible en: ${QUEUE_URL}"

echo "=== 2. Provisionando bucket Amazon S3: ${BUCKET_NAME} ==="
if aws s3api head-bucket --bucket "${BUCKET_NAME}" 2>/dev/null; then
  echo "El bucket S3 ${BUCKET_NAME} ya existe."
else
  aws s3 mb "s3://${BUCKET_NAME}" --region "${REGION}"
  echo "Bucket S3 ${BUCKET_NAME} creado correctamente."
fi