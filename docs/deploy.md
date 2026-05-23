# Deploy — Oracle Cloud Always Free (AMD Micro)

> ⚠️ **Deploy ativo migrado para Fly.io** (maio/2026). Este documento é referência histórica do fluxo anterior em VPS Oracle.
> Para o fluxo atual, consulte [`docs/fly-setup.md`](./fly-setup.md).

Guia passo a passo para subir o app (FastAPI + MariaDB) em uma VM **VM.Standard.E2.1.Micro** (1 GB RAM / 1/8 OCPU, x86-64) do plano Always Free da Oracle Cloud, com Cloudflare na frente.

> Stack mínima: `docker compose` + Caddy + GitHub Container Registry. Sem painel (Coolify não cabe em 1 GB).

---

## Visão geral

```
[ Usuário ] ─► [ Cloudflare CDN ] ─HTTPS─► [ Caddy :443 ] ─► [ FastAPI app:8000 ] ─► [ MariaDB :3306 ]
                      │                          │
                      └─ cache + DDoS            └─ TLS automático (Let's Encrypt)
```

Containers na VM:

- **db**: MariaDB 11 com tuning para baixo consumo de RAM
- **app**: imagem da aplicação publicada em `ghcr.io/nexistown/lellos`
- **caddy**: reverse proxy + TLS automático

Memória estimada (com swap de 2 GB):

| Componente | RAM |
|---|---|
| Sistema Ubuntu | ~250 MB |
| MariaDB (limit 280 MB) | ~250 MB |
| FastAPI app (limit 256 MB) | ~180 MB |
| Caddy (limit 64 MB) | ~30 MB |
| **Total** | ~710 MB |
| **Sobra para picos** | ~290 MB + swap |

---

## Pré-requisitos

- Conta Oracle Cloud Always Free com VM `VM.Standard.E2.1.Micro` rodando, com IP público.
- Domínio `lellosesfiharia.com.br` apontando para o IP da VM (DNS gerenciado pela Cloudflare).
- Conta GitHub com acesso ao repositório.
- Acesso SSH funcional à VM (`ssh lellos` configurado em `~/.ssh/config`).

---

## 1. DNS na Cloudflare

Painel Cloudflare → seu site → **DNS → Records → Add record**:

| Type | Name | Content        | Proxy status                     |
|------|------|----------------|----------------------------------|
| A    | `@`  | `IP_DA_VM`     | **DNS only** (cinza) inicialmente |
| A    | `www`| `IP_DA_VM`     | **DNS only** (cinza) inicialmente |

> ⚠️ Manter **DNS only** (cinza) até o Caddy emitir o certificado Let's Encrypt. Depois disso, ligar **Proxied** (laranja) para ganhar cache + DDoS protection.

Validar do laptop:

```bash
dig +short lellosesfiharia.com.br
dig +short www.lellosesfiharia.com.br
```

Ambos devem retornar o IP da VM antes de seguir.

---

## 2. Liberar portas no Oracle (Security List)

Console Oracle → **Networking → Virtual Cloud Networks** → VCN da instância → subnet pública → **Security Lists → Default Security List → Add Ingress Rules**:

