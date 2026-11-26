import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from email_list_precheck import check_syntax, is_role, precheck, summarise, read_csv, write_csv
from email_list_precheck.__main__ import main


def fake_dns(domain):
    return {"example.com": (["mx.example.com"], "ok"), "gmail.com": (["gmail-smtp-in.l.google.com"], "ok"),
            "nomail.example": ([], "no_mx"), "gone.example": ([], "nxdomain")}[domain]


class T(unittest.TestCase):
    def test_syntax(self):
        for good in ["a@example.com", "first.last+tag@sub.example.co.uk"]:
            self.assertTrue(check_syntax(good)[0], good)
        for bad in ["", "plain", "a@b", "a..b@example.com", ".a@example.com", "a@-bad.com", "a b@example.com", "a@example.c"]:
            self.assertFalse(check_syntax(bad)[0], bad)

    def test_role(self):
        self.assertTrue(is_role("Info@example.com"))
        self.assertTrue(is_role("sales+x@example.com"))
        self.assertFalse(is_role("jane@example.com"))

    def test_precheck(self):
        rows = [{"email": "jane@example.com"}, {"email": "JANE@example.com"}, {"email": "info@example.com"},
                {"email": "bad"}, {"email": "x@nomail.example"}, {"email": "y@gone.example"}, {"email": "me@gmail.com"}]
        out = precheck(rows, resolver=fake_dns)
        self.assertEqual([r["precheck_status"] for r in out], ["keep", "drop", "review", "drop", "drop", "drop", "review"])
        self.assertIn("duplicate of row 2", out[1]["precheck_detail"])
        self.assertEqual(summarise(out), {"total": 7, "keep": 1, "review": 2, "drop": 4})

    def test_dns_error_does_not_drop(self):
        def boom(d): raise OSError("offline")
        out = precheck([{"email": "jane@example.com"}], resolver=boom)
        self.assertEqual(out[0]["precheck_status"], "keep")
        self.assertIn("dns_unchecked", out[0]["precheck_flags"])

    def test_cli_roundtrip(self):
        d = tempfile.mkdtemp(); src = os.path.join(d, "in.csv"); dst = os.path.join(d, "out.csv")
        open(src, "w").write("name,email\nJane,jane@example.com\nBob,not-an-email\n")
        self.assertEqual(main([src, "--no-dns", "--out", dst]), 1)
        rows, f = read_csv(dst)
        self.assertEqual([r["precheck_status"] for r in rows], ["keep", "drop"])
        self.assertEqual(main([src, "--field", "nope"]), 2)


if __name__ == "__main__":
    unittest.main()
