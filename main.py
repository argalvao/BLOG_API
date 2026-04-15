import json
import os
import sqlite3
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "8080"))
BASE_DIR = Path(__file__).resolve().parent
DB_FILE = BASE_DIR / "messages.db"


def get_connection():
    connection = sqlite3.connect(DB_FILE)
    connection.row_factory = sqlite3.Row
    return connection


def init_database():
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                message TEXT NOT NULL,
                author TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        connection.commit()


def load_messages():
    with get_connection() as connection:
        cursor = connection.execute(
            "SELECT id, message, author, created_at FROM messages ORDER BY id"
        )
        rows = cursor.fetchall()

    return [dict(row) for row in rows]


def save_message(message, author):
    created_at = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO messages (message, author, created_at)
            VALUES (?, ?, ?)
            """,
            (message, author, created_at),
        )
        connection.commit()
        message_id = cursor.lastrowid

    return {
        "id": message_id,
        "message": message,
        "author": author,
        "created_at": created_at,
    }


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
            self._send_json({"messages": load_messages()}, HTTPStatus.OK)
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

        new_message = save_message(message.strip(), author.strip())

        self._send_json(
            {
                "success": True,
                "message": "Mensagem registrada com sucesso.",
                "data": new_message,
            },
            HTTPStatus.CREATED,
        )


def run_server():
    init_database()
    server = ThreadingHTTPServer((HOST, PORT), BlogMessageHandler)
    print(f"API executando em http://{HOST}:{PORT}")
    server.serve_forever()


if __name__ == "__main__":
    run_server()
