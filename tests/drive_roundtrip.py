"""Create, read back, and trash one run-scoped file through Google Drive."""
import os
import sys

import drive_client


def main():
    run_id = os.environ["RUN_ID"]
    folder_id = os.environ["GOOGLE_DRIVE_TEST_FOLDER_ID"]
    access_token = os.environ["GOOGLE_DRIVE_ACCESS_TOKEN"]
    created = None
    try:
        expected = f"agent-sandbox Drive round trip run_id={run_id}"
        created = drive_client.create_text_file(f"agent-sandbox-{run_id}.txt", expected, folder_id, access_token)
        actual = drive_client.read_text_file(created["id"], access_token)
        if actual["text"] != expected:
            raise RuntimeError(f"Google Drive readback did not contain exact run_id={run_id}")
        print(f"Google Drive create/readback verified run_id={run_id}")
    finally:
        if created and created.get("id"):
            drive_client.trash_file(created["id"], access_token)
            print(f"Google Drive trashed run_id={run_id}")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, drive_client.DriveError, RuntimeError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
