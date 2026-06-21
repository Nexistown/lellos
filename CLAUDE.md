# CLAUDE.md — Lello's

Guia para o Claude Code trabalhar neste projeto. Consultar antes de implementar.

## Stack

- **Backend:** FastAPI 0.136 + Jinja2 + `aiodatalayer` (ActiveRecord assíncrono sobre MariaDB 11)
- **Frontend:** Alpine.js sem build, templates Jinja em `themes/web/` e `themes/admin/`
- **Pagamento:** Mercado Pago (preference + webhook HMAC)
- **Notificação:** Telegram Bot
- **Deploy:** Docker Compose + Caddy + GHCR + VPS Oracle Cloud
- **Migrations:** yoyo-migrations, SQL puro em `migrations/*.sql` (com `.rollback.sql` par)
- **Pacotes:** `uv` + `poethepoet`. Python 3.12+

## Layout

```
main.py                       # bootstrap FastAPI + rotas
source/
  app/                        # controllers
    web.py, webhook.py, products.py
    neighborhoods.py          # GET /api/neighborhoods (público)
    delivery_zones.py         # GET /api/delivery-zones (público)
    admin/                    # rotas /admin/* (auth + CSRF)
    schemas/                  # Pydantic (checkout, admin)
  boot/config.py              # constantes (cookies, paletas)
  boot/helpers.py             # passwd, mask_phone, format_brl, ...
  core/
    controller.py             # base com View+Message
    middlewares.py            # auth_middleware
    security.py               # CSRF, SecurityHeadersMiddleware
    view.py                   # wrapper Jinja2Templates
  models/                     # DataLayer (ActiveRecord)
  support/                    # serviços OOP (Checkout, MercadoPago, Telegram, StoreStatus, Upload)
themes/
  web/, admin/                # templates + assets
shared/assets/                # SVGs/logo (servidos /shared/assets)
storage/images/               # uploads runtime (gitignored)
migrations/                   # NNNN_name.sql + .rollback.sql
scripts/
  migrate.py, seed.py, create_admin.py, docker-entrypoint.sh
  fetch_neighborhoods.py      # popula tabela `neighborhoods` via ViaCEP
  import_catalog.py           # importa produtos do catálogo (Anotaí como ref de preço)
tests/
  unit/                       # sem DB
  integration/                # MariaDB necessário (skip se ausente)
docs/                         # pt-BR
```

## Convenções

- **Idioma:** docs e mensagens em pt-BR.
- **Controllers** não têm sufixo `Controller` (ex: `Web`, `Webhook`, `ProductsAdmin`, `Orders`). Herdam de `source.core.controller.Controller`.
- **Models** herdam `DataLayer` e ficam em `source/models/<single>.py`.
- **Services/helpers stateful** vão em `source/support/` como classes OOP fluentes (`MercadoPago.create() → ...`).
- **Rotas** registradas em `main.py` com `app.add_api_route(...)` ou via `admin_router` (já carrega `auth_middleware` + `verify_csrf`).
- **Branch:** `feat/<slug>`, `fix/<slug>`, `docs/<slug>`, `chore/<slug>`. PRs via skill `/pr`.

## Comandos comuns

| Comando | Propósito |
|---|---|
| `poe dev` | db-up + migrate + seed + uvicorn (one-shot dev) |
| `poe dev-server` | só uvicorn (DB já rodando) |
| `poe tunnel` | Cloudflare tunnel `lellos-dev` (testes MP e2e) |
| `poe migrate` | aplica yoyo |
| `poe seed` | popula categorias, tamanhos, bordas, settings, admin |
| `poe create-admin` | cria admin extra |
| `poe fetch-neighborhoods` | popula `neighborhoods` via ViaCEP (rodar uma vez por cidade) |
| `poe import-catalog` | importa produtos do catálogo; `--dry-run`, `--category SLUG` |
| `poe test` | pytest (unit sempre; integration skip se sem DB) |
| `poe coverage` | coverage run + report (fail_under=70) |
| `poe db-up` / `db-down` | sobe/derruba MariaDB |

## Padrões de DB (`aiodatalayer`)

```python
# query simples
row = await Product().find("id = :id AND active = 1", id=42).fetch()

# lista
rows = await Product().find("active = 1").order("id ASC").fetch(all=True)

# insert/update — set attrs e save()
p = Product()
p.category_id = 1
p.name = "Coca"
saved = await p.save()  # retorna self com id preenchido

# soft delete por convenção: active=0
p.active = 0
await p.save()
```

### Pitfalls

- **`%` em LIKE/DATE_FORMAT** → asyncmy interpreta como format string. Sempre via parâmetro:
  - `find("name LIKE :q", q=f"%{term}%")`
  - SQL literal precisa escapar: `DATE_FORMAT(d, '%%Y-%%m-01')`
- **Timestamps**: tabelas de log/snapshot (`payments`, `order_items`, `pizza_sizes`) precisam `model._timestamps = False` antes do `save()` quando o schema não tem `updated_at`.
- **Settings**: tudo em `settings` (key/value). Lê via `await Setting().find_setting(key, default)`. Tokens MP/Telegram **não** ficam em env — admin edita via UI.

