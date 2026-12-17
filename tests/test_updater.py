import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pocketport import updater


class UpdateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / ".git").mkdir()
        self.local = "a" * 40
        self.remote = "b" * 40

    def git(self, root, *args):
        if args == ("rev-parse", "--show-toplevel"):
            return str(root)
        if args == ("remote", "get-url", "origin"):
            return updater.UPSTREAM
        if args == ("rev-parse", "HEAD"):
            return self.local
        if args[0] == "ls-remote":
            return self.remote + "\trefs/heads/main"
        if args == ("branch", "--show-current"):
            return "main"
        if args[0] == "status":
            return ""
        if args[0] == "fetch":
            return ""
        if args == ("rev-parse", "FETCH_HEAD"):
            return self.remote
        if args[0] == "merge":
            self.assertEqual(args, ("merge", "--ff-only", "--no-overwrite-ignore", self.remote))
            self.local = self.remote
            return ""
        self.fail(str(args))

    def test_check(self):
        with patch.object(updater, "_git", side_effect=self.git) as g:
            self.assertEqual(updater.check_update(self.root)["status"], "different-revision")
            self.assertFalse(any(c.args[1] in ("fetch", "merge") for c in g.call_args_list))

    def test_update(self):
        with patch.object(updater, "_git", side_effect=self.git):
            self.assertEqual(updater.update(self.root)["status"], "updated")

    def test_dirty_refused(self):
        def dirty(root, *args):
            if args[0] == "status":
                return "?? work.txt"
            return self.git(root, *args)
        with patch.object(updater, "_git", side_effect=dirty) as g:
            with self.assertRaises(ValueError):
                updater.update(self.root)
            self.assertFalse(any(c.args[1] == "fetch" for c in g.call_args_list))

    def test_fork_refused(self):
        def fork(root, *args):
            if args[0] == "remote":
                return "https://github.com/example/fork.git"
            return self.git(root, *args)
        with patch.object(updater, "_git", side_effect=fork):
            with self.assertRaises(ValueError):
                updater.check_update(self.root)

    def test_non_main_refused(self):
        def branch(root, *args):
            if args[0] == "branch":
                return "feature"
            return self.git(root, *args)
        with patch.object(updater, "_git", side_effect=branch):
            with self.assertRaises(ValueError):
                updater.update(self.root)
