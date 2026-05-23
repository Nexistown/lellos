# Deploy — Fly.io

Setup inicial (executar uma vez). Após isso, deploy via GitHub Actions (`workflow_dispatch`).

## Pré-requisitos

```bash
# Instalar flyctl
brew install flyctl

# Login
flyctl auth login
```

## 1. Criar app da aplicação

```bash
flyctl launch --name lellos --region gru --no-deploy
```

> `--no-deploy` — cria o app sem subir ainda. O `fly.toml` já está no repo.

## 2. Volume de uploads

```bash
flyctl volumes create uploads --size 1 --region gru --app lellos
```

## 3. Secrets da aplicação

```bash
flyctl secrets set \
  SESSION_SECRET_KEY="<gere com: openssl rand -hex 32>" \
  DATA_LAYER_DATABASE="lellos" \
  DATA_LAYER_USER="app" \
  DATA_LAYER_PASSWORD="<senha forte>" \
  --app lellos

# Opcionais
flyctl secrets set LOGTAIL_TOKEN="<token>" --app lellos
```

> `APP_ENV`, `DATA_LAYER_DRIVER`, `DATA_LAYER_HOST`, `DATA_LAYER_PORT` já estão no `fly.toml [env]` — não precisam de secret.

## 4. Criar app do banco (MariaDB)

```bash
# Criar o app lellos-db
flyctl apps create lellos-db

# Volume para dados
flyctl volumes create mariadb_data --size 1 --region gru --app lellos-db

# Subir máquina MariaDB
flyctl machine run mariadb:11 \
  --app lellos-db \
  --region gru \
  --name mariadb \
  --memory 256 \
  --volume mariadb_data:/var/lib/mysql \
  --env MARIADB_DATABASE=lellos \
  --env MARIADB_USER=app \
  --env MARIADB_PASSWORD="<mesma senha do step 3>" \
  --env MARIADB_ROOT_PASSWORD="<senha root>" \
  --env MARIADB_INNODB_BUFFER_POOL_SIZE=48M \
  --env MARIADB_INNODB_LOG_BUFFER_SIZE=2M \
  --env MARIADB_TMP_TABLE_SIZE=8M \
  --env MARIADB_MAX_HEAP_TABLE_SIZE=8M
```

> `lellos-db.internal` resolve via rede privada Fly.io — sem expor porta pública.

## 5. Primeiro deploy

```bash
flyctl deploy --remote-only --app lellos
```

Migrations rodam automaticamente no entrypoint.

## 6. Criar admin inicial

```bash
flyctl ssh console --app lellos
# dentro do container:
/app/.venv/bin/python -m scripts.create_admin
```

## 7. Domínio customizado

```bash
flyctl certs add lellosesfiharia.com.br --app lellos
flyctl certs add www.lellosesfiharia.com.br --app lellos
```

Fly exibe os registros DNS a configurar (CNAME ou A). TLS provisionado automaticamente via Let's Encrypt.

## 8. Secret no GitHub Actions

No repositório → Settings → Secrets → Actions:

| Secret | Valor |
|---|---|
| `FLY_API_TOKEN` | `flyctl auth token` |

## Deploys futuros

Via GitHub: **Actions → Deploy → Run workflow**

Ou direto:
```bash
flyctl deploy --remote-only
```

## Comandos úteis

```bash
flyctl status --app lellos          # status das máquinas
flyctl logs --app lellos            # logs em tempo real
flyctl ssh console --app lellos     # shell no container (sem gerenciar chaves)
flyctl volumes list --app lellos    # ver volumes
flyctl machine list --app lellos-db # ver máquina do banco
```

## Acesso ao banco de dados

### Via shell do container (rede privada)

```bash
flyctl ssh console --app lellos
mysql -h lellos-db.internal -u app -p lellos
```

### Via túnel local (TablePlus / DBeaver / Sequel Pro)

```bash
# abre túnel localhost:3306 → lellos-db:3306
flyctl proxy 3306:3306 --app lellos-db
```

Com o túnel aberto, conectar qualquer cliente MySQL em:

| Campo | Valor |
|---|---|
| Host | `127.0.0.1` |
| Porta | `3306` |
| Usuário | `app` |
| Banco | `lellos` |

> Autenticação via `flyctl` — sem gerenciar chaves SSH ou expor porta pública do banco.

## Rollback

```bash
# Listar releases
flyctl releases --app lellos

# Voltar para release anterior
flyctl deploy --image <image-from-release> --app lellos
```
