# API de eventos

Aplicação para cadastro, consulta de eventos e venda de ingressos.

**Tecnologias:** Python, FastAPI e SQLite.

Projeto recebido para avaliação e manutenção na UC-13 — Técnico em Informática.

## Estrutura do projeto

```
rec_UC13/
├── app/
│   ├── __init__.py
│   ├── main.py          # rotas HTTP e tradução de erros em códigos de status
│   ├── repositorio.py   # acesso ao SQLite e regras de negócio
│   └── schemas.py       # validação dos dados recebidos (Pydantic)
├── dados/
│   └── eventos.db       # base SQLite de demonstração (versionada)
├── evidencias/          # relatório técnico e capturas de tela dos testes
├── requirements.txt
└── README.md
```

## Ambiente e execução

### Requisitos

- Python 3.10 ou superior (o ambiente do projeto foi criado com Python 3.14).
- `pip` e o módulo `venv`.

### Instalação

**Windows (PowerShell):**

```powershell
git clone <url-do-repositorio>
cd rec_UC13
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Se o PowerShell bloquear a ativação do ambiente virtual, execute antes
`Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`.

**Linux / macOS:**

```bash
git clone <url-do-repositorio>
cd rec_UC13
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Configuração



### Base de demonstração

O arquivo `dados/eventos.db` faz parte do repositório e é necessário para
executar o projeto: a aplicação **não cria o banco nem as tabelas**. Se o arquivo
não existir, o SQLite cria um arquivo vazio e as consultas falham com o erro
`no such table: eventos`.

Conteúdo inicial da base:

| id | nome                   | capacidade | ingressos_vendidos |
|----|------------------------|-----------:|-------------------:|
| 1  | Feira de Tecnologia    | 80         | 12                 |
| 2  | Mostra de Projetos     | 120        | 40                 |
| 3  | Oficina de Programação | 30         | 30 (esgotado)      |
| 4  | Confra do SENAC        | 10         | 0                  |
| 5  | Samba solidário        | 1500       | 0                  |

Esquema da tabela, caso seja necessário recriar a base:

```sql
CREATE TABLE eventos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    capacidade INTEGER NOT NULL CHECK (capacidade > 0),
    ingressos_vendidos INTEGER NOT NULL DEFAULT 0 CHECK (ingressos_vendidos >= 0)
);
```

Para voltar a base ao estado de demonstração depois de testes:
`git restore dados/eventos.db`.

### Execução

Na pasta do projeto, com o ambiente virtual ativo:

```bash
uvicorn app.main:app --reload
```

- API: <http://127.0.0.1:8000>
- Documentação interativa (Swagger): <http://127.0.0.1:8000/docs>

## Operações e exemplos de uso

### Rotas

| Método | Rota                                   | Descrição                                   | Respostas          |
|--------|----------------------------------------|---------------------------------------------|--------------------|
| GET    | `/api/saude`                           | Verifica se o serviço está no ar            | 200                |
| GET    | `/api/eventos`                         | Lista todos os eventos                      | 200                |
| GET    | `/api/eventos/{id}`                    | Consulta um evento                          | 200, 404           |
| POST   | `/api/eventos`                         | Cadastra um evento                          | 201, 422           |
| PUT    | `/api/eventos/{id}`                    | Atualiza nome e capacidade                  | 200, 404, 409, 422 |
| DELETE | `/api/eventos/{id}`                    | Exclui evento sem ingressos vendidos        | 204, 404, 409      |
| POST   | `/api/eventos/{id}/ingressos`          | Vende ingressos                             | 201, 404, 409, 422 |
| POST   | `/api/eventos/{id}/cancelamentos`      | Cancela ingressos vendidos                  | 200, 404, 409, 422 |
| GET    | `/api/eventos/{id}/disponibilidade`    | Vagas disponíveis (capacidade − vendidos)   | 200, 404           |
| GET    | `/api/relatorios/mais-vendidos`        | Até 3 eventos com mais ingressos vendidos   | 200                |
       |

### Regras de negócio

- **Venda:** não pode ultrapassar a capacidade. Se `vendidos + quantidade > capacidade`,
  responde 409 e nada é alterado. Vender exatamente o que resta é permitido.
- **Cancelamento:** não pode ultrapassar o total vendido. Se `quantidade > vendidos`,
  responde 409 e nada é alterado.
- **Atualização:** a nova capacidade não pode ser menor que o total vendido
  (igual é aceito). Caso contrário, 409.
