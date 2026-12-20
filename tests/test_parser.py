import unittest

from inbox_purge.parser import (
    format_bytes,
    group_messages_by_sender,
    parse_from_header,
    parse_unsubscribe_headers,
)


class TestParser(unittest.TestCase):
    def test_parse_from_header(self) -> None:
        self.assertEqual(
            parse_from_header('"Acme News" <news@acme.com>'),
            ("Acme News", "news@acme.com", "acme.com"),
        )
        self.assertEqual(
            parse_from_header("alerts@BANK.COM"),
            ("alerts", "alerts@bank.com", "bank.com"),
        )

    def test_parse_unsubscribe_headers(self) -> None:
        one_click = parse_unsubscribe_headers(
            "<mailto:unsub@shop.com>, <https://shop.com/unsub?id=123>",
            "List-Unsubscribe=One-Click",
        )
        self.assertEqual(one_click.http_url, "https://shop.com/unsub?id=123")
        self.assertEqual(one_click.mailto, "mailto:unsub@shop.com")
        self.assertTrue(one_click.one_click_post)

        mailto_only = parse_unsubscribe_headers("<mailto:leave@list.org>")
        self.assertIsNone(mailto_only.http_url)
        self.assertEqual(mailto_only.mailto, "mailto:leave@list.org")
        self.assertFalse(mailto_only.one_click_post)

    def test_group_messages_by_sender(self) -> None:
        grouped = group_messages_by_sender(
            [
                {
                    "id": "m1",
                    "from": "Promo <promo@store.com>",
                    "subject": "Sale 1",
                    "internal_date": 1000,
                    "is_unread": True,
                    "size_estimate": 2048,
                    "list_unsubscribe": "<https://store.com/u>",
                    "list_unsubscribe_post": "List-Unsubscribe=One-Click",
                },
                {
                    "id": "m2",
                    "from": "promo@store.com",
                    "subject": "Sale 2",
                    "internal_date": 2000,
                    "is_unread": False,
                    "size_estimate": 1024,
                    "list_unsubscribe": "",
                    "list_unsubscribe_post": "",
                },
                {
                    "id": "m3",
                    "from": "Boss <boss@work.com>",
                    "subject": "Hi",
                    "internal_date": 3000,
                    "is_unread": True,
                    "size_estimate": 512,
                    "list_unsubscribe": "",
                    "list_unsubscribe_post": "",
                },
            ]
        )

        self.assertEqual(len(grouped), 2)
        self.assertEqual(grouped[0].email, "promo@store.com")
        self.assertEqual(grouped[0].count, 2)
        self.assertEqual(grouped[0].unread_count, 1)
        self.assertEqual(grouped[0].total_bytes, 3072)
        self.assertEqual(grouped[0].name, "Promo")
        self.assertTrue(grouped[0].unsubscribe.one_click_post)
        self.assertEqual(grouped[1].email, "boss@work.com")
        self.assertEqual(grouped[1].count, 1)

    def test_format_bytes(self) -> None:
        self.assertEqual(format_bytes(0), "0 MB")
        self.assertEqual(format_bytes(2048), "2 KB")
        self.assertEqual(format_bytes(5 * 1024 * 1024), "5.0 MB")


if __name__ == "__main__":
    unittest.main()
