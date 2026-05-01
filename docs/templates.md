# Especificação — Templates

Engine: Jinja2 (`starlette.templating.Jinja2Templates`, diretório `themes/`).
Helper de URL: `url_for('shared.assets'|'web.assets'|'admin.assets', path='...')`.

Convenção: arquivos em `kebab-case`. Layout base: `_theme.html`. Partials em `themes/{escopo}/partials/`.

> A maior parte da interatividade hoje é Alpine.js consumindo dados client-side. Esta spec lista o que **cada template precisa do backend** quando a integração ocorrer. Variáveis marcadas com **(Alpine)** são lidas via JS hoje, mas devem ser fornecidas pelo backend (em `<script type="application/json">` ou via `/api/...`) na fase final.

---

## Tronco — `themes/web/_theme.html`

Layout base do site público. Define os blocks abaixo.

| Block          | Quando sobrescrever                                                            |
|----------------|--------------------------------------------------------------------------------|
| `title`        | Título da aba do navegador.                                                    |
| `body_class`   | Classe semântica no `<body>` (`page-catalog`, `page-confirm`).                 |
| `head_extra`   | `<meta>`, `<link>` específicos da página (Open Graph, etc.).                   |
| `content`      | Corpo principal.                                                               |
| `scripts`      | Sobrescreve scripts padrão (raramente necessário).                             |
| `scripts_extra`| Scripts inline da página (ex.: dados embutidos para o Alpine).                 |

Recursos carregados pelo layout:
- `shared.assets/js/data.js` (catálogo client-side — temporário)
- `shared.assets/images/logo.png` (em partials)
- `web.assets/css/style.css`
- `web.assets/js/scripts.js`
- Alpine.js + HTMX via CDN

---

## `themes/web/catalog.html`

Cardápio principal.

**Variáveis esperadas (backend):**
- `menu` *(Alpine)* — estrutura do cardápio: lista de categorias, cada uma com `slug`, `label`, `icon`, `items[]`. Pizzas trazem `sizes[]`. Esquema completo em `endpoints.md` → `/api/menu`.
- `image_palettes` *(Alpine)* — `{ image_key: { bg: '#hex' } }`.
- `banner_text` — texto do banner de delivery (atualmente hardcoded em `partials/banner.html`).

**Inclui:**
- `partials/header.html`
- `partials/banner.html`
- `partials/search.html`
- `partials/pills.html`
- `partials/section-head.html`
- `partials/grid.html`
- `partials/empty.html`
- `partials/cart-bar.html`
- `partials/modal-product.html`
- `partials/modal-cart.html`
- `partials/modal-checkout.html`

### Partials do catálogo

| Partial                   | Recursos                                                                 |
|---------------------------|--------------------------------------------------------------------------|
| `header.html`             | Logo (`shared.assets/images/logo.png`). Botão do carrinho (Alpine).     |
| `banner.html`             | Texto do banner. Sugestão: `{{ banner_text or "Entrega grátis..." }}`.  |
| `search.html`             | Estado Alpine `searchQuery`.                                             |
| `pills.html`              | `MENU_DATA` (categorias).                                                |
| `section-head.html`       | Estado Alpine `activeCategory`, `searchQuery`, `filteredItems`.          |
| `grid.html`               | `filteredItems` (Alpine). Cada item exige `id`, `name`, `description`, `image`, `popular`, `price.unit` ou `basePrice`. |
| `empty.html`              | Sem dados.                                                                |
| `cart-bar.html`           | `cartCount`, `cartTotal` (Alpine).                                        |
| `modal-product.html`      | `selectedItem`, `selectedSize`, `isHalfHalf`, `halfItem`, `qty`, `unitPrice`. Para pizzas usa `MENU_DATA.pizzas.sizes`. |
| `modal-cart.html`         | `cart[]` (Alpine).                                                       |
| `modal-checkout.html`     | `customerName`, `customerPhone`. Submete via `confirmCheckout()` que precisa apontar para `POST /checkout`. |

> **Migração recomendada:** transformar `confirmCheckout()` em `fetch('/checkout', { method: 'POST', body: JSON.stringify({ customer, items }) })` e redirecionar para `init_point` retornado.

---

## `themes/web/confirm-purchase.html`

Confirmação de pedido. Renderizada em `GET /pedido/confirmado?order_id=...`.

**Variáveis esperadas:**
- `order` — `{ id, status, total, created_at }`
- `customer` — `{ name, phone_masked }`
- `support_whatsapp` — número internacional sem símbolos (ex.: `5586999999999`)

**Inclui:**
- `partials/confirm-top.html`
- `partials/confirm-body.html`

### Partials de confirmação

