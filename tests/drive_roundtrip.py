"""Create, read back, and trash one run-scoped file through Google Drive."""
import json
import os
import sys
import urllib.error
import urllib.request


API = "https://www.googleapis.com/drive/v3/files"


def request(url, method="GET", body=None, content_type="application/json"):
    data = body if isinstance(body, bytes) else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {os.environ['GOOGLE_DRIVE_ACCESS_TOKEN']}",
            "Content-Type": content_type,
        },
    )
    with urllib.request.urlopen(req, timeout=30) as response:
        raw = response.read()
        return raw if "alt=media" in url else json.loads(raw)


def create_file(run_id, folder_id):
    boundary = "agent-sandbox-boundary"
    content = f"agent-sandbox Drive round trip run_id={run_id}\n"
    metadata = json.dumps({"name": f"agent-sandbox-{run_id}.txt", "parents": [folder_id], "mimeType": "text/plain"})
    body = (
        f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{metadata}\r\n"
        f"--{boundary}\r\nContent-Type: text/plain; charset=UTF-8\r\n\r\n{content}\r\n--{boundary}--\r\n"
    ).encode()
    return request(f"https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart&fields=id,name", "POST", body, f"multipart/related; boundary={boundary}"), content.encode()


def main():
    run_id = os.environ["RUN_ID"]
    folder_id = os.environ["GOOGLE_DRIVE_TEST_FOLDER_ID"]
    created = None
    try:
        created, expected = create_file(run_id, folder_id)
        actual = request(f"{API}/{created['id']}?alt=media")
        if actual != expected:
            raise RuntimeError(f"Google Drive readback did not contain exact run_id={run_id}")
        print(f"Google Drive create/readback verified run_id={run_id}")
    finally:
        if created and created.get("id"):
            request(f"{API}/{created['id']}", "PATCH", {"trashed": True})
            print(f"Google Drive trashed run_id={run_id}")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, urllib.error.HTTPError, urllib.error.URLError, RuntimeError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
