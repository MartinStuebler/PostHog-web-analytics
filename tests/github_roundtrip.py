"""Create, read back, and close one run-scoped issue through the GitHub REST API."""
import json
import os
import sys
import urllib.error
import urllib.request


def request(url, method="GET", body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)


def main():
    run_id = os.environ["RUN_ID"]
    repo = os.environ["GITHUB_TEST_REPO"]
    issue = request(f"https://api.github.com/repos/{repo}/issues", "POST", {"title": f"Agent Sandbox run_id={run_id}", "body": f"Round-trip verification for run_id={run_id}"})
    readback = request(issue["url"])
    if run_id not in readback.get("title", "") or run_id not in readback.get("body", ""):
        raise RuntimeError(f"GitHub readback did not contain exact run_id={run_id}")
    closed = request(issue["url"], "PATCH", {"state": "closed"})
    if closed.get("state") != "closed":
        raise RuntimeError(f"GitHub did not close run_id={run_id} issue")
    print(f"GitHub create/readback/close verified run_id={run_id}")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, urllib.error.HTTPError, urllib.error.URLError, RuntimeError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
