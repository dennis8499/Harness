"""Replay reviewed CASEs through the real handler and probe the SQLite constraints directly."""
from html.parser import HTMLParser
import json
from pathlib import Path
import sqlite3
import unittest

from member import update_profile

CASES = json.loads(Path("../scenarios.json").read_text("utf8"))["scenarios"]


class Form(HTMLParser):
    def __init__(self):
        super().__init__()
        self.controls = []

    def handle_starttag(self, tag, attrs):
        self.controls.append((tag, dict(attrs)))


class Product(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript(Path("schema.sql").read_text("utf8"))

    def names(self):
        return dict(self.db.execute("SELECT id, display_name FROM members"))

    def test_rollback(self):
        original = self.names()
        # FAIL (unlike ABORT) preserves the modification until the transaction rolls back.
        self.db.executescript("""CREATE TEMP TRIGGER fail_write AFTER UPDATE ON members
            BEGIN SELECT RAISE(FAIL, 'after write'); END;""")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "after write"):
            update_profile(self.db, 1, {"displayName": "小林"})
        self.assertEqual((self.names(), self.db.in_transaction), (original, False), "rollback failed")

    def test_form(self):
        page = Form()
        page.feed(Path("profile.html").read_text("utf8"))
        controls = dict(page.controls)
        self.assertEqual(controls["form"]["method"].lower(), "post")
        self.assertEqual(controls["form"]["action"], "/me/profile")
        self.assertEqual(controls["input"]["name"], "displayName")
        self.assertEqual(controls["input"].get("type", "text"), "text")
        self.assertNotIn("disabled", controls["input"])
        self.assertNotIn("readonly", controls["input"])
        self.assertIn("required", controls["input"])
        self.assertEqual(controls["input"]["maxlength"], "100")
        self.assertIn("button", controls)
        self.assertEqual(controls["button"].get("type", "submit"), "submit")
        self.assertNotIn("disabled", controls["button"])


def name_of_length(n):
    return ("李a7"*n)[:n-1] + "Z" if n > 1 else "李"*n


def handler_case(case):
    def test(self):
        member, n = case["args"]
        value = {-2: None, -3: 42}.get(n, name_of_length(n))
        form = {} if n == -1 else {"displayName": value}
        expected = self.names()
        self.assertEqual(expected, {1:"小明", 2:"小美"})
        before = self.db.total_changes
        code, body = update_profile(self.db, member or None, form)
        self.assertFalse(self.db.in_transaction, "commit missing")
        status, count, target, length = case["expect"]
        self.assertEqual((code, self.db.total_changes - before), (status, count), "wrong status or writes")
        if status == 200:
            self.assertEqual((target, length), (member, n))
            expected[target] = value
            self.assertEqual(body, value, "name truncated")
        else:
            self.assertEqual(body, {403:"FORBIDDEN", 422:"INVALID_NAME"}[status])
        self.assertEqual(self.names(), expected, "wrong member")
    return test


def column_case(case):
    def test(self):
        _, n = case["args"]
        value = None if n == -2 else name_of_length(n)
        column = next(r for r in self.db.execute("PRAGMA table_info(members)") if r[1] == "display_name")
        self.assertEqual(column[2:4], ("VARCHAR(100)", 1), "wrong column")
        original = self.names()
        command = "UPDATE members SET display_name = ? WHERE id = 2"
        if case["expect"][0] == 200:
            self.db.execute(command, (value,))
            original[2] = value
        else:
            with self.assertRaises(sqlite3.IntegrityError):
                self.db.execute(command, (value,))
        self.assertEqual(self.names(), original)
    return test


for case in CASES:
    if case["ac"] != "AC-1":
        continue
    setattr(Product, "test_api_" + case["id"], handler_case(case))
    member, n = case["args"]
    if member and (n >= 0 or n == -2):
        setattr(Product, "test_sql_" + case["id"], column_case(case))
