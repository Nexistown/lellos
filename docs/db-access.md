# Acesso remoto ao banco de produção

O MariaDB de produção fica isolado dentro da rede Docker da VPS. A porta `3306` é publicada **apenas em `127.0.0.1`** (loopback da VPS — `compose.prod.yml`), nunca acessível pela internet.

Para conectar do seu computador, abre-se um **túnel** que encaminha uma porta local até o loopback da VPS. Dois caminhos:

- **A. SSH direto** — exige porta `22` da VPS aberta no firewall/NSG Oracle e chave SSH.
- **B. Cloudflare Tunnel (Zero Trust)** — esconde SSH atrás do Cloudflare, sem expor `22` na internet. Requer cloudflared rodando na VPS e cliente local autenticado.

Ambos terminam no mesmo túnel TCP local até o loopback da VPS.

```
[ Cliente local 127.0.0.1:3307 ] ──SSH/CF─► [ VPS 127.0.0.1:3306 ] ──Docker─► [ container db ]
```

---

## 1. Pré-requisitos

- Acesso SSH funcional à VPS (`ssh ubuntu@<ip>` funciona).
- Credenciais do banco: usuário aplicação (`DATA_LAYER_USER` / `DATA_LAYER_PASSWORD`) ou root (`MARIADB_ROOT_PASSWORD`) — todos no `.env` da VPS.
- Cliente local: `mariadb` CLI, [DBeaver](https://dbeaver.io/), [TablePlus](https://tableplus.com/) ou similar.

---

## 2. Túnel SSH ad-hoc

Em um terminal local, abre o tunnel:

```bash
ssh -L 3307:127.0.0.1:3306 ubuntu@<ip-vps>
```

- `-L 3307:127.0.0.1:3306` → encaminha tua porta `3307` local para `localhost:3306` da VPS.
- A porta local pode ser qualquer valor livre (`3307`, `13306`, etc.) — `3306` local geralmente colide com MariaDB instalado.
- Mantém o terminal aberto enquanto durar a conexão.

Em outro terminal local, conecta:

```bash
mariadb -h 127.0.0.1 -P 3307 -u <DATA_LAYER_USER> -p <DATA_LAYER_DATABASE>
```

A senha solicitada é a `DATA_LAYER_PASSWORD` da VPS.

---

## 3. Setup permanente em `~/.ssh/config`

Para não digitar o `-L` toda vez:

```ssh-config
Host lellos-db
  HostName <ip-vps>
  User ubuntu
  IdentityFile ~/.ssh/id_lellos
  LocalForward 3307 127.0.0.1:3306
  ServerAliveInterval 30
  ServerAliveCountMax 3
```

Depois basta:

```bash
ssh lellos-db
```

`ServerAliveInterval`/`ServerAliveCountMax` evitam que conexões ociosas sejam derrubadas.

---

## 3.b Acesso via Cloudflare Tunnel (Zero Trust) — opcional

Caminho mais seguro: SSH **não** fica exposto na internet, todo tráfego passa pelo Cloudflare. Bom para fechar a porta `22` no NSG Oracle.

### Pré-requisitos

- Domínio gerenciado pela Cloudflare (já é o caso: `lellosesfiharia.com.br`).
- `cloudflared` instalado na VPS (já existe se você usou o tunnel HTTP).
- Acesso ao **Cloudflare Zero Trust Dashboard** (free plan suporta até 50 usuários).
- `cloudflared` instalado também no cliente local (`brew install cloudflared`).

### Passo a passo na VPS Oracle

#### 1. Login no Cloudflare (uma vez por máquina)

```bash
cloudflared tunnel login
```
Abre URL no browser — autoriza acesso ao zone `lellosesfiharia.com.br`. Gera `~/.cloudflared/cert.pem`.

#### 2. Cria tunnel dedicado para SSH

```bash
cloudflared tunnel create lellos-prod-ssh
```
Saída mostra **UUID** + caminho do JSON de credenciais. Anota.

#### 3. Roteia subdomínio

```bash
cloudflared tunnel route dns lellos-prod-ssh ssh.lellosesfiharia.com.br
```
Cria CNAME automático no DNS Cloudflare.

#### 4. Cria config (substitua `<UUID>`)

```bash
cat > ~/.cloudflared/config-prod-ssh.yml <<'EOF'
tunnel: lellos-prod-ssh
credentials-file: /home/ubuntu/.cloudflared/<UUID>.json

ingress:
  - hostname: ssh.lellosesfiharia.com.br
    service: ssh://localhost:22
  - service: http_status:404
EOF
```

#### 5. Instala como serviço systemd

```bash
sudo cloudflared service install --config /home/ubuntu/.cloudflared/config-prod-ssh.yml
sudo systemctl enable --now cloudflared
sudo systemctl status cloudflared
```

> ⚠️ Se já existia outro tunnel rodando como serviço, `service install` sobrescreve. Para múltiplos tunnels na mesma VPS, use unidades systemd separadas (`/etc/systemd/system/cloudflared-<nome>.service`).

#### 6. Sobre Network Security Group Oracle

- **Saída** TCP/UDP `443` já liberada por default — cloudflared só faz outbound. **Nada precisa abrir** para o tunnel funcionar.
- **Entrada** `22` pode ser fechada **depois** de validar o tunnel: Oracle Cloud Console → Networking → VCN → Security Lists → remove regra `0.0.0.0/0 :22`.
- Em emergência, Oracle oferece **Console Connection** (acesso serial via console web) como rota de recuperação.

### Passo a passo no Cloudflare Zero Trust Dashboard

Cloudflare Dashboard → **Zero Trust → Access → Applications → Add an application → Self-hosted**:

| Campo | Valor |
|---|---|
| Application name | `lellos-prod-ssh` |
| Application domain | `ssh.lellosesfiharia.com.br` |
| Application type | `SSH` (opcional — habilita terminal no browser) |
| Session duration | `24h` |
| Identity providers | One-Time PIN (e-mail) ou Google/GitHub |

Em **Policies → Add a policy**:

| Campo | Valor |
|---|---|
| Policy name | `admin-emails` |
| Action | `Allow` |
| Include → Emails | seu(s) e-mail(s) de admin |

### Passo a passo no cliente local

```bash
brew install cloudflared    # macOS
```

`~/.ssh/config`:

```ssh-config
Host ssh.lellosesfiharia.com.br
  ProxyCommand cloudflared access ssh --hostname %h
  User ubuntu
  IdentityFile ~/.ssh/id_lellos
  LocalForward 3307 127.0.0.1:3306
  ServerAliveInterval 30
```

Conecta:

```bash
ssh ssh.lellosesfiharia.com.br
```

Primeira vez abre browser para autenticação Zero Trust. Token armazenado por ~24h.

---

## 4. GUI clients

### DBeaver

1. **New Database Connection** → MariaDB
2. **Main:**
   - Host: `127.0.0.1`
   - Port: `3307`
   - Database: `<DATA_LAYER_DATABASE>`
   - User: `<DATA_LAYER_USER>` / Senha: `<DATA_LAYER_PASSWORD>`
3. (opcional) **SSH tab:** se preferir que o próprio DBeaver abra o tunnel:
   - **Use SSH Tunnel** ✓
   - Host/Port: `<ip-vps>:22`
   - User: `ubuntu`
   - Auth: Public Key → seleciona tua chave privada
   - Daí o "Main → Host" pode ficar `127.0.0.1` e "Port" `3306` (DBeaver cria o forward sozinho)

### TablePlus

1. **Create connection** → MariaDB
2. **Server tab:**
   - Host: `127.0.0.1` / Port: `3307`
   - User / Password / Database: idem
3. (opcional) **Server → Over SSH:** preencher dados do SSH para tunnel automático.

### CLI

```bash
# CSV de uma tabela
mariadb -h 127.0.0.1 -P 3307 -u $USER -p$PASS $DB \
  -e "SELECT * FROM orders" --batch | sed 's/\t/,/g' > orders.csv
```

---

## 5. Backup / restore via tunnel

### Dump completo do banco da VPS para arquivo local

Com tunnel aberto:

```bash
mariadb-dump -h 127.0.0.1 -P 3307 -u root -p \
  --single-transaction --routines --triggers \
  <DATA_LAYER_DATABASE> > lellos-$(date +%F).sql
```

`--single-transaction` evita lock; útil em InnoDB.

### Restore para outro banco

```bash
mariadb -h 127.0.0.1 -P 3307 -u root -p <DATA_LAYER_DATABASE> < lellos-2026-05-03.sql
```

Para backup direto na VPS sem trafegar tudo pela rede, ver [`incidents.md`](incidents.md#restore-de-backup-do-banco).

---

## 6. Troubleshooting

### "Address already in use" / porta local ocupada

Outra coisa já está usando `3307`. Troca para outra porta ou mata o processo:

```bash
lsof -nP -iTCP:3307 -sTCP:LISTEN
```

### "Permission denied (publickey)" no SSH

Chave privada errada. Confere `~/.ssh/config` (`IdentityFile`) e permissões:

```bash
chmod 600 ~/.ssh/id_lellos
```

### "Can't connect to server on '127.0.0.1' (61)" ao abrir cliente

Tunnel não está rodando ou caiu. Verifica se o `ssh -L ...` ainda está ativo no outro terminal.

### "Access denied for user '...@...'"

Credenciais erradas. Confere o `.env` da VPS:

```bash
ssh lellos-db 'cat ~/lellos/.env | grep DATA_LAYER'
```

### Tunnel cai após inatividade

Adiciona `ServerAliveInterval 30` no `~/.ssh/config` (ver seção 3) ou roda com flags diretas:

```bash
ssh -o ServerAliveInterval=30 -L 3307:127.0.0.1:3306 ubuntu@<ip-vps>
```

### "Lost connection to server during query" em queries longas

Aumenta timeout do cliente. No `mariadb` CLI:

```bash
mariadb -h 127.0.0.1 -P 3307 --connect-timeout=60 --net-read-timeout=600 ...
```

---

## 7. Boas práticas

- **Nunca** publica `3306` em interface pública (`0.0.0.0:3306`). Tunnel é a única via segura.
- Use o usuário `DATA_LAYER_USER` (não-root) sempre que possível. Reserva root só para backup/restore/admin.
- Comandos destrutivos (`DELETE`, `DROP`, `TRUNCATE`) sempre dentro de transação:

  ```sql
  BEGIN;
  DELETE FROM orders WHERE id = 123;
  -- conferir resultado...
  COMMIT;   -- ou ROLLBACK se algo errado
  ```

- Após terminar, fecha o terminal do tunnel (libera porta local + reduz superfície de ataque).
