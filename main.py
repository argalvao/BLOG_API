import json
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from google_sheets_store import init_store, list_messages, save_message


HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "8080"))


class BlogMessageHandler(BaseHTTPRequestHandler):
    def _send_json(self, payload, status=HTTPStatus.OK):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self):
        content_length = self.headers.get("Content-Length")

        if not content_length:
            return None, "Corpo da requisição ausente."

        try:
            body = self.rfile.read(int(content_length))
            payload = json.loads(body.decode("utf-8"))
            return payload, None
        except (ValueError, json.JSONDecodeError):
            return None, "JSON inválido."

    def do_GET(self):
        if self.path == "/health":
            self._send_json({"status": "ok"})
            return

        if self.path == "/messages":
            try:
                self._send_json({"messages": list_messages()}, HTTPStatus.OK)
            except Exception as error:
                self._send_json(
                    {"error": f"Falha ao buscar mensagens: {error}"},
                    HTTPStatus.INTERNAL_SERVER_ERROR,
                )
            return

        self._send_json({"error": "Rota não encontrada."}, HTTPStatus.NOT_FOUND)

    def do_POST(self):
        if self.path != "/messages":
            self._send_json({"error": "Rota não encontrada."}, HTTPStatus.NOT_FOUND)
            return

        payload, error = self._read_json_body()
        if error:
            self._send_json({"error": error}, HTTPStatus.BAD_REQUEST)
            return

        action = payload.get("action")
        message = payload.get("message")
        author = payload.get("author")

        if action != "put":
            self._send_json(
                {"error": "O campo 'action' deve ser igual a 'put'."},
                HTTPStatus.BAD_REQUEST,
            )
            return

        if not isinstance(message, str) or not message.strip():
            self._send_json(
                {"error": "O campo 'message' deve ser uma string não vazia."},
                HTTPStatus.BAD_REQUEST,
            )
            return

        if not isinstance(author, str) or not author.strip():
            self._send_json(
                {"error": "O campo 'author' deve ser uma string não vazia."},
                HTTPStatus.BAD_REQUEST,
            )
            return

        try:
            new_message = save_message(message.strip(), author.strip())
        except Exception as error:
            self._send_json(
                {"error": f"Falha ao salvar mensagem: {error}"},
                HTTPStatus.INTERNAL_SERVER_ERROR,
            )
            return

        self._send_json(
            {
                "success": True,
                "message": "Mensagem registrada com sucesso.",
                "data": new_message,
            },
            HTTPStatus.CREATED,
        )


def run_server():
    init_store()
    server = ThreadingHTTPServer((HOST, PORT), BlogMessageHandler)
    print(f"API executando em http://{HOST}:{PORT}")
    server.serve_forever()


if __name__ == "__main__":
    run_server()
