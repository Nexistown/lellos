# Roadmap de Implementação

Fases ordenadas por dependência. Concluir uma antes de avançar para a próxima evita retrabalho.

---

## Fase 0 — Scaffolding (concluída)

- [x] Estrutura de controllers em `source/app/` (convenção Laravel)
- [x] Rotas em `main.py` para todos os 23 endpoints de `docs/endpoints.md`
- [x] Templates Jinja para web (`catalog`, `confirm-purchase`) e admin (`dash`, `login` + partials)
- [x] CSS dos temas web e admin
- [x] Migrations Alembic para todo o schema de `docs/database.md` + tabelas `admin_users` e `sessions`
- [x] `compose.yml` com MariaDB 11 (healthcheck + volume persistente)
- [x] Tasks via `poethepoet` (`dev`, `db-up`, `db-down`, `migrate`)
- [x] Página de login do admin (`/admin/login`) com cookie HTTP-only stub
- [x] `python-dotenv` em deps de produção; `env.py` do Alembic lendo `.env`

---

## Fase 1 — Camada de dados

Pré-requisito de todo o resto. Sem persistência real, controllers seguem stub.

- [x] Models concretos em `source/app/models/`:
  - [x] `Customer`, `Category`, `Product`, `PizzaSize`
  - [x] `Order`, `OrderItem`, `Payment`
  - [x] `BusinessHour`, `Setting`
  - [x] `AdminUser`, `Session`
- [x] Seeders mínimos (categorias, pizza_sizes, settings, 1 admin_user) — script `scripts/seed.py` ou migration de dados
- [x] Task `poe seed` para popular DB local

---

## Fase 2 — Autenticação real do admin

Bloqueia todos os endpoints `/admin/*` antes de implementá-los.

- [x] Hash de senha com `argon2-cli` ou `passlib[bcrypt]` no `Auth.login`
- [x] Geração de token via `secrets.token_urlsafe(48)` e persistência em `sessions`
- [x] Validar credenciais contra `admin_users` (email + hash + active)
- [x] Middleware `source/core/middleware/auth.py` que:
  - Lê cookie `admin_session`
  - Valida token em `sessions` (não expirado)
  - Injeta `request.state.admin_user`
  - Retorna 401/redirect para `/admin/login` se inválido
- [x] Aplicar middleware em todas as rotas `/admin/*` exceto `/admin/login`
- [x] Renderização de erro no template de login (`error` no contexto)
- [ ] Job/script de limpeza de sessões expiradas (`scripts/cleanup_sessions.py`) + task `poe cleanup`
- [x] Cookie `secure=True` quando `APP_ENV=production`

---

## Fase 3 — Catálogo público (read path)

- [x] Implementar `Menu.index` lendo `categories` + `products` + `pizza_sizes` + paletas de imagem
- [x] Implementar `Product.index` com filtro por `category` (slug)
- [x] `Web.index` injeta `menu_json` no template (`<script id="menu-data">`)
- [x] Refatorar `themes/web/assets/js/scripts.js` para ler `menu-data` do DOM em vez de importar `data.js`
- [x] Endpoint `GET /api/menu` testado contra dados reais
- [x] Imagens dos produtos servidas a partir de `storage/images` e upload usando o componente `coffeecode-uploader`

---

## Fase 4 — Checkout + Mercado Pago

- [x] Validar payload do `POST /checkout` com Pydantic
- [x] `Web.checkout`:
  - Upsert em `customers` por `phone`
  - Cálculo de preço (unit/base × multiplier; meio-a-meio = MAX(base_price))
  - Insert em `orders` com `status='aguardando'`
  - Insert em `order_items` com snapshots
- [x] Integração Mercado Pago (SDK oficial ou HTTP direto):
  - `mp_access_token` lido de `settings`
  - Cria preferência com `back_urls.success` e `external_reference`
  - Persiste `mp_preference_id` e `mp_init_point` em `orders`
- [x] `Web.confirm` busca pedido por `order_id`, mascara telefone, retorna 404 se inexistente
- [x] `Webhook.mercadopago`:
  - Validar `x-signature` (HMAC)
  - Buscar payment via API MP
  - Upsert em `payments` (UNIQUE `provider, external_id`)
  - Atualizar `orders.status` conforme status do payment
  - Idempotente (200 mesmo se duplicado)
- [x] Trigger ou validação aplicacional: `total = subtotal + delivery_fee`

---

## Fase 5 — Painel admin (writes)