## Segurança

- **CSRF**: writes admin requerem header `X-CSRF-Token`; login usa `csrf_token` em form. Token em `request.session`. Middlewares em `source/core/security.py`.
- **Auth**: cookie `admin_session` (HttpOnly, Secure em prod). Validado por `auth_middleware` em todas as rotas `/admin/*` exceto `/admin/login`.
- **Senhas**: bcrypt via `boot.helpers.passwd` / `passwd_verify`. Política mínima em `is_password_valid`.
- **MP webhook**: assinatura HMAC `id:<id>;request-id:<req>;ts:<ts>;` validada se `mp_webhook_secret` estiver setado. Sem secret → log warn e segue (dev local).
- **Headers**: `SecurityHeadersMiddleware` injeta CSP, X-Frame, nosniff, Referrer-Policy. HSTS só com `APP_ENV=production`.
- **HTTPS**: redirect 301 em `APP_ENV=production` via `HTTPSRedirectMiddleware`.

## Checkout

`source/support/checkout.py` faz:

1. Valida loja aberta (`StoreStatus.current()` lê `business_hours`).
2. Para cada item: detecta categoria (`slug.startswith("pizzas")` → tem tamanhos).
   - Pizza: `unit_price = max(base, half_base) × multiplier`. Meio-a-meio = MAX dos dois `base_price`.
   - Não-pizza: usa `unit_price` direto.
3. `delivery_fee` de `settings.delivery_fee`; zera se subtotal ≥ `free_delivery_min`.
4. Upsert `customer` por `phone` (digits-only).
5. Cria `order` (`status='aguardando'`) + `order_items` (snapshot de nome/imagem/preço).
6. `MercadoPago.create_preference()` → grava `mp_preference_id` + `mp_init_point` no order.

Falha no MP **não** quebra checkout — log warn e segue. Cliente vê tela de confirmação mesmo sem `init_point`.

## Webhook MP

`source/app/webhook.py`:
- Idempotente: UNIQUE `(provider, external_id)` em `payments` → upsert.
- Mapping de status: `MercadoPago.map_payment_status()` (approved→pago, rejected/cancelled/refunded→cancelado, resto→pending sem mudar order).
- Retorna 200 mesmo em casos ignorados (sem payment_id, order não encontrado, external_reference não numérico).

## Frontend público

- `Web.index` injeta `menu_json` em `<script id="menu-data">`. Alpine lê do DOM (sem fetch separado).
- Cart e customer persistidos em `localStorage` (`lellos:cart`, `lellos:customer`). Pós-checkout só limpa cart.
- Imagens de produto: `image_url` salva relativa (`/storage/images/...`). Fallback de paleta via `IMAGE_PALETTES` em `boot/config.py`.
- **Frete por zona**: checkout busca `/api/delivery-zones` + `/api/neighborhoods` no `init()`. Bairro selecionado via `<select>` da lista canônica; frete calculado pelo match com `zone.neighborhoods[]`. Banner exibe "a partir de · varia por bairro" quando há zonas ativas.

## Painel admin

- **Sem estilo inline no admin.** Sempre usar as classes CSS do tema (`modal-overlay`, `modal`, `modal-header`, `modal-body`, `modal-footer`, `form-group`, `form-label`, `form-input`, `btn`, `btn-primary`, `btn-ghost`, `btn-sm`, `page-header`, `page-title`). Estilo inline causou bug real: `x-show` + `display:flex` inline — Alpine sobrescreve para `display:block` ao mostrar, quebrando centramento de modal.
- Alpine consome APIs `/admin/api/*` reais; mocks removidos.
- Polling a cada 30s em pedidos novos com toast.
- `topbar` calcula `storeOpen` no client a partir de `business_hours` carregadas no boot (não pinga server).
- **Zonas de frete**: tag-input com datalist de bairros (`neighborhoodsMaster` de `/api/neighborhoods`) + helper de busca por CEP via ViaCEP. Bairros salvos como array JSON no campo `neighborhoods` da zona.

## Testes

- `tests/conftest.py` sobrescreve env pra `lellos_test`, cria DB via root, aplica migrations, trunca entre testes (FK off).
- `pytest.mark.integration` skipa se MariaDB ausente (CI tem service container).
- `asyncio_mode = "auto"` — não precisa decorar testes async.
- Para mockar HTTP externo (MP, Telegram), patcha `Class.create` retornando fake. Não mocka `httpx` direto.

## Deploy

- Push `main` → CI roda testes → workflow `Deploy` (manual `workflow_dispatch`) builda imagem em GHCR e SSH na VPS.
- VPS: `compose.prod.yml` (app + db + caddy). Migrations rodam no entrypoint do container.
- Env de prod: `.env` na VPS (não commitado). `.env.production.example` documenta chaves esperadas.
- Backups, logs, runbooks: `docs/deploy.md`, `docs/incidents.md`.

