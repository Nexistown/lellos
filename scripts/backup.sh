#!/bin/sh
set -e

HOST="${DATA_LAYER_HOST:-lellos-db.internal}"
PORT="${DATA_LAYER_PORT:-3306}"
DATE=$(date +%Y-%m-%d_%H-%M)
FILENAME="lellos-${DATE}.sql.gz"

echo "[backup] iniciando dump: ${FILENAME}"

mysqldump \
  -h "${HOST}" \
  -P "${PORT}" \
  -u "${DATA_LAYER_USER}" \
  -p"${DATA_LAYER_PASSWORD}" \
  --single-transaction \
  --routines \
  --triggers \
  "${DATA_LAYER_DATABASE}" \
  | gzip > "/tmp/${FILENAME}"

SIZE=$(du -sh "/tmp/${FILENAME}" | cut -f1)
echo "[backup] dump concluído: ${SIZE}"

echo "[backup] enviando para Tigris..."
aws s3 cp "/tmp/${FILENAME}" "s3://${BUCKET_NAME}/backups/${FILENAME}" \
  --endpoint-url "${AWS_ENDPOINT_URL_S3}"

echo "[backup] concluído: s3://${BUCKET_NAME}/backups/${FILENAME}"
