import base64
import json
import os
from datetime import datetime, timezone
from threading import RLock

import gspread
from google.oauth2.service_account import Credentials


GOOGLE_SHEETS_SPREADSHEET_ID = os.getenv("GOOGLE_SHEETS_SPREADSHEET_ID", "").strip()
GOOGLE_SERVICE_ACCOUNT_JSON = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON", "").strip()

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

WORKSHEET_NAME = "messages"
WORKSHEET_HEADERS = ["id", "message", "author", "created_at"]

_LOCK = RLock()
_CLIENT = None
_SPREADSHEET = None
_WORKSHEET = None


def _column_letter(column_number):
    letters = ""
    while column_number > 0:
        column_number, remainder = divmod(column_number - 1, 26)
        letters = chr(65 + remainder) + letters
    return letters


def _parse_service_account_json(raw_value):
    value = str(raw_value or "").strip()
    if not value:
        raise RuntimeError("A variável GOOGLE_SERVICE_ACCOUNT_JSON está vazia.")

    if len(value) >= 2 and value[0] == value[-1] and value[0] in {'\"', "'"}:
        value = value[1:-1]

    try:
        data = json.loads(value)
    except json.JSONDecodeError:
        decoded_value = base64.b64decode(value).decode("utf-8")
        data = json.loads(decoded_value)

    private_key = str(data.get("private_key") or "").replace("\\n", "\n")
    if private_key and not private_key.endswith("\n"):
        private_key = f"{private_key}\n"

    data["private_key"] = private_key
    return data


def _require_settings():
    if not GOOGLE_SHEETS_SPREADSHEET_ID:
        raise RuntimeError(
            "Defina GOOGLE_SHEETS_SPREADSHEET_ID com o ID da planilha de mensagens."
        )

    if not GOOGLE_SERVICE_ACCOUNT_JSON:
        raise RuntimeError(
            "Defina GOOGLE_SERVICE_ACCOUNT_JSON com o JSON da Service Account."
        )


def _get_client():
    global _CLIENT

    with _LOCK:
        if _CLIENT is None:
            _require_settings()
            credentials = Credentials.from_service_account_info(
                _parse_service_account_json(GOOGLE_SERVICE_ACCOUNT_JSON),
                scopes=SCOPES,
            )
            _CLIENT = gspread.authorize(credentials)

        return _CLIENT


def _get_spreadsheet():
    global _SPREADSHEET

    with _LOCK:
        if _SPREADSHEET is None:
            _SPREADSHEET = _get_client().open_by_key(GOOGLE_SHEETS_SPREADSHEET_ID)

        return _SPREADSHEET


def _get_worksheet():
    global _WORKSHEET

    with _LOCK:
        if _WORKSHEET is None:
            spreadsheet = _get_spreadsheet()
            try:
                worksheet = spreadsheet.worksheet(WORKSHEET_NAME)
            except gspread.WorksheetNotFound:
                worksheet = spreadsheet.add_worksheet(
                    title=WORKSHEET_NAME,
                    rows=1000,
                    cols=max(20, len(WORKSHEET_HEADERS)),
                )

            current_headers = worksheet.row_values(1)
            if current_headers != WORKSHEET_HEADERS:
                worksheet.update(
                    f"A1:{_column_letter(len(WORKSHEET_HEADERS))}1",
                    [WORKSHEET_HEADERS],
                )

            _WORKSHEET = worksheet

        return _WORKSHEET


def init_store():
    _get_worksheet()


def list_messages():
    worksheet = _get_worksheet()
    rows = worksheet.get_all_values()

    if len(rows) <= 1:
        return []

    messages = []
    for row in rows[1:]:
        if not any(str(value).strip() for value in row):
            continue

        normalized = row + [""] * (len(WORKSHEET_HEADERS) - len(row))

        message_id = normalized[0].strip()
        try:
            message_id = int(message_id)
        except ValueError:
            message_id = 0

        messages.append(
            {
                "id": message_id,
                "message": normalized[1],
                "author": normalized[2],
                "created_at": normalized[3],
            }
        )

    return messages


def save_message(message, author):
    worksheet = _get_worksheet()
    messages = list_messages()
    next_id = (max((msg["id"] for msg in messages), default=0)) + 1
    created_at = datetime.now(timezone.utc).isoformat()

    worksheet.append_row(
        [str(next_id), message, author, created_at],
        value_input_option="USER_ENTERED",
    )

    return {
        "id": next_id,
        "message": message,
        "author": author,
        "created_at": created_at,
    }
