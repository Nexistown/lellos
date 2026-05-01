# Documentação — Lello's Esfiharia e Pizzaria

Catálogo virtual com checkout integrado ao Mercado Pago.

## Stack

- **Backend:** FastAPI + Jinja2 + aiodatalayer (MariaDB)
- **Frontend:** Alpine.js + HTMX (sem build, servido pelo Jinja)
- **Pagamento:** Mercado Pago (preference + webhook)

## Estrutura do projeto

```
lellos/
├── main.py                  # bootstrap FastAPI + mounts
├── source/
│   ├── app/                 # controllers (Web, Admin)
│   ├── boot/                # helpers, config
│   ├── core/                # view, model, controller base
│   └── support/             # integrações externas
├── shared/
│   └── assets/              # assets compartilhados (logo, data.js)
├── themes/
│   ├── web/                 # site público (catálogo + checkout)
│   │   ├── _theme.html
│   │   ├── catalog.html
│   │   ├── confirm-purchase.html
│   │   ├── partials/
│   │   └── assets/{css,js}/
│   └── admin/               # painel administrativo
│       ├── _theme.html
│       ├── dash.html
│       ├── partials/
│       └── assets/{css,js}/
└── docs/
    ├── README.md            # este arquivo
    ├── database.md          # schema MariaDB
    ├── endpoints.md         # rotas FastAPI
    └── templates.md         # contratos dos templates Jinja
```

## Próximos passos sugeridos

1. **Migrations** — criar schema descrito em `database.md` (ferramenta sugerida: `alembic` ou SQL puro versionado em `source/migrations/`).
2. **Repositories** — uma classe por agregado (`CustomerRepository`, `OrderRepository`, `ProductRepository`).
3. **Endpoints públicos** — implementar `GET /` (com `menu` carregado do banco), `POST /checkout`, `GET /pedido/confirmado`.
4. **Mercado Pago** — `MercadoPagoService` encapsulando criação de preferência e validação de webhook.
5. **Admin** — `GET /admin` + APIs JSON; protocolar autenticação antes de expor `/admin/api/*`.
6. **Migração do `data.js`** — quando `/api/menu` estiver pronto, substituir `MENU_DATA` estático pelo fetch.

## Convenções

- pt-BR para textos visíveis e documentação.
- `kebab-case` em arquivos HTML; `snake_case` em Python e JSON.
- URLs de assets sempre via `url_for(...)`.
- Layout base nomeado `_theme.html`.
