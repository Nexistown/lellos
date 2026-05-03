# Documentação — Lello's Esfiharia e Pizzaria

Catálogo virtual com checkout integrado ao Mercado Pago.

## Stack

- **Backend:** FastAPI + Jinja2 + aiodatalayer (MariaDB)
- **Frontend:** Alpine.js + HTMX (sem build, servido pelo Jinja)
- **Pagamento:** Mercado Pago (preference + webhook)
- **Notificações:** Telegram Bot
- **Deploy:** Docker Compose + Caddy + GHCR

## Estrutura do projeto

```
lellos/
├── main.py                  # bootstrap FastAPI + middlewares + rotas
├── migrations/              # SQL puro (yoyo-migrations)
├── source/
│   ├── app/                 # controllers (Web, Webhook, admin/*)
│   ├── boot/                # helpers, config
│   ├── core/                # view, controller, security, middlewares
│   ├── models/              # ActiveRecord (DataLayer)
│   └── support/             # serviços OOP (Checkout, MercadoPago, Telegram, ...)
├── shared/assets/           # SVGs de categoria, logo
├── storage/images/          # uploads de produtos
├── themes/
│   ├── web/                 # site público (catálogo + checkout)
│   └── admin/               # painel administrativo
└── docs/
    ├── README.md            # este arquivo
    ├── deploy.md            # runbook de deploy (Oracle Cloud)
    ├── incidents.md         # runbook de incidentes
    ├── db-access.md         # acesso remoto ao banco via SSH tunnel
    ├── notificacoes-telegram.md
    └── todos.md             # roadmap por fase
```

## Documentação adicional

- **API ao vivo:** `GET /docs` (Swagger gerado pelo FastAPI). Schemas Pydantic + rotas atualizam automaticamente.
- **Setup local:** [README do repositório](../README.md).
- **Deploy em produção:** [`deploy.md`](deploy.md).
- **Incidentes / runbook:** [`incidents.md`](incidents.md).
- **Acesso remoto ao banco:** [`db-access.md`](db-access.md).
- **Custos do projeto:** [`custos.md`](custos.md).
- **Plano de notificações Telegram:** [`notificacoes-telegram.md`](notificacoes-telegram.md).

## Convenções

- pt-BR para textos visíveis e documentação.
- `kebab-case` em arquivos HTML; `snake_case` em Python e JSON.
- URLs de assets sempre via `url_for(...)`.
- Layout base nomeado `_theme.html`.
- Funções utilitárias em `source/boot/helpers.py`.
- Controllers **não** terminam com `Controller` (ex: `Web`, `Orders`, `ProductsAdmin`).
- Recursos seguem OOP (classes em `source/support/`).
