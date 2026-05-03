# Notificações Telegram para Admin

Plano para alertar o administrador sobre pedidos e status de pagamento via bot do Telegram.

## Objetivo

- Avisar admin quando um novo pedido é criado, deixando explícito se o pagamento foi efetuado ou não.
- Eliminar necessidade de cron/polling para detectar pedidos sem pagamento (já que sempre haverá uma notificação inicial).

## Decisões

- Sem cron / sem job agendado.
- Pedido continua sendo criado com status `aguardando` independentemente do resultado do Mercado Pago.
- Falha no envio do Telegram **não pode** quebrar checkout nem webhook — wrap em `try/except` + log.

## Componentes

### 1. `source/support/telegram.py`

Classe `Telegram` no mesmo padrão fluente de `MercadoPago`:

- `Telegram.create()` (classmethod async): carrega `telegram_bot_token` e `telegram_chat_id` da tabela `settings`. Lança `TelegramError` se não configurados.
- `send_message(text: str)` (async): POST em `https://api.telegram.org/bot<token>/sendMessage` com `chat_id` + `text` (parse_mode HTML/Markdown).
- Reusar `httpx.AsyncClient` (já é dependência via MP).
- Sem dependências externas novas.

### 2. Trigger no checkout — `source/app/web.py`

Logo após `Checkout(payload).process()`, dispara notificação **sempre** (antes do try/except do MP), com texto explícito de pagamento pendente:

```
🆕 Novo pedido #<id>
Cliente: <nome> — <telefone>
Itens:
  - <produto> x<qty> — R$ <subtotal>
  ...
Subtotal: R$ <subtotal>
Taxa entrega: R$ <fee>
Total: R$ <total>

⚠️ Pagamento pendente — aguardando confirmação Mercado Pago
```

### 3. Trigger no webhook — `source/app/webhook.py`

Após `_upsert_payment` + atualização de status do pedido, dispara conforme `local_payment_status`:

- `approved`:
  ```
  ✅ Pagamento confirmado — Pedido #<id>
  Valor: R$ <amount>
  ```

- `rejected` / `cancelled` / `refunded`:
  ```
  ❌ Pagamento <status> — Pedido #<id>
  Valor: R$ <amount>
  ```

- `pending`: não notifica (status default, sem mudança útil).

## Pontos de atenção

- Bot precisa ter sido iniciado com o admin (`/start`) antes do `chat_id` funcionar.
- Mensagens longas: limite Telegram é 4096 chars. Pedidos com muitos itens devem ser truncados ou resumidos.
- Idempotência do webhook: se o webhook for reprocessado, evitar reenvio duplicado da notificação. Solução simples: só notificar quando `local_order_status` mudar de fato (já temos o check `if local_order_status and order.status != local_order_status` — mover notificação pra dentro desse bloco).
- Logs: registrar tentativa de envio + resultado para auditoria.
