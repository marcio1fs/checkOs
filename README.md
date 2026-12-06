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

# 3. Iniciar o servidor (cria as tabelas + usuário admin automaticamente)
uvicorn app.main:app --host 0.0.0.0 --port 8000

# 4. Acessar
#    Web:   http://localhost:8000   (admin / admin123)
#    API:   http://localhost:8000/docs
```

### Banco local (sem Postgres instalado)

Este repositório usa o pacote `pgserver` para rodar um **PostgreSQL real e autocontido**:

```bash
python scripts/pg_server.py &      # inicia o Postgres
python -c "from app.core.database import init_db; init_db()"   # cria as tabelas
python scripts/seed_demo.py        # dados de exemplo (opcional)
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## Documentação

A documentação completa do projeto (modelagem, fluxos, permissões, telas, riscos e roadmap) está em **[docs/PROJETO.md](docs/PROJETO.md)**.
