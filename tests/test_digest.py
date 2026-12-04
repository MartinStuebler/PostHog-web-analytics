import unittest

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
