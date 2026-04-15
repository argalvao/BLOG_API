from http import HTTPStatus

from flask import Flask, jsonify, request

from google_sheets_store import list_messages, save_message


app = Flask(__name__)


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.get("/messages")
def get_messages():
    try:
        return jsonify({"messages": list_messages()}), HTTPStatus.OK
    except Exception as error:
        return jsonify({"error": f"Falha ao buscar mensagens: {error}"}), HTTPStatus.INTERNAL_SERVER_ERROR


@app.post("/messages")
def post_message():
    payload = request.get_json(silent=True)

    if payload is None:
        return jsonify({"error": "JSON inválido."}), HTTPStatus.BAD_REQUEST

    action = payload.get("action")
    message = payload.get("message")
    author = payload.get("author")

    if action != "put":
        return jsonify({"error": "O campo 'action' deve ser igual a 'put'."}), HTTPStatus.BAD_REQUEST

    if not isinstance(message, str) or not message.strip():
        return jsonify({"error": "O campo 'message' deve ser uma string não vazia."}), HTTPStatus.BAD_REQUEST

    if not isinstance(author, str) or not author.strip():
        return jsonify({"error": "O campo 'author' deve ser uma string não vazia."}), HTTPStatus.BAD_REQUEST

    try:
        new_message = save_message(message.strip(), author.strip())
    except Exception as error:
        return jsonify({"error": f"Falha ao salvar mensagem: {error}"}), HTTPStatus.INTERNAL_SERVER_ERROR

    return (
        jsonify(
            {
                "success": True,
                "message": "Mensagem registrada com sucesso.",
                "data": new_message,
            }
        ),
        HTTPStatus.CREATED,
    )
