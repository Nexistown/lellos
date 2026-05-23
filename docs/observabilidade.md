# Observabilidade

## Stack

| Ferramenta | Função | Custo |
|---|---|---|
| Betterstack Logtail | Logs estruturados em tempo real | Free |
| Betterstack Uptime | Monitoramento externo + alerta de queda | Free |
| Betterstack Alerts | Alerta em erros de aplicação | Free (email) |
| Fly.io healthcheck | Reinicia container se `/healthz` falhar | Incluso |
| Cloudflare | CDN + DDoS + DNS | Free |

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
4. Notificação: email (free)
5. Salvar

---

## Betterstack Uptime — monitoramento externo

Monitora `GET /healthz` a cada 3 min e alerta se retornar != 200.

### Setup (uma vez)

1. Betterstack → **Uptime** → **New monitor**
2. URL: `https://lellosesfiharia.com.br/healthz`
3. Name: `Lello's`
4. Check frequency: `3 minutes`
5. **Notifications** → adicionar email
6. Salvar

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
| App crashou / não responde | Betterstack Uptime + Fly healthcheck |
| Banco fora do ar | `/healthz` retorna 503 → Betterstack Uptime alerta |
| Erro de aplicação (exception) | Betterstack Alerts `level=ERROR` |
| Deploy quebrado | Fly healthcheck bloqueia (não sobe máquina com check falhando) |
| Lentidão / timeout | Betterstack Uptime (timeout configurável) |
