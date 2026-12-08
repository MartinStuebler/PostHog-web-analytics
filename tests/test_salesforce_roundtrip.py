import importlib.util
import os
import unittest
from pathlib import Path
from unittest.mock import patch


SPEC = importlib.util.spec_from_file_location("salesforce_roundtrip", Path(__file__).with_name("salesforce_roundtrip.py"))
salesforce_roundtrip = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(salesforce_roundtrip)


class SalesforceRoundTripTests(unittest.TestCase):
    environment = {
        "RUN_ID": "run-123",
        "SALESFORCE_INSTANCE_URL": "https://example.my.salesforce.com",
        "SALESFORCE_ACCESS_TOKEN": "access-token",
    }

    def test_creates_reads_and_deletes_the_run_scoped_account(self):
        with patch.dict(os.environ, self.environment, clear=True), \
             patch.object(salesforce_roundtrip.salesforce_client, "create_test_account", return_value={"id": "account-id"}) as create, \
             patch.object(salesforce_roundtrip.salesforce_client, "read_account", return_value={"Name": "Agent Sandbox test run_id=run-123"}) as read, \
             patch.object(salesforce_roundtrip.salesforce_client, "delete_account") as delete:
            salesforce_roundtrip.main()

        create.assert_called_once_with("Agent Sandbox test run_id=run-123", "https://example.my.salesforce.com", "access-token")
        read.assert_called_once_with("account-id", "https://example.my.salesforce.com", "access-token")
        delete.assert_called_once_with("account-id", "https://example.my.salesforce.com", "access-token")

    def test_deletes_the_test_account_when_readback_fails(self):
        with patch.dict(os.environ, self.environment, clear=True), \
             patch.object(salesforce_roundtrip.salesforce_client, "create_test_account", return_value={"id": "account-id"}), \
             patch.object(salesforce_roundtrip.salesforce_client, "read_account", return_value={"Name": "wrong"}), \
             patch.object(salesforce_roundtrip.salesforce_client, "delete_account") as delete:
            with self.assertRaisesRegex(RuntimeError, "run_id=run-123"):
                salesforce_roundtrip.main()

        delete.assert_called_once_with("account-id", "https://example.my.salesforce.com", "access-token")


if __name__ == "__main__":
    unittest.main()
