import json
import unittest
from unittest.mock import patch

import salesforce_client


class FakeResponse:
    def __init__(self, body):
        self.body = body

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


class SalesforceClientTests(unittest.TestCase):
    @patch("salesforce_client.urllib.request.urlopen")
    def test_creates_reads_and_deletes_a_test_account(self, urlopen):
        urlopen.side_effect = [
            FakeResponse(b'{"id":"001test","success":true}'),
            FakeResponse(b'{"Id":"001test","Name":"Agent Sandbox run_id=run-123"}'),
            FakeResponse(b""),
        ]

        created = salesforce_client.create_test_account(
            "Agent Sandbox run_id=run-123",
            "https://example.my.salesforce.com",
            "access-token",
        )
        readback = salesforce_client.read_account(
            created["id"],
            "https://example.my.salesforce.com",
            "access-token",
        )
        salesforce_client.delete_account(
            created["id"],
            "https://example.my.salesforce.com",
            "access-token",
        )

        self.assertEqual(readback["Name"], "Agent Sandbox run_id=run-123")
        create_request = urlopen.call_args_list[0].args[0]
        read_request = urlopen.call_args_list[1].args[0]
        delete_request = urlopen.call_args_list[2].args[0]
        self.assertEqual(create_request.method, "POST")
        self.assertEqual(json.loads(create_request.data), {"Name": "Agent Sandbox run_id=run-123"})
        self.assertEqual(create_request.headers["Authorization"], "Bearer access-token")
        self.assertIn("/services/data/v60.0/sobjects/Account/001test?fields=Id%2CName", read_request.full_url)
        self.assertEqual(delete_request.method, "DELETE")

    def test_rejects_non_https_instance_urls(self):
        with self.assertRaisesRegex(salesforce_client.SalesforceError, "HTTPS"):
            salesforce_client.create_test_account("test", "http://example.test", "token")


if __name__ == "__main__":
    unittest.main()
