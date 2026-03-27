"""
Google Sheets adapter — reads a sheet range via the Sheets API.
Uses the service account from GOOGLE_APPLICATION_CREDENTIALS_B64 env var.

The sheet must be shared with the service account email address.

Config shape:
{
    "spreadsheet_id": "1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgVE2upms",
    "range":          "Sheet1!A:Z",
    "has_header":     true          # treat first row as column names
}
"""

import base64
import json
import os

from google.oauth2 import service_account
from googleapiclient.discovery import build


_SCOPES = ["https://www.googleapis.com/auth/spreadsheets.readonly"]


def _get_credentials() -> service_account.Credentials:
    b64 = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS_B64")
    if not b64:
        raise RuntimeError("GOOGLE_APPLICATION_CREDENTIALS_B64 is not set in the environment")
    info = json.loads(base64.b64decode(b64))
    return service_account.Credentials.from_service_account_info(info, scopes=_SCOPES)


def fetch(config: dict) -> dict:
    spreadsheet_id = config.get("spreadsheet_id")
    range_          = config.get("range", "Sheet1!A:Z")
    has_header      = config.get("has_header", True)

    if not spreadsheet_id:
        raise ValueError("google_sheets adapter requires 'spreadsheet_id' in config")

    creds   = _get_credentials()
    service = build("sheets", "v4", credentials=creds, cache_discovery=False)
    sheet   = service.spreadsheets()

    result = sheet.values().get(
        spreadsheetId=spreadsheet_id,
        range=range_,
    ).execute()

    values = result.get("values", [])
    if not values:
        return {"spreadsheet_id": spreadsheet_id, "range": range_, "rows": []}

    if has_header and len(values) > 1:
        headers = values[0]
        rows = [
            {headers[i]: row[i] if i < len(row) else "" for i in range(len(headers))}
            for row in values[1:]
        ]
    else:
        rows = [{"col_" + str(i): v for i, v in enumerate(row)} for row in values]

    # Fetch sheet title for context
    meta = sheet.get(
        spreadsheetId=spreadsheet_id,
        fields="properties.title,sheets.properties.title",
    ).execute()
    workbook_title = meta.get("properties", {}).get("title", "")

    return {
        "spreadsheet_id": spreadsheet_id,
        "workbook_title": workbook_title,
        "range":          range_,
        "row_count":      len(rows),
        "rows":           rows,
    }
