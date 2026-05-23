# Backup — MariaDB

Backup diário automático via Fly.io scheduled machine + Tigris object storage.

## Arquitetura

```
[Fly Machine: lellos-backup]  (roda diariamente, para ao terminar)
        ↓ mysqldump --single-transaction
        ↓ gzip
[Tigris bucket: lellos-backups]  (S3-compatível, 5GB free, rede privada Fly)
```

## Setup inicial (uma vez)

### 1. Criar app de backup

```bash
fly apps create lellos-backup
```

### 2. Criar bucket Tigris e setar secrets AWS automaticamente

```bash
fly storage create --name lellos-backups --app lellos-backup
```

> Saída inclui `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_ENDPOINT_URL_S3`, `BUCKET_NAME` — já setados como secrets no `lellos-backup`.

### 3. Setar credenciais do banco

```bash
fly secrets set \
  DATA_LAYER_USER="app" \
  DATA_LAYER_PASSWORD="<senha do banco>" \
  --app lellos-backup
```

### 4. Deploy

```bash
fly deploy --config fly.backup.toml --app lellos-backup
```

A machine roda imediatamente para validar, depois agenda execução diária.

---

## Retenção — 30 dias

Configurar lifecycle policy no bucket para deletar backups com mais de 30 dias:

```bash
aws s3api put-bucket-lifecycle-configuration \
  --bucket lellos-backups \
  --endpoint-url "$(fly secrets list --app lellos-backup | grep AWS_ENDPOINT | awk '{print $2}')" \
  --lifecycle-configuration '{
    "Rules": [{
      "ID": "delete-old-backups",
      "Filter": {"Prefix": "backups/"},
      "Status": "Enabled",
      "Expiration": {"Days": 30}
    }]
  }'
```

---

## Verificar backups

```bash
# listar arquivos no bucket
aws s3 ls s3://lellos-backups/backups/ \
  --endpoint-url "<AWS_ENDPOINT_URL_S3>"

# logs da última execução
fly logs --app lellos-backup
```

## Restaurar backup

```bash
# 1. baixar dump
aws s3 cp s3://lellos-backups/backups/lellos-YYYY-MM-DD_HH-MM.sql.gz /tmp/restore.sql.gz \
  --endpoint-url "<AWS_ENDPOINT_URL_S3>"

# 2. restaurar via proxy local
fly proxy 3306:3306 --app lellos-db
# em outro terminal:
gunzip < /tmp/restore.sql.gz | mysql -h 127.0.0.1 -u app -p lellos
```
