# Especificação — Endpoints

Stack: FastAPI + Jinja2 + aiodatalayer.
Padrão de URLs: `kebab-case`. JSON em `snake_case`.
Autenticação admin: sugerido cookie de sessão (HTTP-only) protegendo prefixo `/admin*`.

## Mapa geral

```
Web (público)
  GET  /                              → catalog.html
  GET  /pedido/confirmado             → confirm-purchase.html
  POST /checkout                      → cria pedido + preferência MP

API (consumida pelo Alpine no front)
  GET  /api/menu                      → catálogo completo (categorias + itens + sizes)
  GET  /api/products?category=slug    → produtos de uma categoria

Webhook
  POST /webhook/mercadopago           → notificação de pagamento

Admin (autenticado)
  GET    /admin                       → dash.html
  GET    /admin/api/summary           → KPIs do dashboard
  GET    /admin/api/orders            → lista de pedidos (com filtros)
  GET    /admin/api/orders/{id}       → detalhe
  PATCH  /admin/api/orders/{id}       → atualiza status / observações
  GET    /admin/api/products          → lista de produtos
  POST   /admin/api/products          → cria produto
  PATCH  /admin/api/products/{id}     → atualiza
  DELETE /admin/api/products/{id}     → soft delete (active=0)
  POST   /admin/api/products/{id}/image → upload de imagem
  GET    /admin/api/reports/weekly    → faturamento últimos 7 dias
  GET    /admin/api/reports/categories→ vendas por categoria
  GET    /admin/api/reports/top       → top 5 produtos
  GET    /admin/api/settings          → configurações
  PATCH  /admin/api/settings          → atualiza configurações
  GET    /admin/api/business-hours    → horários
  PUT    /admin/api/business-hours    → substitui horários
```

---

## Web

### `GET /`

Renderiza `web/catalog.html`.

**Contexto Jinja:**
- `menu` — lista de categorias com produtos ativos (ver `templates.md`).
- `pizza_sizes` — lista de tamanhos de pizza.
- `settings.banner` — texto do banner.
- `settings.mp_public_key` — usado se for adotado o SDK do MP no front.

> Estado atual: o front usa `MENU_DATA` em `shared/assets/js/data.js`. Migração sugerida: o backend serializa o cardápio em `<script id="menu-data" type="application/json">{{ menu_json | safe }}</script>` e o `scripts.js` lê esse blob em vez de importar `data.js`.

### `GET /pedido/confirmado`

Renderiza `web/confirm-purchase.html`.

**Query params:**
- `order_id` (obrigatório) — ID público do pedido.

**Contexto Jinja:**
- `order` — `{ id, status, total, created_at }`
- `customer` — `{ name, phone }` (telefone já mascarado server-side, ex.: `(86) 99999****`)
- `support_whatsapp` — número de suporte para o botão WhatsApp.

Se `order_id` ausente ou inexistente → 404.

### `POST /checkout`

Cria o pedido e a preferência no Mercado Pago.

**Request (JSON):**
```json
{
  "customer": { "name": "Maria Silva", "phone": "11987654321" },
  "items": [
    { "product_id": 4, "size_key": "g", "qty": 1, "half_product_id": 7 },
    { "product_id": 10, "qty": 2 }
  ],
  "notes": null
}
```

**Response 200:**
```json
{
  "order_id": 1042,
  "init_point": "https://www.mercadopago.com.br/checkout/v1/redirect?pref_id=...",
  "preference_id": "..."
}
```

**Erros:**
- 400 — payload inválido / produto inativo / size_key inexistente
- 422 — validação Pydantic
- 502 — falha ao criar preferência no MP

**Lógica:**
1. Upsert `customers` por `phone`.
2. Para cada item: busca `product`, calcula preço (`unit_price` ou `base_price * size.multiplier`); pizza meio-a-meio usa `MAX(base_price)`.
3. Insere `orders` com `status='aguardando'`, `subtotal`, `total`.
4. Insere `order_items` com snapshots.
5. Cria preferência MP com `back_urls.success = {BASE}/pedido/confirmado?order_id={id}`, `external_reference = order.id`.
6. Salva `mp_preference_id` e `mp_init_point` em `orders`.

