import unittest
from unittest.mock import patch

import drive_client


class FakeResponse:
    def __init__(self, body):
        self.body = body

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


class DriveClientTests(unittest.TestCase):
    @patch("drive_client.urllib.request.urlopen")
    def test_reads_plain_text_file_with_its_name(self, urlopen):
        urlopen.side_effect = [
            FakeResponse(b'{"id":"file-id","name":"Brief.txt","mimeType":"text/plain"}'),
            FakeResponse(b"Use the webinar campaign this week.\n"),
        ]

        result = drive_client.read_text_file("file-id", "access-token")

        self.assertEqual(result, {"name": "Brief.txt", "text": "Use the webinar campaign this week."})
        self.assertIn("alt=media", urlopen.call_args_list[1].args[0].full_url)
        self.assertEqual(urlopen.call_args_list[0].args[0].headers["Authorization"], "Bearer access-token")

    @patch("drive_client.urllib.request.urlopen")
    def test_exports_google_doc_as_plain_text(self, urlopen):
        urlopen.side_effect = [
            FakeResponse(b'{"id":"file-id","name":"Brief","mimeType":"application/vnd.google-apps.document"}'),
            FakeResponse(b"A short brief"),
        ]

        result = drive_client.read_text_file("file-id", "access-token")

        self.assertEqual(result, {"name": "Brief", "text": "A short brief"})
        self.assertIn("/export?mimeType=text%2Fplain", urlopen.call_args_list[1].args[0].full_url)

    @patch("drive_client.urllib.request.urlopen")
    def test_rejects_an_empty_or_oversized_brief(self, urlopen):
        urlopen.side_effect = [
            FakeResponse(b'{"id":"file-id","name":"Brief.txt","mimeType":"text/plain"}'),
            FakeResponse(b" \n\t "),
        ]

        with self.assertRaisesRegex(drive_client.DriveError, "empty"):
            drive_client.read_text_file("file-id", "access-token")

        urlopen.side_effect = [
            FakeResponse(b'{"id":"file-id","name":"Brief.txt","mimeType":"text/plain"}'),
            FakeResponse(("x" * (drive_client.MAX_BRIEF_CHARS + 1)).encode()),
        ]
        with self.assertRaisesRegex(drive_client.DriveError, "too long"):
            drive_client.read_text_file("file-id", "access-token")

    @patch("drive_client.urllib.request.urlopen")
    def test_creates_and_trashes_a_text_file_inside_the_test_folder(self, urlopen):
        urlopen.side_effect = [
            FakeResponse(b'{"id":"file-id","name":"Brief.txt","mimeType":"text/plain"}'),
            FakeResponse(b""),
        ]

        created = drive_client.create_text_file("Brief.txt", "A short brief", "folder-id", "access-token")
        drive_client.trash_file(created["id"], "access-token")

        create_request = urlopen.call_args_list[0].args[0]
        trash_request = urlopen.call_args_list[1].args[0]
        self.assertIn("uploadType=multipart", create_request.full_url)
        self.assertIn('"parents": ["folder-id"]', create_request.data.decode())
        self.assertEqual(trash_request.method, "PATCH")

    @patch("drive_client.urllib.request.urlopen")
    def test_rejects_non_text_files(self, urlopen):
        urlopen.return_value = FakeResponse(b'{"id":"file-id","name":"Brief.pdf","mimeType":"application/pdf"}')

        with self.assertRaisesRegex(drive_client.DriveError, "not a text document"):
            drive_client.read_text_file("file-id", "access-token")
