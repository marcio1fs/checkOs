# CheckOS — Documentação do Projeto

Sistema SaaS de gestão para oficinas mecânicas (ERP/CRM vertical), construído em **Python (FastAPI)** + **PostgreSQL**.
Esta documentação detalha os entregáveis esperados do projeto.

---

## 1. Módulos e funcionalidades (priorizadas)

### Nível 1 — MVP (já implementado)
| Módulo | Funcionalidades implementadas |
|---|---|
| **Cadastro de Clientes** | PF/PJ, documentos, contatos (tel/WhatsApp/e-mail), endereço, classificação (particular/frota/convênio/corporativo/público), observação, histórico por cliente |
| **Cadastro de Veículos** | placa, marca, modelo, ano, chassi, renavam, cor, combustível, km, vínculo obrigatório com cliente, tipo (carro/moto/caminhão), garantia e próxima revisão (alimenta alertas), fotos de entrada/saída |
| **Catálogo de Serviços** | serviços padronizados com tempo estimado e valor de mão de obra, por categoria |
| **Mecânicos & Comissões** | cadastro com especialidades, regras de comissão (% sobre mão de obra / % sobre peças / valor fixo / sem comissão), valor/hora |
| **Boxes/Elevadores** | capacidade física por unidade |
| **Orçamento** | criação a partir de cliente/veículo, itens (serviço/peça/taxa), cálculo automático (mão de obra + peças + taxas - desconto), validade, status (rascunho/enviado/aprovado/recusado/expirado), PDF, envio por WhatsApp, conversão em OS |
| **Agendamento** | agenda por data/hora, vínculo a veículo/serviço/mecânico/box, status, confirmação, conversão em OS |
| **Ordem de Serviço (OS)** | snapshot de cliente/veículo na abertura, checklist de entrada/saída, itens, atribuição de mecânicos, registro de horas por mecânico, status controlado (aberta→em_andamento→aguardando_peça→aguardando_aprovação→concluída→entregue/cancelada), anexos, assinatura digital, PDF, observações internas e do cliente, OS de garantia/retrabalho |
| **Estoque** | cadastro de peças (código interno/original, aplicação, unidade, estoque mínimo, custo/preço), movimentações (entrada/saída/ajuste/transferência/perda) vinculadas à OS, reserva de peça, alerta de estoque mínimo |
| **Financeiro** | contas a receber (vinculadas a OS/orçamento), contas a pagar (fornecedores/despesas), formas de pagamento (dinheiro/PIX/cartão/boleto/crediário), caixa/bancos, fluxo de caixa, receivables/payables |
| **Usuários & Permissões** | perfis (administrador/gerente/recepcionista/mecânico/financeiro/estoque), permissões granulares por módulo/ação, log de auditoria, JWT |
| **Dashboard** | KPIs: faturamento, ticket médio, conversao de orçamento, OS abertas, receber/pagar, saldo de caixa, serviços mais realizados |

### Nível 2 — Próximas versões (estrutura preparada)
- Emissão de **NF-e / NFS-e** (tabelas financeiras já estruturadas para vinculação fiscal)
- **App mobile** responsivo para mecânicos (a API REST já suporta)
- Integração com **catálogos de autopeças online** (models `Product.original_code` + `Supplier`)
- **Pedidos de compra** a fornecedores (tabela `purchase_orders` pronta)
- **Notificações automáticas** via WhatsApp (dispacho com stub + modelagem de `notifications`)
- **Histórico completo por veículo** (relacionamentos `Vehicle → WorkOrder → LaborEntry/Attachment`)
- Relatórios gerenciais exportáveis (DRE simplificado, produtividade/comissão por período, giro de estoque)
- **Multi-empresa/multi-filial** (tabela `companies` + `company_memberships`)

---

## 2. Modelagem de dados principal

Banco **PostgreSQL** com **28 tabelas**. Entidades e relacionamentos principais:

