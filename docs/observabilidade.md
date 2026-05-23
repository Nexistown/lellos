# Observabilidade

## Stack atual

| Ferramenta | Função | Custo |
|---|---|---|
| Betterstack Logtail | Logs estruturados em tempo real | Free |
| UptimeRobot | Monitoramento externo + alerta de queda | Free |
| Betterstack Alerts | Alerta em erros de aplicação | Free (email) |
| Fly.io healthcheck | Reinicia container se `/healthz` falhar | Incluso |

---

## Betterstack Logtail — logs

Já configurado. Logs fluem via `LOGTAIL_TOKEN` (secret no Fly.io).

**Acessar:** https://logs.betterstack.com

**Queries úteis:**
```
level: ERROR                     # erros de aplicação
message: "checkout"              # fluxo de pedidos
message: "webhook"               # pagamentos MP
message: "login"                 # tentativas de acesso admin
```

### Configurar alerta de ERROR

1. Betterstack → **Alerts** → **New alert**
2. Condição: `level = error`
3. Threshold: 1 ocorrência em 5 min
4. Notificação: email (free) ou Telegram (pago)
5. Salvar

---

## UptimeRobot — monitoramento externo

Monitora `GET /healthz` a cada 5 min e alerta se retornar != 200.

### Setup (uma vez)

1. Criar conta em https://uptimerobot.com (free)
2. **Add New Monitor**
   - Type: `HTTP(s)`
   - Friendly name: `Lello's`
   - URL: `https://lellosesfiharia.com.br/healthz`
   - Monitoring interval: `5 minutes`
3. **Alert Contacts** → adicionar email ou Telegram

### Integração com Telegram (recomendado)

1. UptimeRobot → **My Settings** → **Alert Contacts** → **Add Alert Contact**
2. Type: `Telegram`
3. Bot Token: mesmo token do bot de pedidos **ou** criar bot separado via @BotFather
4. Chat ID: ID do chat do admin
5. Salvar e usar este contato no monitor

> Usar bot separado evita misturar alertas de infra com notificações de pedidos.

---

## Fly.io healthcheck (automático)

Configurado em `fly.toml` — sem setup adicional:

```toml
[[http_service.checks]]
interval = "30s"
timeout = "5s"
grace_period = "15s"
method = "GET"
path = "/healthz"
```

Se o check falhar 3x consecutivas, Fly reinicia o container automaticamente.

---

## O que cada camada cobre

| Cenário | Detectado por |
|---|---|
| App crashou / não responde | UptimeRobot + Fly healthcheck |
| Banco fora do ar | `/healthz` retorna 503 → UptimeRobot alerta |
| Erro de aplicação (exception) | Betterstack alert `level=ERROR` |
| Deploy quebrado | Fly healthcheck bloqueia (não sobe máquina com check falhando) |
| Lentidão / timeout | UptimeRobot (timeout configurável) |
