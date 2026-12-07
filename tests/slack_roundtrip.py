"""Read a run-scoped Drive brief, post it through digest, then verify Slack readback."""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import digest
import drive_client


def api(url, data=None):
    request = urllib.request.Request(
        url,
        data=json.dumps(data).encode() if data else None,
        headers={"Authorization": f"Bearer {os.environ['SLACK_BOT_TOKEN']}", "Content-Type": "application/json"},
        method="POST" if data else "GET",
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)
    if not payload.get("ok"):
        raise RuntimeError(f"Slack Web API rejected verification: {payload.get('error', 'unknown_error')}")
    return payload


def block_text(message):
    return "\n".join(
        block.get("text", {}).get("text", "") for block in message.get("blocks", []) if isinstance(block.get("text"), dict)
    )


def main():
    run_id = os.environ["RUN_ID"]
    access_token = os.environ["GOOGLE_DRIVE_ACCESS_TOKEN"]
    folder_id = os.environ["GOOGLE_DRIVE_TEST_FOLDER_ID"]
    created = None
    try:
        source_text = f"Agent Sandbox Drive to Slack run_id={run_id}"
        created = drive_client.create_text_file(f"agent-sandbox-slack-{run_id}.txt", source_text, folder_id, access_token)
        drive_context = drive_client.read_text_file(created["id"], access_token)
        blocks = digest.build_blocks(
            {"day": "integration test", "visitors": 1, "pageviews": 1},
            1,
            None,
            [],
            drive_context=drive_context,
        )
        digest.post_to_slack(blocks, os.environ["SLACK_WEBHOOK_URL"])
        channel = urllib.parse.quote(os.environ["SLACK_CHANNEL_ID"], safe="")
        for _ in range(6):
            result = api(f"https://slack.com/api/conversations.history?channel={channel}&limit=100")
            if any(run_id in block_text(item) for item in result.get("messages", [])):
                print(f"Drive to Slack readback verified run_id={run_id}")
                return 0
            time.sleep(2)
        raise RuntimeError(f"Slack did not return exact Drive run_id={run_id}")
    finally:
        if created and created.get("id"):
            drive_client.trash_file(created["id"], access_token)
            print(f"Google Drive trashed run_id={run_id}")


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (KeyError, urllib.error.HTTPError, urllib.error.URLError, drive_client.DriveError, RuntimeError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