```
companies ──< company_memberships >── users
      │
      ├──< clients ──< vehicles ──< vehicle_photos
      │        │              │
      │        │              └──(historico)──> work_orders (snapshot)
      │        │
      │        ├──< quotes ──< quote_items ──(service_items / products)
      │        │        │
      │        │        └──(converte)──> work_orders
      │        │
      │        └──< appointments ──(converte)──> work_orders
      │
      ├──< service_items   (catálogo)
      ├──< mechanics       (comissões)
      ├──< boxes           (capacidade)
      ├──< work_orders ──< work_order_items ──(service_items / products)
      │       │        └──< labor_entries ──> mechanics   (horas por mecânico)
      │       │        └──(vinculo)──> quotes / appointments / parent_os (garantia)
      │
      ├──< products ──< stock_movements
      │        └──< stock_reservations (reserva para OS/orçamento)
      │
      ├──< suppliers ──< supplier_payables
      ├──< customer_receivables ──(OS/orçamento)
      ├──< bank_accounts ──< cash_movements
      ├──< payments (receivable|payable)
      ├──< purchase_orders
      ├──< attachments   (anexos genéricos)
      ├──< notifications (WhatsApp/e-mail/in-app)
      └──< audit_logs    (trilha de auditoria)
```

**Pontos-chave de modelagem:**
- **Snapshot na OS:** dados de cliente/veículo são copiados para a OS no momento da abertura, garantindo histórico mesmo que o cliente mude os dados depois.
- **Itens polimórficos:** `quote_items` e `work_order_items` usam `kind` (service/part/fee) e FKs opcionais para `service_items`/`products`.
- **Comissões:** `mechanics` armazena a regra (mode/percent/fixed) calculada sobre os `labor_entries`.
- **Estoque:** `stock_movements` registra toda movimentação com tipagem (`MoveType`) e vínculo à OS; `stock_reservations` reserva peça sem mexer no saldo até o consumo.
- **Multi-empresa:** quase todas as tabelas operacionais carregam `company_id`, isolando dados por unidade.
- **Monetário:** colunas `NUMERIC(14,2)` (não Float) para evitar erros de precisão.

---

## 3. Fluxos principais

### Fluxo Orçamento → OS → Entrega → Financeiro
1. **Recepção:** recepcionista cadastra/busca cliente e veículo.
2. **Orçamento:** cria `quote` com itens (serviços do catálogo + peças do estoque); sistema calcula totais automaticamente. Pode **enviar por WhatsApp** e gerar **PDF**.
3. **Aprovação:** cliente aprova → status `aprovado`.
4. **Conversão:** orçamento aprovado vira **Ordem de Serviço** (`/quotes/{id}/convert`), herdando itens, cliente, veículo e desconto.
5. **Execução:** mecânico registra **horas** (`labor_entries`) e **status** da OS; checklist de entrada/saída; anexos; observações internas.
6. **Entrega:** status `entregue` + assinatura digital do cliente; veículo liberado.
7. **Faturamento:** criação de **conta a receber** vinculada à OS; registro de **pagamento** (forma de pagamento), que atualiza status e gera **movimento de caixa**.
8. **KPIs:** faturamento, ticket médio e saldo alimentam o dashboard.

### Fluxo de Estoque
- **Entrada:** compra/fornecedor → `stock_movement` (+) → atualiza `product.stock`.
- **Saída:** vinculada à OS → `stock_movement` (-) → atualiza saldo; se insuficiente, bloqueado.
- **Reserva:** `stock_reservation` garante peça para um orçamento/OS sem reduzir o saldo.
- **Alerta:** produto com `stock <= stock_min` aparece em "estoque baixo".

---

## 4. Papéis de usuário e permissões

Perfis com permissões granulares no formato `módulo.ação`:

| Função | Permissões principais |
|---|---|
| **Administrador** | `*` (todo acesso) |
| **Gerente** | clientes, veículos, orçamentos, agenda, OS, mecânicos, catálogo, estoque, financeiro (leitura), relatórios, boxes, notificações |
| **Recepcionista** | clientes, veículos, orçamentos, agenda, criar/editar OS, notificações, dashboard |
| **Mecânico** | ver OS, mudar status, registrar horas, adicionar anexos, ver agenda, dashboard |
| **Financeiro** | financeiro (todo), leitura de orçamentos/OS/relatórios/clientes |
| **Estoque** | estoque (todo), catálogo (leitura), OS (leitura) |

Cada usuário pode ter **overrides** (`extra_permissions` / `extra_denied`) para ajustes pontuais.
**Log de auditoria** (`audit_logs`) registra criação/edição/status/conversao de OS, orçamentos, usuários e pagamentos.