- [x] `Summary.index` — KPIs reais (queries agregadas)
- [x] `OrderController` — listagem com filtros (status, q, from, to, paginação) + detalhe + update status/notes
- [x] `ProductController` admin — CRUD completo + soft delete (`active=0`)
- [x] Upload de imagem (`POST /admin/api/products/{id}/image`):
  - `multipart/form-data`, validar mime e tamanho (5 MB)
  - Salvar em `shared/assets/images/products/{id}.{ext}` via `coffeecode-uploader`
  - Otimizar via `coffeecode-optimizer` + cropper se necessário
  - Atualizar `products.image_url`
- [x] `ReportController` — queries agregadas para `weekly`, `categories`, `top`
- [x] `SettingController` — read/update key-value em `settings`
- [x] `BusinessHourController` — read/replace dos 7 dias
- [x] Conectar Alpine do `dash.html` aos endpoints reais (substituir mocks)
- [x] Estados de loading/erro nos modais

---

## Fase 6 — Segurança

Auditoria explícita de cada vetor antes de prod.

- [x] CSRF tokens em todos POST/PATCH/PUT/DELETE do admin (gerar por sessão, validar no middleware)
- [ ] Rate limiting no `POST /admin/login` (ex.: `slowapi` — 5/min por IP)
- [x] Auditar uso do `aiodatalayer` para garantir queries parametrizadas (sem string interpolation)
- [x] Auditar `autoescape` do Jinja em todos os templates; flag explícita em campos `| safe`
- [x] Headers de segurança via middleware: `Content-Security-Policy`, `Strict-Transport-Security`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`
- [ ] Validar e sanitizar uploads (mime real via `python-magic`, não só extensão)
- [x] Política de senha mínima ao criar `admin_user` (8+ chars, mix)
- [x] Logs de tentativas de login (sucesso/falha) para detecção
- [x] HTTPS forçado em prod (redirect 301 + HSTS)
- [x] Revisão de variáveis de ambiente sensíveis (não logar tokens MP)

---

## Fase 7 — Integrações externas

- [x] **Mercado Pago (testes):** conta sandbox, `mp_access_token` de teste, fluxo de pagamento end-to-end
- [x] **Bot Telegram:**
  - Criar bot via @BotFather, salvar token em `settings`
  - Helper `source/support/telegram.py` para envio de mensagem
  - Notificar admin a cada novo pedido (`status='aguardando'`)
  - Notificar mudança crítica (`pago`, `cancelado`)
  - Configurar chat_id de destino em `settings`

---

## Fase 8 — Testes

- [x] Adicionar `pytest`, `pytest-asyncio`, `httpx` em dev deps
- [x] Fixture de DB de teste (DB separado ou transação rollback)
- [x] Testes de integração dos endpoints públicos (`/`, `/api/menu`, `/checkout`)
- [x] Testes do webhook (mock de payload MP, idempotência)
- [x] Testes de auth (login OK, falha, expiração, middleware)
- [x] Testes do admin CRUD de produtos
- [x] Cobertura mínima de 70% nos paths críticos (checkout, webhook, auth)
- [x] Task `poe test` e `poe coverage`

---

## Fase 9 — Deploy

- [x] `Dockerfile` multi-stage para a app (build + runtime slim)
- [x] `compose.prod.yml` com app + db + reverse proxy (Traefik ou Nginx)
- [x] Certificado TLS via Let's Encrypt (Traefik resolve auto)
- [x] CI/CD (GitHub Actions):
  - [x] Testes em PR para `main` (workflow `ci.yml` com MariaDB service)
  - [x] Step de testes no `deploy.yml` antes de build/push
  - Build da imagem Docker em merge na `main`
  - Deploy automático para servidor (SSH + `docker compose pull && up -d`)
  - Migrations executadas como step pré-deploy contra DB de prod
- [ ] Estratégia de backup do MariaDB (cron + dump para storage externo)
- [x] Variáveis de ambiente via secret manager (GitHub Secrets / Doppler / Vault)
- [ ] Healthcheck do app exposto (ex.: `GET /healthz`) e configurado no proxy

---

## Fase 10 — Observabilidade

- [ ] Logging estruturado (JSON) com `structlog` ou `loguru`
- [ ] Níveis: INFO em requests, WARNING em 4xx, ERROR em 5xx, DEBUG sob flag
- [ ] Dashboard de logs (Grafana Loki, ou simples `docker logs` + `journalctl`)
- [ ] Métricas básicas: requests/s, latência, erros (Prometheus + Grafana opcional)
- [ ] Alertas: app down, taxa de erro > 5%, falha repetida no webhook MP

---

## Fase 11 — Documentação final

- [x] README com instruções de setup local (passo a passo)
- [x] Runbook de deploy em `docs/deploy.md`
- [x] Runbook de incidentes em `docs/incidents.md` (rollback, restore de backup, MP fora)
- [x] `docs/endpoints.md` substituído pela rota viva `/docs` (Swagger gerado pelo FastAPI)
- [x] Garantir que `/docs` (Swagger auto do FastAPI) está coerente

---

## Backlog — próximas iterações

### CRUD de tamanhos de pizza no admin

Hoje `pizza_sizes` é populado apenas via `scripts/seed.py` e não tem UI. Regras de meio-a-meio são implícitas (qualquer pizza permite). Tornar configurável por tamanho.

- [ ] Migration adicionando `allow_half TINYINT(1) NOT NULL DEFAULT 1` em `pizza_sizes` (com `.rollback.sql`)
- [ ] Atualizar `seed.py` (PIZZA_SIZES) com `allow_half` por entrada (ex: P=0, M/G/GG=1)
- [ ] Endpoints admin `/admin/api/pizza-sizes` (`GET` listagem, `POST` criar, `PATCH` editar, `DELETE` remover) — controller `PizzaSizes` em `source/app/admin/pizza_sizes.py`
- [ ] Schemas Pydantic em `source/app/schemas/admin.py` (`PizzaSizeWrite`, `PizzaSizePatch`)
- [ ] Validar `multiplier > 0`, `size_key` único, `sort_order` único (ou aceitar duplicado)
- [ ] Page `partials/page-tamanhos.html` no admin (lista + modal de edição) + nav no `sidebar.html`
- [ ] Alpine state em `themes/admin/assets/js/scripts.js` para CRUD
- [ ] Backend: `Checkout._price_item` consulta `allow_half` do tamanho; rejeitar `half_product_id` quando `allow_half=0`
- [ ] Frontend público: `serialize_size` inclui `allow_half`; modal de produto esconde toggle "metade/metade" quando size selecionado não permite

### CRUD de bordas recheadas

Bordas recheadas são opcionais por pizza. Disponibilidade depende do **par (sabor, tamanho)** — alguns tamanhos pequenos podem não comportar borda; alguns sabores podem não ser compatíveis. Integra com o CRUD de `pizza_sizes` (acima): a edição do tamanho expõe quais bordas aquele tamanho permite globalmente; o CRUD de produto-pizza expõe a matriz por sabor.

- [ ] Migration `0008_create_pizza_edges` (com `.rollback.sql`):
  - Tabela `pizza_edges` (`id`, `slug` UNIQUE, `name`, `extra_price` DECIMAL(8,2), `active` TINYINT(1), `sort_order` INT, timestamps)
  - Tabela junction `product_size_edges` (`product_id` FK, `pizza_size_id` FK, `pizza_edge_id` FK, UNIQUE(`product_id`, `pizza_size_id`, `pizza_edge_id`)) — presença = combinação permitida
  - FK ON DELETE CASCADE pra limpar overrides quando produto/tamanho/borda forem removidos
- [ ] Models em `source/models/`:
  - `PizzaEdge` (`pizza_edges`)
  - `ProductSizeEdge` (`product_size_edges`, sem timestamps)
- [ ] Atualizar `seed.py`: bordas padrão (catupiry, cheddar, chocolate) com `extra_price` de exemplo
- [ ] Endpoints admin `/admin/api/pizza-edges` (`GET`, `POST`, `PATCH`, `DELETE`) — controller `PizzaEdges` em `source/app/admin/pizza_edges.py`
- [ ] Endpoints admin de matriz por sabor: `GET/PUT /admin/api/products/{id}/edges` recebendo lista de pares `[{size_id, edge_id}]` permitidos — replace estilo `BusinessHourController`
- [ ] Schemas Pydantic em `source/app/schemas/admin.py` (`PizzaEdgeWrite`, `PizzaEdgePatch`, `ProductEdgesReplace` com lista de tuplas)
- [ ] Validar `extra_price >= 0`, `slug` único, integridade referencial (size_id e edge_id existirem ao gravar matriz)
- [ ] Page `partials/page-bordas.html` no admin (lista + modal CRUD) + nav no `sidebar.html`
- [ ] Modal de produto-pizza no admin ganha matriz tamanhos × bordas (checkboxes) — só visível pra produtos da categoria `pizzas`
- [ ] Alpine state em `themes/admin/assets/js/scripts.js` para CRUD de bordas + matriz por produto
- [ ] Backend `Checkout._price_item`:
  - `CheckoutItem` ganha campo `edge_id: int | None`
  - Quando `edge_id` informado: validar que `(product_id, size_id, edge_id)` existe em `product_size_edges`; rejeitar 400 se não permitido
  - Meio-a-meio: validar combinação contra **ambos** os sabores (mesmo size + mesmo edge); preço da borda incide uma vez (não por metade)
  - `unit_price` final = `(base × multiplier) + extra_price` da borda
- [ ] Snapshot em `order_items`: adicionar colunas `edge_id BIGINT NULL`, `edge_name VARCHAR(60) NULL`, `edge_extra_price DECIMAL(8,2) NULL` (mesma migration ou separada)
- [ ] Frontend público:
  - `Web.index` injeta `edges_by_product` (mapa `{product_id: {size_key: [edge]}}`) no menu_json
  - Modal de produto: dropdown de borda visível só pras pizzas; opções filtradas pelo `size_key` selecionado; preço da pizza recalcula somando `extra_price`
  - Quando trocar tamanho ou meio-a-meio, recalcular bordas disponíveis (interseção dos dois sabores)
- [ ] Notificação Telegram: `Telegram.order_created` inclui borda no texto do item
- [ ] Notificação WhatsApp (quando implementada): mesmo

### Notificação WhatsApp para o cliente

Diferente do bot Telegram (notificação interna do admin, configurada pelo dev no `.env`/settings), WhatsApp é notificação **para o cliente** com mensagens **gerenciadas pelo admin no painel**. Cada mudança de `status` do pedido pode disparar template configurável.

- [ ] Escolher provider: **WhatsApp Cloud API** (oficial Meta, exige verificação de business + número dedicado), **Z-API** ou **Evolution API** (third-party, mais permissivos, custo mensal). Documentar trade-offs.
- [ ] Criar tabela `notification_templates` (`id`, `channel='whatsapp'`, `trigger_status`, `enabled`, `body`, `created_at`, `updated_at`) ou guardar em `settings` com prefixo (`wa_template_pago`, `wa_template_preparo`, etc.) — favorece tabela dedicada por escalar pra outros canais.
- [ ] Settings: credenciais do provider (`wa_provider`, `wa_access_token`, `wa_phone_number_id` ou `wa_zapi_instance` — depende da escolha) — em `PUBLIC_KEYS` ou `SECRET_KEYS` conforme sensibilidade.
- [ ] Classe `WhatsApp` em `source/support/whatsapp.py` (mesmo padrão fluente de `MercadoPago`/`Telegram`): `create()` factory carrega creds, `send_message(phone, body)`, `_handle_response`, `WhatsAppError`.
- [ ] Suporte a placeholders no template: `{customer_name}`, `{order_id}`, `{total}`, `{init_point}`, `{status}`. Helper `render_template(body, ctx)` substitui via `str.format_map`.
- [ ] Triggers de envio:
  - `Checkout.process()` — após criar order: dispara template de `aguardando` (link MP, valor, instruções)
  - `Webhook.mercadopago` — em transições (`pago`, `cancelado`)
  - `Orders.update` (admin) — em mudanças manuais (`preparo`, `entrega`, `entregue`)
- [ ] Backend `_notify_customer(order, status)` resolve template enabled → renderiza → envia. Falha não quebra fluxo (try/except + log).
- [ ] Validar telefone (E.164: `+55` + DDD + número) antes de enviar; abortar com warning se inválido.
- [ ] Endpoints admin `/admin/api/notification-templates` (`GET` listagem por canal, `PATCH` editar body/enabled) — controller `NotificationTemplates`.
- [ ] Schemas Pydantic em `source/app/schemas/admin.py` (`NotificationTemplatePatch`).
- [ ] Page `partials/page-notificacoes.html` no admin com lista de status + textarea editável + toggle enabled + preview com dados fake. Item no `sidebar.html`.
- [ ] Alpine state pra CRUD de templates.
- [ ] Idempotência: opcional registrar tabela `notification_log` (`order_id`, `channel`, `status`, `sent_at`, `provider_message_id`) pra auditoria + evitar reenvio duplicado em retries.
- [ ] Documentar em `docs/notificacoes-whatsapp.md` (similar ao `notificacoes-telegram.md`): setup do provider escolhido, custos, limitações, lista de placeholders.

