# Custos do projeto

Mapeamento dos custos atuais e planejados da operação. Valores em reais (R$), atualizados em **2026-05-03**.

---

## Custos fixos atuais

| Item | Provedor | Valor | Periodicidade | Observações |
|---|---|---|---|---|
| Hospedagem (VPS) | Oracle Cloud Always Free | **R$ 0,00** | mensal | VM `VM.Standard.E2.1.Micro` (1 GB RAM, 1/8 OCPU AMD x86-64). Free vitalício enquanto Oracle mantiver o programa. |
| Domínio | Registro `.com.br` | **R$ 76,00** | 2 anos (≈ R$ 3,17/mês) | `lellosesfiharia.com.br`. Renovação prevista em 2028. |
| DNS / CDN / TLS | Cloudflare Free | **R$ 0,00** | mensal | DNS gerenciado, proxy CDN, TLS automático, Cloudflare Insights, Zero Trust básico (até 50 usuários). |
| TLS no servidor | Let's Encrypt via Caddy | **R$ 0,00** | mensal | Renovação automática. |
| Bot Telegram (notificação interna admin) | Telegram Bot API | **R$ 0,00** | mensal | API pública, sem limite prático para volume da loja. |
| Container Registry | GitHub Container Registry | **R$ 0,00** | mensal | Imagens públicas free; privadas têm cota generosa para projeto solo. |
| CI/CD | GitHub Actions | **R$ 0,00** | mensal | Tier gratuito de minutos é mais que suficiente para 1 deploy/dia. |

**Total fixo mensal:** ≈ **R$ 3,17** (apenas amortização do domínio).

---

## Custos variáveis (transacionais)

### Mercado Pago — taxas por transação aprovada

| Meio | Taxa (%) | Tarifa fixa | Recebimento |
|---|---|---|---|
| Pix | 0,99% | — | imediato |
| Cartão de crédito (à vista) | ~4,99% | R$ 0,49 por venda | 14 dias (D+14) |
| Cartão de crédito (parcelado, 2-12x sem juros) | 4,99% – 5,31% | R$ 0,49 por venda | varia por parcelamento |
| Cartão de débito | 1,99% | — | 14 dias |
| Boleto | 3,49% | R$ 1,99 | 1-3 dias úteis |

> Valores aproximados do plano padrão MP (Brasil) em 2026. Taxa pode variar conforme volume mensal e negociação direta. **Não há custo de adesão nem mensalidade**, só por transação aprovada. Saque para conta bancária próprio CPF/CNPJ é grátis.

### Exemplo de impacto (pizzaria média, ticket R$ 80)

Volume hipotético: **300 pedidos/mês**, mix 60% Pix + 40% crédito à vista.

- Pix: 180 × R$ 80 × 0,99% = **R$ 142,56**
- Crédito: 120 × (R$ 80 × 4,99% + R$ 0,49) = **R$ 537,84**
- **Total taxas MP/mês:** ≈ **R$ 680,40**

Esse custo **não é desembolso direto** — é descontado dos pagamentos antes do repasse pra conta.

---

## Custos planejados (não ativos hoje)

### Notificação WhatsApp ao cliente (futuro)

Backlog em [`todos.md`](todos.md#notificação-whatsapp-para-o-cliente). Decisão de provider impacta custo:

| Provider | Modelo | Custo estimado | Observações |
|---|---|---|---|
| **WhatsApp Cloud API** (Meta oficial) | Por conversa iniciada | ~R$ 0,40 por conversa de "utilidade" (status do pedido) | Exige verificação de business. As primeiras 1.000 conversas/mês são grátis. |
| **Z-API** | Mensalidade fixa | ~R$ 200/mês (plano básico) | Usa WhatsApp Web não-oficial. Risco de bloqueio. |
| **Evolution API** | Self-hosted ou SaaS | R$ 0 (self-hosted) ou R$ 50-150/mês (SaaS) | Open-source, mesmo modelo do Z-API. |

Estimativa para 300 pedidos/mês × 3 mensagens/pedido (criado, pago, saiu pra entrega) = 900 conversas → **dentro do free tier do WA Cloud API**, custo ≈ R$ 0/mês. Acima de 1.000, cobrança proporcional.

### Backup do banco fora da VPS (futuro)

Backlog em [`todos.md`](todos.md). Opções:

| Solução | Custo estimado | Observações |
|---|---|---|
| Cloudflare R2 | ~R$ 0,07/GB/mês | 10 GB grátis. Para dump diário de < 100 MB, custo essencialmente zero. |
| Backblaze B2 | ~R$ 0,04/GB/mês | 10 GB grátis. |
| Oracle Object Storage | dentro do Always Free (10 GB) | mesmo provider, simplifica auth. |

---

## Resumo

| Categoria | Hoje | Em 12 meses (estimativa) |
|---|---|---|
| Fixo (infra + domínio) | R$ 3,17/mês | ≈ R$ 38/ano |
| Variável (taxas MP) | R$ 0 (sem vendas atuais) | depende do volume — ~R$ 680/mês para 300 pedidos a R$ 80 |
| Planejado (WhatsApp + backup) | — | até R$ 50/mês na pior hipótese |

**TCO estimado em operação plena:** R$ ~700/mês, do qual >95% é taxa transacional do MP descontada na própria venda. Custo direto de manutenção da plataforma: **menos de R$ 50/mês**.
