# CheckOS

Sistema **SaaS de gestão para oficinas mecânicas** (ERP/CRM vertical), construído em **Python (FastAPI)** com **banco PostgreSQL**.

Cobertura completa do fluxo real de uma oficina: **recepção → orçamento → agendamento → ordem de serviço → execução → entrega → faturamento**, além de estoque, mão de obra/comissões, financeiro e controle de usuários/permissões.

## Stack

- **Backend:** Python 3.11 · FastAPI · SQLAlchemy 2.0 · Pydantic
- **Banco:** PostgreSQL (via `psycopg2`)
- **Frontend:** SPA responsivo em HTML/JS vanilla (sem build)
- **Segurança:** JWT · bcrypt · permissões granulares · log de auditoria
- **PDF:** ReportLab

## Módulos

Clientes · Veículos · Catálogo de serviços · Mecânicos/Comissões · Boxes · Orçamentos · Agendamento · Ordem de Serviço (snapshot, checklist, horas por mecânico, status, assinatura, PDF) · Estoque (movimentações e reservas) · Financeiro (conta a receber/pagar, formas de pagamento, caixa/banco, fluxo) · Usuários/Permissões · Dashboard com KPIs.

## Executando

```bash
# 1. Dependências
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt

# 2. Banco (PostgreSQL). Em produção, ajuste CHECKOS_DATABASE_URL no .env
cp .env.example .env

# 3. Aplicar migrações
alembic upgrade head

# 4. Iniciar o servidor (cria a empresa + usuário admin inicial)
uvicorn app.main:app --host 0.0.0.0 --port 8000

# 5. Acessar
#    Web:   http://localhost:8000
#    API:   http://localhost:8000/docs
```

Em desenvolvimento, se `CHECKOS_BOOTSTRAP_ADMIN_PASS` não estiver definido, a senha inicial será gerada e exibida uma única vez no console. Em produção, configure `CHECKOS_ENVIRONMENT=production`, uma `CHECKOS_SECRET_KEY` forte e persistente, uma URL de PostgreSQL real e `CHECKOS_BOOTSTRAP_ADMIN_PASS` para a primeira inicialização. Guarde a senha inicial e remova essa variável depois que o usuário administrador tiver sido criado.

### Checklist operacional de produção

- Termine e valide uma implantação em staging antes de migrar o banco de produção.
- Execute `alembic upgrade head` como etapa única do deploy, antes de iniciar os workers da aplicação.
- Configure TLS no proxy/load balancer e limite o tamanho do corpo HTTP nele também.
- Use armazenamento persistente e compartilhado para `CHECKOS_UPLOAD_DIR` e `CHECKOS_PDF_DIR` quando houver mais de uma instância.
- Configure backups automatizados do PostgreSQL e faça um teste documentado de restauração antes do lançamento.
- Configure monitoramento de disponibilidade, erros e capacidade de disco/banco; `/health` verifica a conexão com o banco.
- Em bancos existentes, faça backup e compare o schema antes de registrar a revisão inicial com `alembic stamp head`.

### Banco local

```bash
createdb checkos                  # ou crie um banco PostgreSQL equivalente
export CHECKOS_DATABASE_URL=postgresql+psycopg2://usuario:senha@localhost:5432/checkos
alembic upgrade head              # cria/atualiza as tabelas
python scripts/seed_demo.py        # dados de exemplo (opcional)
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## Documentação

A documentação completa do projeto (modelagem, fluxos, permissões, telas, riscos e roadmap) está em **[docs/PROJETO.md](docs/PROJETO.md)**.
