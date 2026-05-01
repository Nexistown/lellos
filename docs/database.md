# Especificação — Banco de Dados

Driver: MariaDB (via `aiodatalayer`).
Charset: `utf8mb4`. Engine: `InnoDB`.
Convenções: `snake_case`, PKs `id BIGINT UNSIGNED AUTO_INCREMENT`, timestamps `created_at`/`updated_at`.

## Visão geral dos relacionamentos

```
categories  1───N  products  1───N  order_items  N───1  orders  N───1  customers
                              │                   │
                              └── half_product_id │
                                                  │
                                            pizza_sizes (referência por chave)

orders  1───N  payments
business_hours, settings — tabelas isoladas de configuração
```

Fluxo principal (cliente faz compra):

1. Cliente preenche dados no checkout → cria `customers` (ou reusa por `phone`).
2. Cria `orders` com `status='aguardando'` + `order_items` snapshotando preço.
3. Backend gera preferência no Mercado Pago, salva `mp_preference_id`.
4. Cliente paga no MP. Webhook atualiza `payments` + `orders.status='pago'`.
5. Admin progride status: `preparo` → `entrega` → `entregue`.

---

## Tabelas

### `customers`

| Coluna       | Tipo            | Constraints                  | Notas                                    |
|--------------|-----------------|------------------------------|------------------------------------------|
| id           | BIGINT UNSIGNED | PK, AUTO_INCREMENT           |                                          |
| name         | VARCHAR(120)    | NOT NULL                     |                                          |
| phone        | VARCHAR(20)     | NOT NULL, UNIQUE             | Apenas dígitos (DDD + número, ex. `11987654321`) |
| created_at   | DATETIME        | NOT NULL DEFAULT CURRENT_TIMESTAMP |                                    |
| updated_at   | DATETIME        | NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP | |

Index: `UNIQUE KEY uk_customers_phone (phone)`.

### `categories`

| Coluna     | Tipo         | Constraints | Notas                                       |
|------------|--------------|-------------|---------------------------------------------|
| id         | BIGINT UNSIGNED | PK       |                                             |
| slug       | VARCHAR(40)  | UNIQUE      | `esfihas`, `pizzas`, `combos`, `bebidas`    |
| label      | VARCHAR(60)  | NOT NULL    | `Esfihas`, `Pizzas`...                      |
| icon       | VARCHAR(8)   | NOT NULL    | Emoji (🫓, 🍕, 🎁, 🥤)                        |
| sort_order | INT          | NOT NULL DEFAULT 0 |                                      |
| active     | TINYINT(1)   | NOT NULL DEFAULT 1 |                                      |

### `products`

| Coluna       | Tipo            | Constraints                  | Notas                                       |
|--------------|-----------------|------------------------------|---------------------------------------------|
| id           | BIGINT UNSIGNED | PK                           |                                             |
| category_id  | BIGINT UNSIGNED | NOT NULL, FK → categories.id |                                             |
| name         | VARCHAR(120)    | NOT NULL                     | "Esfiha de Carne"                           |
| description  | VARCHAR(255)    | NULL                         |                                             |
| image_key    | VARCHAR(60)     | NULL                         | Chave em `IMAGE_PALETTES` (ex. `esfiha-carne`). Usado p/ palette + emoji client-side. |
| image_url    | VARCHAR(255)    | NULL                         | Quando upload real estiver implementado     |
| unit_price   | DECIMAL(8,2)    | NULL                         | Preço fixo (esfihas, bebidas, combos)       |
| base_price   | DECIMAL(8,2)    | NULL                         | Preço base de pizzas (multiplicado pelo size) |
| popular      | TINYINT(1)      | NOT NULL DEFAULT 0           | Exibe badge "Popular"                       |
| active       | TINYINT(1)      | NOT NULL DEFAULT 1           |                                             |
| created_at   | DATETIME        | NOT NULL DEFAULT CURRENT_TIMESTAMP | |
| updated_at   | DATETIME        | NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP | |

Constraint de domínio: `(unit_price IS NOT NULL) XOR (base_price IS NOT NULL)`.
Index: `KEY idx_products_category_active (category_id, active)`.

### `pizza_sizes`

| Coluna     | Tipo            | Constraints | Notas                            |
|------------|-----------------|-------------|----------------------------------|
| id         | BIGINT UNSIGNED | PK          |                                  |
| size_key   | VARCHAR(4)      | UNIQUE      | `p`, `m`, `g`, `gg`              |
| label      | VARCHAR(20)     | NOT NULL    | `Pequena`, `Média`, `Grande`, `Gigante` |
| multiplier | DECIMAL(4,2)    | NOT NULL    | Ex. 0.80, 1.00, 1.30, 1.60       |
| sort_order | INT             | NOT NULL DEFAULT 0 |                            |

### `orders`

