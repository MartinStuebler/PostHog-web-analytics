"""Read a short, approved Google Drive briefing for the Slack digest."""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request


FILES_API = "https://www.googleapis.com/drive/v3/files"
UPLOAD_API = "https://www.googleapis.com/upload/drive/v3/files"
GOOGLE_DOC_MIME_TYPE = "application/vnd.google-apps.document"
MAX_BRIEF_CHARS = 2_800


class DriveError(RuntimeError):
    pass


def _file_url(file_id: str, suffix: str = "") -> str:
    return f"{FILES_API}/{urllib.parse.quote(file_id, safe='')}{suffix}"


def request(url: str, access_token: str, method: str = "GET", body: bytes | None = None, content_type: str = "application/json") -> bytes:
    req = urllib.request.Request(
        url,
        data=body,
        method=method,
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": content_type,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            return response.read()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode(errors="replace")[:300]
        raise DriveError(f"Google Drive rejected request ({exc.code}): {detail}") from exc
    except urllib.error.URLError as exc:
        raise DriveError(f"Could not reach Google Drive: {exc.reason}") from exc


def file_metadata(file_id: str, access_token: str) -> dict:
    payload = request(_file_url(file_id, "?fields=id,name,mimeType"), access_token)
    try:
        return json.loads(payload)
    except json.JSONDecodeError as exc:
        raise DriveError("Google Drive returned invalid file metadata") from exc


def read_text_file(file_id: str, access_token: str) -> dict:
    """Return an approved text or Google Docs file, bounded for one Slack block."""
    metadata = file_metadata(file_id, access_token)
    name = str(metadata.get("name") or "Google Drive briefing")
    mime_type = metadata.get("mimeType")

    if mime_type == GOOGLE_DOC_MIME_TYPE:
        raw = request(_file_url(file_id, "/export?mimeType=text%2Fplain"), access_token)
    elif isinstance(mime_type, str) and (mime_type.startswith("text/") or mime_type == "application/json"):
        raw = request(_file_url(file_id, "?alt=media"), access_token)
    else:
        raise DriveError(f"Google Drive file '{name}' is not a text document")

    try:
        text = raw.decode("utf-8").strip()
    except UnicodeDecodeError as exc:
        raise DriveError(f"Google Drive file '{name}' is not UTF-8 text") from exc
    if not text:
        raise DriveError(f"Google Drive file '{name}' is empty")
    if len(text) > MAX_BRIEF_CHARS:
        raise DriveError(f"Google Drive file '{name}' is too long, limit is {MAX_BRIEF_CHARS} characters")
    return {"name": name, "text": text}


def create_text_file(name: str, text: str, folder_id: str, access_token: str) -> dict:
    """Create a test-only text file in the configured sandbox folder."""
    boundary = "agent-sandbox-boundary"
    metadata = json.dumps({"name": name, "parents": [folder_id], "mimeType": "text/plain"})
    body = (
        f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{metadata}\r\n"
        f"--{boundary}\r\nContent-Type: text/plain; charset=UTF-8\r\n\r\n{text}\r\n--{boundary}--\r\n"
    ).encode()
    raw = request(
        f"{UPLOAD_API}?uploadType=multipart&fields=id,name,mimeType",
        access_token,
        method="POST",
        body=body,
        content_type=f"multipart/related; boundary={boundary}",
    )
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise DriveError("Google Drive returned invalid create response") from exc


def trash_file(file_id: str, access_token: str) -> None:
    request(_file_url(file_id), access_token, method="PATCH", body=b'{"trashed":true}')