| Partial               | Recursos                                                                 |
|-----------------------|--------------------------------------------------------------------------|
| `confirm-top.html`    | Estático.                                                                |
| `confirm-body.html`   | Renderiza `order.id`, `customer.name`, `customer.phone_masked`. Botão WhatsApp aponta para `https://wa.me/{{ support_whatsapp }}?text=...`. |

> **Migração recomendada:** substituir o JS que lê `URLSearchParams` por valores Jinja diretos:
> ```html
> <div class="number">#{{ order.id }}</div>
> <strong>{{ customer.name }}</strong>
> <span>{{ customer.phone_masked }}</span>
> ```
> O bloco em `scripts.js` que faz `getElementById('order-number').textContent = ...` deve ser removido após a migração.

---

## Tronco — `themes/admin/_theme.html`

Layout do painel administrativo. Mesmos blocks do `_theme` web.

Recursos:
- `shared.assets/js/data.js` (compartilha `IMAGE_PALETTES` e potencialmente `MENU_DATA` para preview)
- `admin.assets/css/style.css`
- `admin.assets/js/scripts.js`

---

## `themes/admin/dash.html`

Painel inteiro (SPA-like). Inclui sidebar, topbar, 5 páginas (alternadas via `x-show="page === '...'"`) e 2 modais.

**Variáveis esperadas (mínimas para render inicial):**
- `current_user` — `{ name, email, initials }` para sidebar (hoje hardcoded "Lello's Admin").
- `initial_state` *(opcional)* — JSON serializado para hidratar Alpine sem fetch inicial:
  ```json
  {
    "summary":   { ... },
    "orders":    [ ... ],
    "products":  [ ... ],
    "settings":  { ... },
    "hours":     [ ... ]
  }
  ```

**Inclui:**
- `partials/sidebar.html`
- `partials/topbar.html`
- `partials/page-dashboard.html`
- `partials/page-pedidos.html`
- `partials/page-produtos.html`
- `partials/page-relatorios.html`
- `partials/page-config.html`
- `partials/modal-order.html`
- `partials/modal-product.html`

### Partials do admin

| Partial                  | Endpoints / Recursos                                                  |
|--------------------------|-----------------------------------------------------------------------|
| `sidebar.html`           | Logo (`shared.assets`). `pendingCount` derivado de `orders[]`.        |
| `topbar.html`            | `pageTitle` (Alpine). Link "Ver Cardápio" → `/`.                      |
| `page-dashboard.html`    | `GET /admin/api/summary` + `GET /admin/api/reports/weekly` (gráfico). Lista resumida usa primeiros 6 itens de `orders[]`. |
| `page-pedidos.html`      | `GET /admin/api/orders?status=&q=`. `PATCH /admin/api/orders/{id}` ao mudar status no `<select>`. |
| `page-produtos.html`     | `GET /admin/api/products?category=&q=`. CRUD via `POST/PATCH/DELETE /admin/api/products`. Toggle ativo → `PATCH { active }`. |
| `page-relatorios.html`   | `GET /admin/api/summary` (parte do mês) + `/admin/api/reports/categories` + `/admin/api/reports/top` + `/admin/api/reports/weekly` (variante mensal). |
| `page-config.html`       | `GET /admin/api/settings` e `GET /admin/api/business-hours`. Botão "Salvar Configurações" → `PATCH /admin/api/settings` + `PUT /admin/api/business-hours`. |
| `modal-order.html`       | `GET /admin/api/orders/{id}` ao abrir. Botão "Salvar" → `PATCH /admin/api/orders/{id}`. |
| `modal-product.html`     | `POST` ou `PATCH /admin/api/products`. Upload de imagem → `POST /admin/api/products/{id}/image`. |

---

## Recursos estáticos compartilhados

Servidos por `app.mount("/shared/assets", ...)`:

| Arquivo                       | Onde é usado                                            |
|-------------------------------|---------------------------------------------------------|
| `images/logo.png`             | `web/partials/header.html`, `web/confirm-purchase.html`, `admin/partials/sidebar.html` |
| `js/data.js`                  | `web/_theme.html`, `admin/_theme.html` (carregado antes do Alpine). Define `MENU_DATA` e `IMAGE_PALETTES`. |

> Quando `/api/menu` estiver pronto, `data.js` pode ser reduzido a apenas `IMAGE_PALETTES` (que continua útil para o admin pré-visualizar produtos novos antes do upload de imagem real).

---

## Convenções para novos templates

1. Sempre estender `_theme.html` do escopo correto (`web` ou `admin`).
2. Partials que sirvam apenas a uma página vivem em `partials/`. Se forem reutilizáveis entre web e admin, mover para `themes/shared/partials/` (criar quando necessário).
3. URLs de assets: **sempre** via `url_for(...)`. Nunca caminhos relativos.
4. Nomes em `kebab-case`. Layout base `_theme.html` (com underscore proposital para destacar).
5. Texto em pt-BR. Atributos `lang="pt-BR"` no `<html>`.
