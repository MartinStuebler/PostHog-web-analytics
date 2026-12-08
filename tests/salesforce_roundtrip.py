"""Create, read back, and delete one run-scoped Account in the Salesforce test org."""
import os
import sys

import salesforce_client


def main():
    run_id = os.environ["RUN_ID"]
    instance_url = os.environ["SALESFORCE_INSTANCE_URL"]
    access_token = os.environ["SALESFORCE_ACCESS_TOKEN"]
    created = None
    try:
        expected = f"Agent Sandbox test run_id={run_id}"
        created = salesforce_client.create_test_account(expected, instance_url, access_token)
        readback = salesforce_client.read_account(created["id"], instance_url, access_token)
        if readback.get("Name") != expected:
            raise RuntimeError(f"Salesforce readback did not contain exact run_id={run_id}")
        print(f"Salesforce create/readback verified run_id={run_id}")
    finally:
        if created and created.get("id"):
            salesforce_client.delete_account(created["id"], instance_url, access_token)
            print(f"Salesforce deleted test Account run_id={run_id}")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, salesforce_client.SalesforceError, RuntimeError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