| Source CIDR | Protocol | Destination Port | Notas |
|-------------|----------|------------------|-------|
| 0.0.0.0/0   | TCP      | 80               | Caddy (HTTP / Let's Encrypt) |
| 0.0.0.0/0   | TCP      | 443              | Caddy (HTTPS) |

Porta 22 já vem aberta por padrão.

---

## 3. iptables na VM

Conectar:

```bash
ssh lellos
```

Liberar portas e persistir:

```bash
sudo iptables -I INPUT 6 -p tcp --dport 80 -j ACCEPT
sudo iptables -I INPUT 6 -p tcp --dport 443 -j ACCEPT
sudo apt update
sudo apt install -y netfilter-persistent iptables-persistent
sudo netfilter-persistent save
```

Validar:

```bash
sudo iptables -L INPUT -n --line-numbers | head -15
```

---

## 4. Adicionar swap de 2 GB

Sem swap, em pico a VM trava. Cria swapfile e habilita persistente:

```bash
sudo fallocate -l 2G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
sudo sysctl vm.swappiness=10
echo 'vm.swappiness=10' | sudo tee -a /etc/sysctl.d/99-swappiness.conf
free -h
```

Esperado: linha `Swap` mostrando `2.0Gi`.

---

## 5. Instalar Docker + Compose

```bash
sudo apt update
sudo apt install -y ca-certificates curl gnupg

sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | \
  sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
sudo chmod a+r /etc/apt/keyrings/docker.gpg

echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] \
  https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" \
  | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

sudo usermod -aG docker $USER
```

Sair do SSH (`exit`) e reconectar para o grupo `docker` valer.

Validar:

```bash
docker --version
docker compose version
```

---

## 6. Subir arquivos para a VM

Do **laptop** (na raiz do repo):

```bash
ssh lellos 'mkdir -p ~/lellos'
scp compose.prod.yml Caddyfile lellos:~/lellos/
```

---

## 7. Criar `.env` na VM

Na VM:

```bash
cd ~/lellos
nano .env
```

Conteúdo (substituir os valores marcados):

```env
DATA_LAYER_DATABASE=lellos
DATA_LAYER_USER=lellos
DATA_LAYER_PASSWORD=SENHA_FORTE_AQUI
MARIADB_ROOT_PASSWORD=SENHA_ROOT_FORTE_AQUI
SESSION_SECRET_KEY=GERAR_COM_OPENSSL
APP_IMAGE=ghcr.io/nexistown/lellos:latest
```

Gerar `SESSION_SECRET_KEY`:

```bash
openssl rand -hex 32
```

Proteger o arquivo:

```bash
chmod 600 .env
```

---

## 8. Login no GHCR (Container Registry do GitHub)

A imagem do app é privada por padrão. Pra puxar na VM precisa autenticar com um Personal Access Token.

### 8.1 Criar PAT

1. GitHub → ícone do usuário → **Settings → Developer settings → Personal access tokens → Tokens (classic) → Generate new token (classic)**.
2. Escopos: marcar `read:packages`.
3. Validade: 90 dias (ou conforme política).
4. Copiar o token (aparece uma vez).

### 8.2 Login na VM

```bash
echo "SEU_PAT_AQUI" | docker login ghcr.io -u nexistown --password-stdin
```

> Alternativa: depois do primeiro deploy, tornar o pacote **público** em `github.com/nexistown?tab=packages` → `lellos` → **Package settings → Change visibility → Public**. Aí dispensa login na VM.

---

## 9. Configurar secrets no GitHub Actions

Repo → **Settings → Secrets and variables → Actions → New repository secret**:

| Nome       | Valor                                                |
|------------|------------------------------------------------------|
| `SSH_HOST` | `163.176.252.242` (IP público da VM)                 |
| `SSH_USER` | `ubuntu`                                             |
| `SSH_KEY`  | Conteúdo de `~/.ssh/lellos_oracle` (chave privada)   |
| `SSH_PORT` | (opcional, default `22`)                             |

> Ideal: gerar chave SSH dedicada de deploy (sem passphrase) e adicionar a pública em `~/.ssh/authorized_keys` na VM. Não reutilizar a chave pessoal.

---

## 10. Primeiro deploy (manual, na VM)

Antes do workflow, garantir que tudo sobe localmente:

```bash
cd ~/lellos
docker compose -f compose.prod.yml pull
docker compose -f compose.prod.yml up -d
docker compose -f compose.prod.yml logs -f
```

O Caddy vai pedir certificado Let's Encrypt para `lellosesfiharia.com.br` e `www.lellosesfiharia.com.br`. Procurar nos logs:

```
certificate obtained successfully
```

Se aparecer erro `no challenge could be validated`:

- DNS ainda não propagou. Validar com `dig`.
- Cloudflare está em **Proxied** (laranja). Voltar pra **DNS only** (cinza).
- Porta 80 não liberada. Revisar passos 2 e 3.

Acessar `https://lellosesfiharia.com.br` no navegador. Cadeado verde = sucesso.

### Criar usuário admin (uma vez)

```bash
docker compose -f compose.prod.yml exec app python -m scripts.create_admin
```

---

## 11. Ligar proxy da Cloudflare

Cert emitido com sucesso? Volta no painel Cloudflare:

- **DNS → Records** → editar `@` e `www` → **Proxy status: Proxied** (laranja).
- **SSL/TLS → Overview → SSL/TLS encryption mode → Full (strict)**.

Agora Cloudflare cacheia HTML/assets e absorve picos. Cert da origem (Caddy) continua válido pelo HTTP-01 anterior, e renova porque o Caddy escuta em 80 internamente.

> Se renovação falhar no futuro, basta voltar pra **DNS only** por alguns minutos durante a janela de renovação. Caddy renova automaticamente 30 dias antes da expiração.

---

## 12. Disparar deploys via GitHub Actions

A partir daqui, deploy é 1 clique.

GitHub → repositório → **Actions → Deploy → Run workflow → main → Run workflow**.

Fluxo:

1. Build da imagem `linux/amd64` com cache do GHA.
2. Push para `ghcr.io/nexistown/lellos:latest` e `:<sha-curto>`.
3. SSH na VM → `docker compose pull app` → `up -d` → `image prune`.

Tempo: ~5 min na primeira vez, ~2 min nas seguintes (cache).

---

## Comandos úteis (na VM)

```bash
# Status
docker compose -f compose.prod.yml ps

# Logs
docker compose -f compose.prod.yml logs -f app
docker compose -f compose.prod.yml logs -f caddy

# Uso de RAM em tempo real
docker stats --no-stream

# Restart só do app
docker compose -f compose.prod.yml restart app

# Shell no app
docker compose -f compose.prod.yml exec app bash

# Migration manual
docker compose -f compose.prod.yml exec app alembic upgrade head

# MariaDB CLI
docker compose -f compose.prod.yml exec db mariadb -ulellos -p lellos

# Parar tudo
docker compose -f compose.prod.yml down

# Parar e apagar volumes (CUIDADO: apaga banco)
docker compose -f compose.prod.yml down -v
```

---

## Monitorar carga

Sempre que abrir SSH, vale rodar:

```bash
free -h               # RAM e swap
docker stats --no-stream
htop                  # apt install -y htop, se preferir
```

Sinais de saturação:

- Swap usado > 1 GB constante → considerar migrar pra VM maior
- CPU steady > 80% no horário de pico → idem
- App com OOMKilled em `docker ps -a` → aumentar limit ou reduzir workers

---

## Troubleshooting

### Site não carrega (timeout)
- Cloudflare em **Proxied** mas Caddy ainda não emitiu cert. Volta pra **DNS only**.
- Security List Oracle sem 80/443.
- iptables não persistiu: `sudo iptables -L INPUT -n`.

### Cert Let's Encrypt não emite
- DNS ainda não propagou (`dig`).
- Cloudflare em proxied (precisa estar cinza no primeiro deploy).
- Porta 80 fechada nas duas camadas.

### App entra em loop de restart
- Migrations falhando. Logs: `docker compose -f compose.prod.yml logs app`.
- `.env` com credenciais que não batem com o que `db` espera.

### Container `db` morre com OOM
- Reduzir `--innodb-buffer-pool-size` no `compose.prod.yml` para `64M`.
- Confirmar swap ativo: `free -h`.

### Workflow falha no push GHCR
- `permissions: packages: write` já configurado. Verificar se conta GitHub tem o repo correto.

### `docker compose pull` falha com `denied`
- Pacote GHCR ainda privado e VM sem login. Refazer passo 8.2 ou tornar público.

---

## Próximos passos (depois do MVP)

- **Backup MariaDB**: cron + Oracle Object Storage (20 GB free).
- **Auto-retry ARM**: rodar `oci-arm-host-capacity` no laptop. Quando capacidade liberar, migrar pra `VM.Standard.A1.Flex` (4 OCPU / 24 GB) com sobra absurda de recurso.
- **Rate limit** no Caddy ou middleware FastAPI para `/admin/login` (proteger bcrypt).
- **Cache em memória** dos endpoints `/api/menu` e `/api/products` (60s TTL).
- **Notificações** de deploy/erro pra Discord ou e-mail.
