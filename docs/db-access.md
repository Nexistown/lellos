# Acesso remoto ao banco de produção

O MariaDB de produção fica isolado dentro da rede Docker da VPS. A porta `3306` é publicada **apenas em `127.0.0.1`** (loopback da VPS — `compose.prod.yml`), nunca acessível pela internet.

Para conectar do seu computador, abre-se um **túnel SSH** que encaminha uma porta local até o loopback da VPS. O cliente local (Sequel Ace, DBeaver, `mariadb` CLI) conecta nessa porta como se fosse um banco local.

```
[ Cliente local 127.0.0.1:3307 ] ──SSH─► [ VPS 127.0.0.1:3306 ] ──Docker─► [ container db ]
```

---

## 1. Pré-requisitos

- Acesso SSH à VPS via chave (`ssh ubuntu@<ip-vps>` funciona sem senha).
- Credenciais do banco do `.env` da VPS:
  - `DATA_LAYER_USER` / `DATA_LAYER_PASSWORD` (uso normal)
  - `MARIADB_ROOT_PASSWORD` (apenas para backup/restore/admin)
- Cliente local: [Sequel Ace](https://sequel-ace.com/), [DBeaver](https://dbeaver.io/), [TablePlus](https://tableplus.com/) ou `mariadb` CLI.

---

## 2. Abrir o túnel

Em um terminal local, executa e mantém rodando:

```bash
ssh -L 3307:127.0.0.1:3306 -N ubuntu@<ip-vps>
```

- `-L 3307:127.0.0.1:3306` → encaminha tua porta `3307` local para `localhost:3306` da VPS.
- `-N` → não abre shell, só mantém o túnel ativo.
- A porta local pode ser qualquer valor livre (`3307`, `13306`, etc.) — `3306` local geralmente colide com MariaDB instalado.

Mantém o terminal aberto enquanto durar a conexão. `Ctrl+C` fecha o túnel.

### Atalho via `~/.ssh/config`

Para não digitar tudo toda vez:

```ssh-config
Host lellos-tunnel
  HostName <ip-vps>
  User ubuntu
  IdentityFile ~/.ssh/id_lellos
  LocalForward 3307 127.0.0.1:3306
  ServerAliveInterval 30
  ServerAliveCountMax 3
```

Depois basta:

```bash
ssh -N lellos-tunnel
```

---

## 3. Conectar com o cliente

> **Importante:** o cliente conecta como se fosse um banco **local**, não usa a aba "SSH" do app. O túnel já está rodando no terminal.

### Sequel Ace (recomendado no macOS)

**+ Connection → Standard:**

| Campo | Valor |
|---|---|
| Host | `127.0.0.1` |
| Port | `3307` |
| Username | `<DATA_LAYER_USER>` |
| Password | `<DATA_LAYER_PASSWORD>` |
| Database | `<DATA_LAYER_DATABASE>` |

> A aba SSH do Sequel Ace funciona, mas costuma quebrar com chaves protegidas por passphrase ou keys que vivem no Keychain do macOS. Túnel manual + aba Standard é o caminho mais previsível.

### DBeaver / TablePlus

Mesmo padrão — escolha conexão MariaDB/MySQL e use:

- Host: `127.0.0.1`
- Port: `3307`
- User / Password / Database do `.env` da VPS

### CLI

```bash
mariadb -h 127.0.0.1 -P 3307 -u <DATA_LAYER_USER> -p <DATA_LAYER_DATABASE>
```

---

## 4. Backup / restore via túnel

### Dump completo da VPS para arquivo local

Com túnel aberto:

```bash
mariadb-dump -h 127.0.0.1 -P 3307 -u root -p \
  --single-transaction --routines --triggers \
  <DATA_LAYER_DATABASE> > lellos-$(date +%F).sql
```

### Restore

```bash
mariadb -h 127.0.0.1 -P 3307 -u root -p <DATA_LAYER_DATABASE> < lellos-2026-05-03.sql
```

Para backup direto na VPS sem trafegar tudo pela rede, ver [`incidents.md`](incidents.md#restore-de-backup-do-banco).

---

## 5. Segurança

O acesso é seguro por três camadas independentes:

1. **DB em `127.0.0.1:3306`** — porta não existe na internet. Scanner externo não enxerga MariaDB.
2. **SSH só com chave** — atacante precisa da chave privada local. Sem ela = `Permission denied (publickey)`.
3. **Credenciais do banco** — terceira barreira mesmo se passar pelo SSH.

### Hardening recomendado na VPS

- Desabilita auth por senha no SSH (`/etc/ssh/sshd_config`):
  ```
  PasswordAuthentication no
  PubkeyAuthentication yes
  ```
  Reload: `sudo systemctl restart ssh`
- Chave privada com **passphrase** (não vazia) + macOS Keychain (`ssh-add --apple-use-keychain`).
- Cada dev gera a própria chave; adicionar pubkey em `~ubuntu/.ssh/authorized_keys` da VPS.
- Revogar chaves de quem sai do projeto (remove linha do `authorized_keys`).
- (opcional) `fail2ban` bloqueia IPs com tentativas múltiplas de login.

### Em caso de chave comprometida

1. Remove a pubkey do `~ubuntu/.ssh/authorized_keys` da VPS.
2. Gera nova chave local (`ssh-keygen -t ed25519`).
3. Adiciona nova pubkey no `authorized_keys`.
4. Audita logs: `sudo journalctl -u ssh -n 200`.

---

## 6. Troubleshooting

### `channel X: open failed: connect failed`

Túnel SSH abriu, mas DB não responde no destino. Verifica na VPS:

```bash
docker compose -f compose.prod.yml ps
```

PORTS do `lellos-db` deve mostrar `127.0.0.1:3306->3306/tcp`. Se aparece só `3306/tcp`, o `compose.prod.yml` não foi reaplicado — recria o container:

```bash
cd ~/lellos && git pull
docker compose -f compose.prod.yml up -d --force-recreate db
```

### `Address already in use` na porta local

Outra coisa já usa `3307`. Lista e mata, ou troca para outra porta:

```bash
lsof -nP -iTCP:3307 -sTCP:LISTEN
```

### `Permission denied (publickey)` no SSH

Chave errada ou não carregada. Verifica:

```bash
ssh-add -l                                     # lista chaves no agent
ssh-add --apple-use-keychain ~/.ssh/id_lellos  # carrega + Keychain
chmod 600 ~/.ssh/id_lellos                     # permissão correta
```

Confirma que o `ssh ubuntu@<ip-vps>` direto funciona antes de tentar o túnel.

### `Can't connect to server on '127.0.0.1' (61)`

Túnel não está rodando ou caiu. Verifica se o `ssh -L ... -N` está ativo no outro terminal.

### Túnel cai após inatividade

Adiciona `ServerAliveInterval 30` no `~/.ssh/config` (ver seção 2) ou roda com flag direta:

```bash
ssh -o ServerAliveInterval=30 -L 3307:127.0.0.1:3306 -N ubuntu@<ip-vps>
```

### `Access denied for user '...@...'`

Credenciais do banco erradas. Confere o `.env` da VPS:

```bash
ssh ubuntu@<ip-vps> 'cat ~/lellos/.env | grep DATA_LAYER'
```

---

## 7. Boas práticas

- **Nunca** publicar `3306` em interface pública (`0.0.0.0:3306`). Túnel é a única via.
- Usar `DATA_LAYER_USER` (não-root) sempre que possível. Reserva root só para backup/restore/admin.
- Comandos destrutivos sempre dentro de transação:

  ```sql
  BEGIN;
  DELETE FROM orders WHERE id = 123;
  -- conferir resultado...
  COMMIT;   -- ou ROLLBACK se algo errado
  ```

- Após terminar, fechar o terminal do túnel (libera porta local + reduz superfície de ataque).
