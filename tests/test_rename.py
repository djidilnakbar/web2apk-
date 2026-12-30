import tempfile, unittest
from pathlib import Path

from web2apk import admin, botadmin


class RenameTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        old = admin.FILE
        self.addCleanup(setattr, admin, "FILE", old)
        self.addCleanup(botadmin.PENDING.clear)
        admin.FILE = Path(tmp.name) / "users.json"
        admin.save({"12345": "Lama"})
        admin.set_expiry("12345", 9999999999)

    def test_rename_keeps_access(self):
        self.assertTrue(admin.rename("12345", "  Budi \n  Santoso "))
        self.assertEqual(admin.users()["12345"], "Budi Santoso")
        self.assertEqual(admin.expiry()["12345"], 9999999999)

    def test_rejects_empty_and_unknown(self):
        self.assertFalse(admin.rename("12345", "   "))
        self.assertFalse(admin.rename("99999", "Siapa"))
        self.assertEqual(admin.users(), {"12345": "Lama"})

    def test_blocked_stays_blocked(self):
        admin.set_blocked("12345", "Lama")
        admin.rename("12345", "Baru")
        self.assertEqual(admin.blocked()["12345"], "Baru")

    def test_web_page_escapes_name(self):
        admin.rename("12345", '<b>"x"')
        page = admin.panel_view(tab="user", uid="12345").decode()
        self.assertIn('action="rename"', page)
        self.assertNotIn('<b>"x"', page)

    def test_bot_flow(self):
        botadmin.press("a:rename:12345")
        text, _ = botadmin.typed("Siti Aminah")
        self.assertIn("Siti Aminah", text)
        self.assertEqual(admin.users()["12345"], "Siti Aminah")


if __name__ == "__main__":
    unittest.main()