- **Exclusão:** só é permitida para eventos com 0 ingressos vendidos (204). Com
  vendas, o evento é preservado e a resposta é 409.
- **Ranking:** ordem decrescente de ingressos vendidos, máximo de 3 eventos; em
  caso de empate, vem primeiro o evento de menor `id`.
- **Dados inválidos (422):** `nome` com 3 a 100 caracteres, `capacidade` e
  `quantidade` inteiros maiores que zero.
- Identificador inexistente responde 404 com `{"detail": "Evento não encontrado"}`.

As regras de venda, cancelamento, atualização e exclusão são aplicadas dentro da
própria instrução SQL (cláusula `WHERE` condicional). Quando a condição é falsa,
o banco não altera a linha, e a recusa não deixa dados pela metade.

### Exemplos de requisição e resposta

Os valores abaixo partem da base de demonstração. As chamadas também podem ser
feitas pelo Swagger (`/docs`).

**Disponibilidade**

```
GET /api/eventos/1/disponibilidade
```

```json
200 OK
{
  "evento_id": 1,
  "nome": "Feira de Tecnologia",
  "capacidade": 80,
  "ingressos_vendidos": 12,
  "vagas_disponiveis": 68
}
```

**Cadastro de evento**

```
POST /api/eventos
{"nome": "Hackathon de Sistemas", "capacidade": 50}
```

```json
201 Created
{"id": 6, "nome": "Hackathon de Sistemas", "capacidade": 50, "ingressos_vendidos": 0}
```

**Venda de ingressos**

```
POST /api/eventos/4/ingressos
{"quantidade": 3}
```

```json
201 Created
{"id": 4, "nome": "Confra do SENAC", "capacidade": 10, "ingressos_vendidos": 3}
```

Venda acima das vagas (o evento 3 está esgotado):

```
POST /api/eventos/3/ingressos
{"quantidade": 1}
```

```json
409 Conflict
{"detail": "Vagas insuficientes: solicitados 1, disponíveis 0"}
```

**Cancelamento de ingressos**

```
POST /api/eventos/1/cancelamentos
{"quantidade": 2}
```

```json
200 OK
{"id": 1, "nome": "Feira de Tecnologia", "capacidade": 80, "ingressos_vendidos": 10}
```

Cancelamento acima do vendido (o evento 4 não tem vendas):

```
POST /api/eventos/4/cancelamentos
{"quantidade": 1}
```

```json
409 Conflict
{"detail": "Saldo insuficiente: solicitados 1 cancelamentos, vendidos 0"}
```

**Atualização de evento**

```
PUT /api/eventos/1
{"nome": "Feira de Tecnologia 2026", "capacidade": 100}
```

```json
200 OK
{"id": 1, "nome": "Feira de Tecnologia 2026", "capacidade": 100, "ingressos_vendidos": 12}
```

Capacidade abaixo do vendido (o evento 2 tem 40 vendidos):

```
PUT /api/eventos/2
{"nome": "Mostra de Projetos", "capacidade": 30}
```

```json
409 Conflict
{"detail": "Capacidade não pode ser menor que os 40 ingressos já vendidos"}
```

**Ranking de mais vendidos**

```
GET /api/relatorios/mais-vendidos
```

```json
200 OK
[
  {"id": 2, "nome": "Mostra de Projetos", "capacidade": 120, "ingressos_vendidos": 40},
  {"id": 3, "nome": "Oficina de Programação", "capacidade": 30, "ingressos_vendidos": 30},
  {"id": 1, "nome": "Feira de Tecnologia", "capacidade": 80, "ingressos_vendidos": 12}
]
```

**Relatório de ocupação**

```
GET /api/relatorios/ocupacao
```

```json
200 OK
{
  "total_eventos": 5,
  "capacidade_total": 1740,
  "ingressos_vendidos": 82,
  "vagas_disponiveis": 1658
}
```

**Exclusão controlada**

```
DELETE /api/eventos/6          → 204 No Content (evento sem vendas)
DELETE /api/eventos/2          → 409 Conflict
```

```json
{"detail": "Evento possui 40 ingressos vendidos e não pode ser excluído"}
```

**Dados inválidos**

```
POST /api/eventos/4/ingressos
{"quantidade": 0}
```

```json
422 Unprocessable Entity   (resposta resumida)
{
  "detail": [
    {
      "type": "greater_than",
      "loc": ["body", "quantidade"],
      "msg": "Input should be greater than 0",
      "input": 0,
      "ctx": {"gt": 0}
    }
  ]
