# Blog API (Registro de Mensagens)

API em Python para registrar mensagens de blog via HTTP.

Persistência: Google Sheets (planilha Google).

## Requisitos

- Python 3.9+
- Conta Google Cloud com Service Account habilitada para Google Sheets API e Google Drive API

## Configuração da planilha

1. Crie uma planilha no Google Sheets.
2. Copie o ID da planilha (trecho da URL entre `/d/` e `/edit`).
3. Crie uma Service Account no Google Cloud e gere a chave JSON.
4. Compartilhe a planilha com o e-mail da Service Account (permissão de editor).

## Variáveis de ambiente

Defina no ambiente:

- `GOOGLE_SHEETS_SPREADSHEET_ID`: ID da planilha.
- `GOOGLE_SERVICE_ACCOUNT_JSON`: JSON completo da Service Account em uma única linha.

Exemplo (Linux/macOS):

```bash
export GOOGLE_SHEETS_SPREADSHEET_ID="seu_sheet_id"
export GOOGLE_SERVICE_ACCOUNT_JSON='{"type":"service_account",...}'
```

Observação: se a chave privada tiver quebras de linha, mantenha como `\n` no valor da variável.

## Como executar

No diretório `BLOG_API`:

```bash
pip install -r requirements.txt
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

As mensagens são persistidas na planilha Google configurada por variáveis de ambiente.

Na primeira execução, a API cria automaticamente (ou atualiza) a aba `messages` com as colunas:

- `id`
- `message`
- `author`
- `created_at`

## Deploy no Vercel

1. Instale a CLI:

```bash
npm i -g vercel
```

2. No diretório do projeto, faça login e deploy:

```bash
vercel login
vercel
vercel --prod
```

3. No projeto da Vercel, configure as variáveis de ambiente:

- `GOOGLE_SHEETS_SPREADSHEET_ID`
- `GOOGLE_SERVICE_ACCOUNT_JSON`

Este projeto já inclui:

- `api/index.py` (entrypoint Python serverless)
- `vercel.json` (roteamento para a API)