| Coluna             | Tipo              | Constraints                         | Notas                                  |
|--------------------|-------------------|-------------------------------------|----------------------------------------|
| id                 | BIGINT UNSIGNED   | PK                                  | Exibido como `#1042`                   |
| customer_id        | BIGINT UNSIGNED   | NOT NULL, FK → customers.id         |                                        |
| status             | ENUM              | NOT NULL DEFAULT 'aguardando'       | Valores: `aguardando`, `pago`, `preparo`, `entrega`, `entregue`, `cancelado` |
| subtotal           | DECIMAL(10,2)     | NOT NULL                            | Soma dos itens                         |
| delivery_fee       | DECIMAL(8,2)      | NOT NULL DEFAULT 0                  |                                        |
| total              | DECIMAL(10,2)     | NOT NULL                            | subtotal + delivery_fee                |
| mp_preference_id   | VARCHAR(80)       | NULL                                | ID retornado pelo MP                   |
| mp_init_point      | VARCHAR(500)      | NULL                                | URL de redirect do MP                  |
| notes              | TEXT              | NULL                                | Observações livres                     |
| created_at         | DATETIME          | NOT NULL DEFAULT CURRENT_TIMESTAMP  |                                        |
| updated_at         | DATETIME          | NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP | |

Index: `KEY idx_orders_status_created (status, created_at)`, `KEY idx_orders_customer (customer_id)`.

### `order_items`

| Coluna             | Tipo              | Constraints                              | Notas                                     |
|--------------------|-------------------|------------------------------------------|-------------------------------------------|
| id                 | BIGINT UNSIGNED   | PK                                       |                                           |
| order_id           | BIGINT UNSIGNED   | NOT NULL, FK → orders.id ON DELETE CASCADE |                                         |
| product_id         | BIGINT UNSIGNED   | NULL, FK → products.id ON DELETE SET NULL | Mantém histórico se produto for excluído |
| product_name       | VARCHAR(120)      | NOT NULL                                 | Snapshot                                  |
| product_image_key  | VARCHAR(60)       | NULL                                     | Snapshot                                  |
| size_key           | VARCHAR(4)        | NULL                                     | Quando aplicável (pizzas)                 |
| size_label         | VARCHAR(20)       | NULL                                     | Snapshot                                  |
| half_product_id    | BIGINT UNSIGNED   | NULL, FK → products.id ON DELETE SET NULL | Pizza meio-a-meio (segundo sabor)        |
| half_product_name  | VARCHAR(120)      | NULL                                     | Snapshot                                  |
| unit_price         | DECIMAL(8,2)      | NOT NULL                                 | Preço unitário no momento da compra       |
| qty                | INT UNSIGNED      | NOT NULL                                 |                                           |
| subtotal           | DECIMAL(10,2)     | NOT NULL                                 | unit_price * qty                          |

Index: `KEY idx_order_items_order (order_id)`.

### `payments`

| Coluna        | Tipo              | Constraints                            | Notas                                |
|---------------|-------------------|----------------------------------------|--------------------------------------|
| id            | BIGINT UNSIGNED   | PK                                     |                                      |
| order_id      | BIGINT UNSIGNED   | NOT NULL, FK → orders.id               |                                      |
| provider      | VARCHAR(20)       | NOT NULL DEFAULT 'mercadopago'         |                                      |
| external_id   | VARCHAR(80)       | NULL                                   | `payment_id` MP                      |
| status        | ENUM              | NOT NULL                               | `pending`, `approved`, `rejected`, `refunded`, `cancelled` |
| amount        | DECIMAL(10,2)     | NOT NULL                               |                                      |
| paid_at       | DATETIME          | NULL                                   |                                      |
| raw_payload   | JSON              | NULL                                   | Cópia do webhook para auditoria      |
| created_at    | DATETIME          | NOT NULL DEFAULT CURRENT_TIMESTAMP     |                                      |

Index: `KEY idx_payments_order (order_id)`, `UNIQUE KEY uk_payments_external (provider, external_id)`.

### `business_hours`

| Coluna     | Tipo         | Constraints  | Notas                       |
|------------|--------------|--------------|-----------------------------|
| id         | BIGINT UNSIGNED | PK        |                             |
| weekday    | TINYINT      | UNIQUE       | 0=Segunda, 1=Terça ... 6=Domingo |
| open       | TINYINT(1)   | NOT NULL DEFAULT 1 |                       |
| opens_at   | TIME         | NULL         |                             |
| closes_at  | TIME         | NULL         |                             |

### `settings`

Modelo *key-value* (mais simples para evolução):

| Coluna     | Tipo         | Constraints           | Notas                           |
|------------|--------------|-----------------------|---------------------------------|
| key_name   | VARCHAR(60)  | PK                    |                                 |
| value      | TEXT         | NULL                  | String simples ou JSON          |
| updated_at | DATETIME     | NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP | |

Chaves esperadas:

- `mp_access_token` — token Mercado Pago (server-side)
- `mp_public_key`
- `banner` — texto do banner do cardápio
- `free_delivery_min` — número
- `delivery_fee_default` — número
- `delivery_time_estimate` — string ("40-60")
- `support_whatsapp` — `5511999999999`
- `instagram_handle` — `@lellos.pizzaria`

---

## Notas de implementação

- Snapshots em `order_items` (nome, preço, imagem) são intencionais — pedidos antigos não devem mudar se um produto for editado.
- `mp_preference_id` deve ser único por pedido. Reutilizar gera divergência de valor no Mercado Pago.
- Webhook deve ser idempotente: usar `UNIQUE (provider, external_id)` em `payments` e fazer `INSERT ... ON DUPLICATE KEY UPDATE`.
- Trigger ou aplicação deve garantir `orders.total = orders.subtotal + orders.delivery_fee`.
- Considerar `soft delete` em `products` via `active=0` ao invés de `DELETE` — preserva FKs em `order_items`.
