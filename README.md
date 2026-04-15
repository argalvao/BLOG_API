# Blog API (Registro de Mensagens)

API em Python para registrar mensagens de blog via HTTP.

## Requisitos

- Python 3.9+

## Como executar

No diretório `BLOG_API`:

```bash
python3 main.py
```

A API inicia em `http://0.0.0.0:8080`.

## Endpoint principal

### `POST /messages`

Payload esperado:

```json
{
  "action": "put",
  "message": "mensagem",
  "author": "nome do autor"
}
```

Resposta de sucesso (`201 Created`):

```json
{
  "success": true,
  "message": "Mensagem registrada com sucesso.",
  "data": {
    "id": 1,
    "message": "mensagem",
    "author": "nome do autor",
    "created_at": "2026-04-15T00:00:00+00:00"
  }
}
```

## Endpoints auxiliares

- `GET /health`: verifica status da API.
- `GET /messages`: lista mensagens registradas.

## Exemplo com curl

```bash
curl -X POST http://localhost:8080/messages \
  -H "Content-Type: application/json" \
  -d '{"action":"put","message":"Olá blog!","author":"Abel"}'
```

As mensagens são persistidas no banco SQLite `messages.db` na pasta do projeto.
