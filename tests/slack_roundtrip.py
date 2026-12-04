"""Post through digest.post_to_slack, then verify the exact run id with Slack Web API."""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import digest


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
    message = f"agent-sandbox Slack round trip run_id={run_id}"
    digest.post_to_slack([{"type": "section", "text": {"type": "mrkdwn", "text": message}}], os.environ["SLACK_WEBHOOK_URL"])
    channel = urllib.parse.quote(os.environ["SLACK_CHANNEL_ID"], safe="")
    for _ in range(6):
        result = api(f"https://slack.com/api/conversations.history?channel={channel}&limit=100")
        if any(run_id in block_text(item) for item in result.get("messages", [])):
            print(f"Slack readback verified run_id={run_id}")
            return 0
        time.sleep(2)
    raise RuntimeError(f"Slack did not return exact run_id={run_id}")


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (KeyError, urllib.error.HTTPError, urllib.error.URLError, RuntimeError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