---

## API pública (alimenta o Alpine)

### `GET /api/menu`

Substitui `data.js` quando a migração ocorrer.

**Response 200:**
```json
{
  "categories": [
    {
      "slug": "esfihas",
      "label": "Esfihas",
      "icon": "🫓",
      "items": [
        {
          "id": 1,
          "name": "Esfiha de Carne",
          "description": "Carne moída...",
          "image_key": "esfiha-carne",
          "price": { "unit": 6.0 },
          "popular": false
        }
      ]
    },
    {
      "slug": "pizzas",
      "label": "Pizzas",
      "icon": "🍕",
      "sizes": [
        { "key": "p", "label": "Pequena", "multiplier": 0.80 },
        { "key": "m", "label": "Média",   "multiplier": 1.00 },
        { "key": "g", "label": "Grande",  "multiplier": 1.30 },
        { "key": "gg", "label": "Gigante","multiplier": 1.60 }
      ],
      "items": [
        {
          "id": 4,
          "name": "Margherita",
          "basePrice": 35.0,
          "image_key": "pizza-margherita",
          "popular": true
        }
      ]
    }
  ],
  "image_palettes": { "esfiha-carne": { "bg": "#C8151B" }, "...": {} }
}
```

### `GET /api/products?category=esfihas`

Apenas itens de uma categoria. Usado se o front quiser lazy-load por aba (otimização).

---

## Webhook

### `POST /webhook/mercadopago`

Notificação `payment.created` / `payment.updated`.

**Headers relevantes:** `x-signature` (validar HMAC quando configurado).

**Lógica:**
1. Buscar detalhes via `GET https://api.mercadopago.com/v1/payments/{id}` com `mp_access_token`.
2. Localizar `order` por `external_reference`.
3. Upsert em `payments` (chave `(provider, external_id)`).
4. Atualizar `orders.status`:
   - `approved` → `pago`
   - `rejected` / `cancelled` → `cancelado`
   - `pending` / `in_process` → mantém `aguardando`
5. Responder 200 sempre que o evento foi processado (mesmo que duplicado).

---

## Admin

Todos os endpoints `/admin/api/*` retornam JSON. `/admin` retorna HTML.

### `GET /admin`

Renderiza `admin/dash.html`. Não recebe contexto além de configurações iniciais (a SPA Alpine carrega o resto via API).

**Contexto Jinja sugerido:**
- `current_user` — `{ name, email }` para sidebar.
- `settings` — `{ banner, ... }` para pré-popular formulário (opcional).

### `GET /admin/api/summary`

KPIs do dashboard.

**Response:**
```json
{
  "today": {
    "orders_count": 34,
    "revenue": 1847.00,
    "in_preparation": 7,
    "avg_ticket": 54.30,
    "top_product": { "name": "Combo Família", "qty": 11 },
    "orders_delta_pct": 12,
    "revenue_delta_pct": 8
  },
  "month": {
    "revenue": 38420.00,
    "orders_count": 712,
    "avg_ticket": 53.96,
    "cancellations": 18,
    "cancellations_pct": 2.5,
    "revenue_delta_pct": 21
  }
}
```

### `GET /admin/api/orders`

**Query params:**
- `status` (opcional) — `aguardando|pago|preparo|entrega|entregue|cancelado`
- `q` (opcional) — busca por nome do cliente ou ID
- `from`, `to` (opcional) — datas ISO
- `page`, `page_size`

**Response:**
```json
{
  "items": [
    {
      "id": 1042,
      "client": "Maria Silva",
      "phone": "(11) 98765-4321",
      "items_summary": "1 Combo Família + 2 Cokes",
      "total": "R$ 131,90",
      "status": "preparo",
      "time": "19:43",
      "created_at": "2026-04-30T19:43:00-03:00"
    }
  ],
  "page": 1,
  "page_size": 50,
  "total": 8
}
```

### `GET /admin/api/orders/{id}`

Detalhe completo:

