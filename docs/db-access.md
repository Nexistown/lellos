# Acesso remoto ao banco de produção

O MariaDB de produção fica isolado dentro da rede Docker da VPS. A porta `3306` é publicada **apenas em `127.0.0.1`** (loopback da VPS — `compose.prod.yml`), nunca acessível pela internet.

Para conectar do seu computador, abre-se um **túnel SSH** que encaminha uma porta local até o loopback da VPS.

```
[ Cliente local 127.0.0.1:3307 ] ──SSH─► [ VPS 127.0.0.1:3306 ] ──Docker─► [ container db ]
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
