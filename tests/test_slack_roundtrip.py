import importlib.util
import os
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch


SPEC = importlib.util.spec_from_file_location("slack_roundtrip", Path(__file__).with_name("slack_roundtrip.py"))
slack_roundtrip = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(slack_roundtrip)


class SlackRoundTripTests(unittest.TestCase):
    def setUp(self):
        self.env = {
            "RUN_ID": "run-123",
            "GOOGLE_DRIVE_ACCESS_TOKEN": "drive-token",
            "GOOGLE_DRIVE_TEST_FOLDER_ID": "folder-id",
            "SLACK_WEBHOOK_URL": "https://hooks.slack.com/test",
            "SLACK_CHANNEL_ID": "channel-id",
            "SLACK_BOT_TOKEN": "bot-token",
        }

    def test_reads_drive_posts_through_digest_reads_slack_and_cleans_up(self):
        with patch.dict(os.environ, self.env, clear=True), \
             patch.object(slack_roundtrip.drive_client, "create_text_file", return_value={"id": "file-id"}) as create, \
             patch.object(slack_roundtrip.drive_client, "read_text_file", return_value={"name": "Brief", "text": "Agent Sandbox Drive to Slack run_id=run-123"}), \
             patch.object(slack_roundtrip.digest, "post_to_slack") as post, \
             patch.object(slack_roundtrip, "api", return_value={"messages": [{"blocks": [{"text": {"text": "run_id=run-123"}}]}]}), \
             patch.object(slack_roundtrip.drive_client, "trash_file") as trash, \
             redirect_stdout(StringIO()):
            self.assertEqual(slack_roundtrip.main(), 0)

        self.assertIn("run-123", create.call_args.args[1])
        self.assertIn("run-123", post.call_args.args[0][1]["text"]["text"])
        trash.assert_called_once_with("file-id", "drive-token")

    def test_trashes_the_drive_file_when_slack_readback_fails(self):
        with patch.dict(os.environ, self.env, clear=True), \
             patch.object(slack_roundtrip.drive_client, "create_text_file", return_value={"id": "file-id"}), \
             patch.object(slack_roundtrip.drive_client, "read_text_file", return_value={"name": "Brief", "text": "run_id=run-123"}), \
             patch.object(slack_roundtrip.digest, "post_to_slack"), \
             patch.object(slack_roundtrip, "api", return_value={"messages": []}), \
             patch.object(slack_roundtrip.time, "sleep"), \
             patch.object(slack_roundtrip.drive_client, "trash_file") as trash, \
             redirect_stdout(StringIO()):
            with self.assertRaisesRegex(RuntimeError, "run-123"):
                slack_roundtrip.main()

        trash.assert_called_once_with("file-id", "drive-token")
