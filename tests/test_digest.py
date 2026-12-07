import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import digest


class DigestTests(unittest.TestCase):
    def test_builds_a_digest_with_a_real_message_block(self):
        blocks = digest.build_blocks(
            {"day": "2026-12-01", "visitors": 4, "pageviews": 8},
            3,
            {"path": "/docs", "visitors": 2},
            [],
        )
        self.assertEqual(blocks[0]["type"], "section")
        self.assertIn("4 visitors", blocks[0]["text"]["text"])

    def test_adds_google_drive_context_as_a_second_slack_block(self):
        blocks = digest.build_blocks(
            {"day": "2026-12-01", "visitors": 4, "pageviews": 8},
            3,
            {"path": "/docs", "visitors": 2},
            [],
            drive_context={"name": "Campaign brief.txt", "text": "Prioritize the webinar campaign."},
        )

        self.assertEqual(len(blocks), 2)
        self.assertIn("Google Drive: Campaign brief.txt", blocks[1]["text"]["text"])
        self.assertIn("Prioritize the webinar campaign.", blocks[1]["text"]["text"])

    def test_drive_token_without_a_brief_file_leaves_the_digest_unchanged(self):
        with patch.dict("os.environ", {"GOOGLE_DRIVE_ACCESS_TOKEN": "token"}, clear=True):
            self.assertIsNone(digest.load_drive_context())

    def test_drive_brief_file_requires_an_access_token(self):
        with patch.dict("os.environ", {"GOOGLE_DRIVE_DIGEST_FILE_ID": "file-id"}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "GOOGLE_DRIVE_ACCESS_TOKEN"):
                digest.load_drive_context()

    def test_drive_context_reads_the_configured_file(self):
        with patch.dict("os.environ", {
            "GOOGLE_DRIVE_ACCESS_TOKEN": "token",
            "GOOGLE_DRIVE_DIGEST_FILE_ID": "file-id",
        }, clear=True):
            with patch("digest.drive_client.read_text_file", return_value={"name": "Brief", "text": "Ship it."}) as read:
                self.assertEqual(digest.load_drive_context(), {"name": "Brief", "text": "Ship it."})

        read.assert_called_once_with("file-id", "token")

    def test_main_posts_the_drive_context_with_the_analytics_digest(self):
        with patch.dict("os.environ", {
            "POSTHOG_API_KEY": "posthog-token",
            "SLACK_WEBHOOK_URL": "https://hooks.slack.com/test",
        }, clear=True):
            with patch("digest.ph.yesterday_totals", return_value={"day": "2026-12-01", "visitors": 4, "pageviews": 8}), \
                 patch("digest.ph.baseline_visitors", return_value=3), \
                 patch("digest.ph.top_page_excluding_home", return_value=None), \
                 patch("digest.ph.tagged_campaigns", return_value=[]), \
                 patch("digest.load_drive_context", return_value={"name": "Brief", "text": "Focus on activation."}), \
                 patch("digest.post_to_slack") as post, \
                 redirect_stdout(io.StringIO()):
                self.assertEqual(digest.main(), 0)

        blocks = post.call_args.args[0]
        self.assertIn("4 visitors", blocks[0]["text"]["text"])
        self.assertIn("Focus on activation.", blocks[1]["text"]["text"])

    def test_drive_context_cannot_create_slack_markup(self):
        blocks = digest.build_blocks(None, None, None, [], drive_context={"name": "<brief>", "text": "<!channel> & <script>"})
        self.assertIn("&lt;!channel&gt;", blocks[1]["text"]["text"])
        self.assertIn("&amp;", blocks[1]["text"]["text"])

    def test_dry_run_prints_every_block_without_posting(self):
        output = io.StringIO()
        with patch.dict("os.environ", {"POSTHOG_API_KEY": "posthog-token"}, clear=True), \
             patch.object(digest.sys, "argv", ["digest.py", "--dry-run"]), \
             patch("digest.ph.yesterday_totals", return_value={"day": "2026-12-01", "visitors": 4, "pageviews": 8}), \
             patch("digest.ph.baseline_visitors", return_value=3), \
             patch("digest.ph.top_page_excluding_home", return_value=None), \
             patch("digest.ph.tagged_campaigns", return_value=[]), \
             patch("digest.load_drive_context", return_value={"name": "Brief", "text": "Context from Drive."}), \
             patch("digest.post_to_slack") as post, \
             redirect_stdout(output):
            self.assertEqual(digest.main(), 0)

        self.assertIn("Context from Drive.", output.getvalue())
        post.assert_not_called()