```json
{
  "id": 1042,
  "client": "Maria Silva",
  "phone": "(11) 98765-4321",
  "status": "preparo",
  "time": "19:43",
  "total": "R$ 131,90",
  "subtotal": "R$ 131,90",
  "delivery_fee": "R$ 0,00",
  "notes": null,
  "order_items": [
    { "name": "Combo Família", "qty": 1, "unit": "R$ 119,90", "sub": "R$ 119,90" },
    { "name": "Coca-Cola 2L",  "qty": 2, "unit": "R$ 14,00",  "sub": "R$ 28,00"  }
  ],
  "payment": {
    "provider": "mercadopago",
    "status": "approved",
    "external_id": "1234567890",
    "paid_at": "2026-04-30T19:45:12-03:00"
  }
}
```

### `PATCH /admin/api/orders/{id}`

```json
{ "status": "preparo", "notes": "Cliente pediu sem cebola" }
```

### `GET /admin/api/products`

**Query params:** `category`, `q`, `active` (`true`/`false`/`all`).

**Response (lista):**
```json
[
  {
    "id": "p1",
    "name": "Esfiha de Carne",
    "category": "Esfihas",
    "price_label": "R$ 6,00",
    "image_key": "esfiha-carne",
    "active": true,
    "popular": false
  }
]
```

### `POST /admin/api/products`

```json
{
  "category_id": 1,
  "name": "Esfiha de Atum",
  "description": "Atum com cream cheese...",
  "image_key": "esfiha-atum",
  "unit_price": 7.00,
  "popular": false,
  "active": true
}
```

Para pizzas, enviar `base_price` em vez de `unit_price`.

### `PATCH /admin/api/products/{id}` / `DELETE /admin/api/products/{id}`

`DELETE` faz soft delete (`active=0`). Para reativar, `PATCH { "active": true }`.

### `POST /admin/api/products/{id}/image`

`multipart/form-data` com campo `file`. Limite 5 MB, aceita `image/jpeg|png|webp`. Salva em `shared/assets/images/products/{id}.{ext}` e atualiza `products.image_url`.

### `GET /admin/api/reports/weekly`

```json
{
  "days": [
    { "day": "Seg", "val": "1.2k", "pct": 60,  "today": false },
    { "day": "Dom", "val": "1.8k", "pct": 92,  "today": true  }
  ]
}
```

### `GET /admin/api/reports/categories`

```json
[
  { "name": "Pizzas",  "pct": 48, "value": "R$ 18.442", "color": "#C8151B" },
  { "name": "Combos",  "pct": 28, "value": "R$ 10.758", "color": "#E67E22" }
]
```

### `GET /admin/api/reports/top`

```json
[
  { "name": "Combo Família", "qty": 142, "revenue": "R$ 17.028" }
]
```

### `GET /admin/api/settings` / `PATCH /admin/api/settings`

```json
{
  "mp_url": "https://www.mercadopago.com.br/checkout/...",
  "banner": "🛵 Entrega grátis acima de R$ 60,00",
  "free_delivery_min": 60,
  "delivery_fee": 0,
  "delivery_time": "40-60",
  "whatsapp": "(11) 99999-9999",
  "instagram": "@lellos.pizzaria"
}
```

### `GET /admin/api/business-hours` / `PUT /admin/api/business-hours`

```json
[
  { "day": "Segunda-feira", "weekday": 0, "open": true, "from": "18:00", "to": "23:00" }
]
```

---

## Códigos de status

| Código | Quando usar                                            |
|--------|--------------------------------------------------------|
| 200    | Sucesso com corpo                                      |
| 201    | Criação (POST `/checkout`, POST `/admin/api/products`) |
| 204    | DELETE bem-sucedido                                    |
| 400    | Erro de domínio (produto inativo, size inexistente)    |
| 401    | Sessão admin ausente                                   |
| 403    | Sessão sem permissão                                   |
| 404    | Recurso inexistente                                    |
| 409    | Conflito (ex.: status inválido para a transição)       |
| 422    | Validação Pydantic                                     |
| 502    | Falha em integração externa (MP)                       |
