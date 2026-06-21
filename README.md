# Lello's Esfiharia e Pizzaria

Catálogo virtual com checkout integrado ao Mercado Pago e painel administrativo.

- **Backend:** FastAPI + Jinja2 + aiodatalayer (MariaDB)
- **Frontend:** Alpine.js (sem build)
- **Pagamento:** Mercado Pago (preference + webhook)
- **Notificações:** Telegram Bot
- **Deploy:** Docker Compose + Caddy + GitHub Container Registry

Documentação em [`docs/`](docs/):
- [`docs/deploy.md`](docs/deploy.md) — runbook de deploy (Oracle Cloud + Cloudflare)
- [`docs/incidents.md`](docs/incidents.md) — runbook de incidentes
- [`docs/db-access.md`](docs/db-access.md) — acesso remoto ao banco via SSH tunnel
- [`docs/comparacao_catalogo.md`](docs/comparacao_catalogo.md) — diff iFood × Anotaí (preços e itens)
- API ao vivo: `GET /docs` (Swagger gerado pelo FastAPI)

---

## Setup local

### Pré-requisitos
- Python 3.12+
- [`uv`](https://github.com/astral-sh/uv) (`brew install uv` ou `pipx install uv`)
- Docker + Docker Compose
- [`poethepoet`](https://github.com/nat-n/poethepoet) (instalado automaticamente como dev dep)

### 1. Clonar e instalar deps

```bash
git clone git@github.com:nexistown/lellos.git
cd lellos
uv sync
```

### 2. Configurar variáveis de ambiente

```bash
cp .env.development .env
```

Edita `.env` se quiser ajustar credenciais ou senha do admin. Defaults:

| Variável | Default | Descrição |
|---|---|---|
| `DATA_LAYER_HOST` | `localhost` | Host do MariaDB |
| `DATA_LAYER_PORT` | `3306` | Porta |
| `DATA_LAYER_DATABASE` | `local_db` | Nome do banco |
| `DATA_LAYER_USER` | `local_user` | Usuário (não-root) |
| `DATA_LAYER_PASSWORD` | `local_password` | Senha do usuário |
| `MARIADB_ROOT_PASSWORD` | `root_password` | Senha root (só `compose.yml`) |
| `ADMIN_EMAIL` / `ADMIN_NAME` / `ADMIN_PASSWORD` | `admin@mail.com` / `admin` / `Admin@2026` | Admin criado pelo `seed` |
| `APP_ENV` | `development` | Ativa cookies inseguros e desabilita HSTS |

### 3. Subir tudo de uma vez

```bash
poe dev
```

Equivale a: `db-up` → `migrate` → `seed` → `dev-server` (uvicorn em `http://localhost:8000`).

Acessos:
- Catálogo: <http://localhost:8000>
- Admin: <http://localhost:8000/admin/login>
- Swagger: <http://localhost:8000/docs>

### 4. Tasks individuais (`poe`)

| Task | O que faz |
|---|---|
| `poe db-up` | Sobe MariaDB via `compose.yml` |
| `poe db-down` | Derruba MariaDB |
| `poe migrate` | Aplica migrations yoyo (`migrations/*.sql`) |
| `poe seed` | Popula categorias, tamanhos, bordas, settings, admin user |
| `poe create-admin` | Cria admin extra (interativo ou via env) |
| `poe dev-server` | Apenas o uvicorn |
| `poe tunnel` | Cloudflared tunnel (testes MP e2e localmente) |
| `poe fetch-neighborhoods` | Popula bairros via ViaCEP (rodar uma vez por cidade/UF) |
| `poe import-catalog` | Importa produtos do catálogo; suporta `--dry-run` e `--category` |

### 5. Reset completo do banco local

```bash
docker compose down -v
poe dev
```

---

## Estrutura

```
lellos/
├── main.py                  # bootstrap FastAPI + middlewares + rotas
├── migrations/              # SQL puro (yoyo-migrations)
├── scripts/                 # entrypoint, migrate, seed, create_admin, fetch_neighborhoods, import_catalog
├── source/
│   ├── app/                 # controllers (Web, Webhook, admin/*)
│   ├── boot/                # helpers, config
│   ├── core/                # view, controller, security, middlewares
│   ├── models/              # ActiveRecord (DataLayer)
│   └── support/             # serviços OOP (Checkout, MercadoPago, Telegram, ...)
├── shared/assets/           # imagens compartilhadas (SVGs de categoria, logo)
├── storage/images/          # uploads de produtos
├── themes/
│   ├── web/                 # catálogo público
│   └── admin/               # painel
└── docs/                    # documentação
```

### Convenções

- Documentação em pt-BR.
- Funções utilitárias em `source/boot/helpers.py`.
- Controllers **não** terminam com `Controller` (ex: `Web`, `Orders`, `ProductsAdmin`).
- Recursos seguem OOP (classes em `source/support/`).
- Branch naming: `docs/<slug>`, `feat/<slug>`, `fix/<slug>`.
- PRs criados via skill `/pr`.

---

## Integrações externas

### Mercado Pago

Configurar via admin (`/admin` → Configurações):
- `mp_access_token` — `TEST-...` para sandbox, `APP_USR-...` para produção (mesmo prefixo em ambos os ambientes; aba correta no painel MP)
- `mp_webhook_secret` — chave secreta do webhook
- `mp_notification_url` — URL pública do endpoint `/webhook/mercadopago`

Para testar local, expor via tunnel HTTPS (`poe tunnel` + Cloudflare ou `ngrok http 8000`).

### Telegram

- Criar bot via [@BotFather](https://t.me/BotFather), copiar token.
- Iniciar `/start` no bot com a conta admin para gerar `chat_id`.
- `https://api.telegram.org/bot<TOKEN>/getUpdates` retorna o `chat.id`.
- Configurar `telegram_bot_token` + `telegram_chat_id` no admin.

---

## Deploy

Veja [`docs/deploy.md`](docs/deploy.md) para o runbook completo (VPS Oracle Cloud Always Free + Cloudflare + Caddy + GHCR).

Em prod, push na `main` → GitHub Actions buildam imagem em `ghcr.io/nexistown/lellos:latest` → deploy automático na VPS.