---

## 5. Telas / principais interações

Interface SPA responsiva (HTML/JS) com menu lateral:

- **Login** — autenticação JWT.
- **Dashboard** — grade de KPIs + serviços mais realizados.
- **Clientes** — lista com busca, modal de cadastro/edicao.
- **Veículos** — lista, cadastro com vínculo ao proprietário.
- **Orçamentos** — lista, detalhe com itens dinâmicos, aprovar/converter/enviar.
- **Agenda** — lista de agendamentos com status.
- **Ordem de Serviço** — lista + detalhe com snapshot, itens, status, horas, PDF, assinatura.
- **Catálogo** — aba Serviços / Mecânicos / Boxes.
- **Estoque** — produtos com busca e filtro de estoque baixo.
- **Financeiro** — abas Conta a receber / Conta a pagar / Caixa e Bancos.
- **Usuários** — gestão de perfis e permissões.

---

## 6. Pontos de atenção e riscos

1. **Precisão monetária:** uso de `NUMERIC(14,2)` em vez de float; garantir que toda soma converta Decimal→float de forma consistente.
2. **Snapshot vs. dados vivos:** a OS usa snapshot, mas financeiro/estoque usam dados atuais — definir regra clara de qual fonte prevalece.
3. **Concorrência de estoque:** reservas e saídas devem ser transacionais (bloqueio por linha) para evitar supervenda; idealizar transação `SELECT ... FOR UPDATE`.
4. **Integrações (WhatsApp/fiscal):** ainda são stubs estruturados — validar limites da API, filas de disparo e retry; NF-e exige certificado digital e atenção às regras de cada UF.
5. **Segurança/LGPD:** JWT com refresh, rotação de chave, criptografia de senhas (bcrypt já), logs de acesso, e políticas de retenção de dados de clientes.
6. **Backup:** PostgreSQL exige backup automatizado (WAL/pg_dump) e estratégia de recuperação.
7. **Performance:** índices em `number`, `client_id`, `start_at` (agenda), `company_id`; para oficinas de médio porte, particionamento por `company_id` se crescer muito.
8. **Multi-empresa:** endpoints devem sempre filtrar por `company_id` do usuário (padrão adotado em todas as rotas).

---

## 7. Roadmap de desenvolvimento

### MVP (fase atual — entregue)
- Clientes, veículos, catálogo, mecânicos/boxes, orçamento, agendamento, OS, estoque, financeiro básico, usuários/permissões, dashboard KPIs, PDF de orçamento e OS, login JWT.

### Fase 2 — Operacionalização
- App mobile responsivo para mecânicos
- Pedidos de compra + recebimento de estoque por fornecedor
- Notificações WhatsApp e e-mail com disparo real
- Checklist de inspeção técnica avançado
- Controle de garantia de serviços e peças (vencimento automático)
- Relatórios de comissão/produtividade por período

### Fase 3 — Financeiro e fiscal
- Contabilidade simples / DRE
- Emissão de NF-e e NFS-e
- Integração com catálogos de autopeças online
- Fluxo de caixa projetado e conciliação bancária

### Fase 4 — Escala
- Multi-empresa/multi-filial completo
- Notificações em tempo real (WebSockets)
- Automações (lembrete de revisão, cobrança de atrasados)
- Backup e réplica de banco, ambiente de staging/produção

---

## Como rodar o sistema

```bash
# 1. Instalar dependências
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt

# 2. Configurar o banco (PostgreSQL)
cp .env.example .env   # ajuste CHECKOS_DATABASE_URL e segredos

# 3. Aplicar migrações versionadas
alembic upgrade head

# 4. Iniciar o servidor (cria empresa + usuário admin inicial)
uvicorn app.main:app --host 0.0.0.0 --port 8000

# 5. Acessar
#    Web:  http://localhost:8000
#    API:  http://localhost:8000/docs (somente desenvolvimento)
```

> Em desenvolvimento e produção, configure um servidor PostgreSQL acessível pela URL do banco.
> Em produção, use um PostgreSQL gerenciado, `CHECKOS_ENVIRONMENT=production`, uma chave JWT persistente
> e a senha inicial do administrador.
