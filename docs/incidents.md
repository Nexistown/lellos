# Runbook de incidentes

Procedimentos rápidos para problemas comuns em produção. Sempre olhar logs primeiro:

```bash
docker compose -f compose.prod.yml logs --tail=200 app
docker compose -f compose.prod.yml logs --tail=200 db
docker compose -f compose.prod.yml logs --tail=200 caddy
```

---

## App em loop de restart (`Restarting (X)`)

Sintoma: `docker compose ps` mostra `lellos-app` em `Restarting (<exit_code>)`. Site retorna **502 Bad Gateway**.

### Diagnóstico
```bash
docker compose -f compose.prod.yml logs --tail=100 app
```

### Causas comuns
- **Exit 127** → comando do `entrypoint` ou `CMD` não existe no PATH (ex: dependência removida das deps).
- **Exit 1 + traceback de migration** → migration falhou (DDL incompatível, conexão recusada).
- **`OperationalError`** → DB não está saudável ou credenciais erradas.

### Correção
1. Identifica linha de erro nos logs.
2. Se for migration quebrada: investigar SQL, corrigir migration, novo commit, novo deploy.
3. Se for dependência: ajustar `Dockerfile`/`pyproject.toml`, push, aguardar CI rebuildar imagem.
4. Após corrigir e rebuildar:
   ```bash
   docker compose -f compose.prod.yml pull app
   docker compose -f compose.prod.yml up -d app
   ```

---

## Rollback de release

Quando uma imagem nova (`:latest`) introduz regressão e precisa voltar.

### Opção 1 — voltar para commit anterior

```bash
# na VPS
docker pull ghcr.io/nexistown/lellos:<sha-anterior>
docker tag ghcr.io/nexistown/lellos:<sha-anterior> ghcr.io/nexistown/lellos:latest
docker compose -f compose.prod.yml up -d app
```

Listar tags disponíveis:
```bash
docker images ghcr.io/nexistown/lellos
```

### Opção 2 — revert no git e redeploy

```bash
# local
git revert <sha-bug>
git push origin main
```

CI rebuilda + redeploy automático.

### Migration regressiva

Se a release introduziu migration que precisa ser revertida:

```bash
docker compose -f compose.prod.yml exec app yoyo rollback --database "mysql://$USER:$PASS@db:3306/$DB" /app/migrations
```

Cada migration tem `<nome>.rollback.sql` correspondente.

---

## Restore de backup do banco

### Backup periódico (manual)

```bash
docker exec lellos-db mariadb-dump -u root -p"$MARIADB_ROOT_PASSWORD" --all-databases \
  > ~/backups/lellos-$(date +%F-%H%M).sql
```

### Restore

```bash
# para a app pra evitar writes concorrentes
docker compose -f compose.prod.yml stop app

# restaura
docker exec -i lellos-db mariadb -u root -p"$MARIADB_ROOT_PASSWORD" < ~/backups/lellos-2026-05-03-1200.sql

# sobe app
docker compose -f compose.prod.yml start app
```

---

## Mercado Pago fora / pagamentos não chegam

### Sintomas
- Cliente paga, mas pedido continua `aguardando`.
- Webhook não dispara notificação Telegram.
- Admin recebe alerta de pagamento pendente que não muda.

### Checklist
1. **Webhook URL pública alcançável** — testa:
   ```bash
   curl -i https://lellosesfiharia.com.br/webhook/mercadopago
   ```
   Esperado: `405 Method Not Allowed` (rota só aceita POST). Se der 502/404, problema na app/Caddy.
2. **Status MP** — checar [status.mercadopago.com](https://status.mercadopago.com) para incidentes.
3. **Logs do webhook** na VPS:
   ```bash
   docker compose -f compose.prod.yml logs app | grep mercadopago
   ```
4. **Assinatura inválida (401)** — `mp_webhook_secret` no settings está divergente do painel MP. Regenerar e atualizar settings.
5. **Token inválido (401 em `get_payment`)** — `mp_access_token` revogado/expirado. Pegar novo no painel MP.
6. **MP simulator** — painel MP → Webhooks → "Simular notificação". Útil para testar pipeline sem fazer pagamento.

### Mitigação imediata
- Pedido continua registrado com `status='aguardando'` (não há perda).
- Admin pode atualizar status manualmente via `/admin` → Pedidos → editar.

---

## Banco fora de ar / conexão recusada

### Sintomas
- App em loop de restart com `OperationalError`.
- Logs do db: `out of memory`, `crashed and last automatic repair failed`.

### Diagnóstico
```bash
docker compose -f compose.prod.yml ps
docker compose -f compose.prod.yml logs --tail=100 db
free -h     # checa RAM/swap da VM
```

### Mitigação
1. **Reiniciar db**:
   ```bash
   docker compose -f compose.prod.yml restart db
   ```
2. **VM sem swap** (Oracle E2.1.Micro tem 1GB RAM): garantir que swap de 2GB existe — `swapon --show`. Se vazio, criar:
   ```bash
   sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile
   sudo mkswap /swapfile && sudo swapon /swapfile
   echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
   ```
3. **Disco cheio**:
   ```bash
   df -h
   docker system prune -af --volumes  # remove imagens/containers/volumes não usados
   ```

---

## Caddy 502 mesmo com app saudável

Geralmente Caddy iniciou antes do app ficar pronto.

```bash
docker compose -f compose.prod.yml restart caddy
```

Se persistir, checar `Caddyfile` (host correto, upstream `app:8000`) e `docker compose -f compose.prod.yml logs caddy`.

---

## Acesso remoto ao banco (debug)

DB exposto apenas em `127.0.0.1:3306` na VPS (compose.prod.yml). Procedimento completo (SSH tunnel, GUI clients, backup via tunnel, troubleshooting) em [`db-access.md`](db-access.md).

Quick reference:
```bash
ssh -L 3307:127.0.0.1:3306 ubuntu@<ip-vps>
mariadb -h 127.0.0.1 -P 3307 -u $USER -p $DB
```

---

## Logs de tentativas de login

`Auth.login` registra sucesso/falha:
```bash
docker compose -f compose.prod.yml logs app | grep "login"
```

Padrão:
- Sucesso: `login ok user_id=<id> email=<email> ip=<ip>`
- Falha: `login failed email=<email> role=admin ip=<ip>`

Picos de falhas no mesmo IP/email = tentativa de brute. Considerar bloqueio no Cloudflare WAF.

---

## Contatos / próximos passos

- Painel MP: <https://www.mercadopago.com.br/developers/panel>
- Cloudflare: <https://dash.cloudflare.com>
- Oracle Cloud: <https://cloud.oracle.com>
- GitHub Actions (CI/CD): <https://github.com/nexistown/lellos/actions>
