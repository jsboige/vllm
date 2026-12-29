"""Unit tests of `qwen4_upstream_watch.py` — stdlib only, no network:

    python -I myia_vllm/scripts/testing/test_qwen4_upstream_watch.py

Covered: the set comparison of `ids` / `numbers` (an other order is not a wake, an id added or
removed is, except one pushed out of a full `limit=N` window), the token source (GITHUB_TOKEN, then `gh auth token`, then anonymous), and the three
exit codes of a nominal pass over a fake reader.
"""
import contextlib
import importlib.util
import io
import json
import os
import pathlib
import subprocess
import tempfile
import unittest
from unittest import mock

HERE = pathlib.Path(__file__).resolve().parent


class Out(io.StringIO):
    """A stdout stand-in that tolerates main()'s `sys.stdout.reconfigure`."""

    def reconfigure(self, **kwargs):
        return None


def _load():
    spec = importlib.util.spec_from_file_location("qwen4_upstream_watch", HERE / "qwen4_upstream_watch.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class KeyChangeTests(unittest.TestCase):
    def setUp(self):
        self.w = _load()

    def test_ids_in_another_order_is_not_a_change(self):
        old, live = "a/b c/d e/f", "e/f a/b c/d"
        self.assertEqual(self.w.key_change("ids", live, old), (False, ""))

    def test_ids_added_and_removed(self):
        changed, line = self.w.key_change("ids", "a/b c/d e/f g/h", "a/b c/d e/f x/y z/z")
        self.assertTrue(changed)
        self.assertEqual(line, "+1 g/h -2 x/y z/z")

    def test_numbers_are_a_set_too(self):
        self.assertEqual(self.w.key_change("numbers", "3 1 2", "1 2 3"), (False, ""))
        self.assertEqual(self.w.key_change("numbers", "1 2 4", "1 2 3"), (True, "+1 4 -1 3"))

    def test_first_baseline_has_no_removed_ghost(self):
        # no baseline value: every live id is "added", none is read from the string "None"
        self.assertEqual(self.w.key_change("ids", "a b", None), (True, "+2 a b -0 "))

    def test_other_keys_stay_literal(self):
        self.assertEqual(self.w.key_change("[0].createdAt", "2026-12-21T10:00:00Z", "2026-12-21T10:00:00Z"),
                         (False, ""))
        self.assertEqual(self.w.key_change("state", "merged", "open"), (True, "open -> merged"))
        self.assertEqual(self.w.key_change("state", "open", None), (True, "None -> open"))


class TokenTests(unittest.TestCase):
    def setUp(self):
        self.w = _load()

    def test_env_token_wins_and_nothing_calls_gh(self):
        with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "from-env"}), \
                mock.patch.object(subprocess, "run") as run:
            self.assertEqual(self.w._token(), "from-env")
            run.assert_not_called()

    def test_gh_fallback_when_env_is_unset(self):
        done = subprocess.CompletedProcess(["gh", "auth", "token"], 0, stdout="from-gh\n", stderr="")
        with mock.patch.dict(os.environ, {}, clear=True), \
                mock.patch.object(subprocess, "run", return_value=done) as run, contextlib.redirect_stdout(Out()) as out:
            self.assertEqual(self.w._token(), "from-gh")
            self.assertEqual(run.call_count, 1)          # read once per process
            self.assertEqual(self.w._token(), "from-gh")
            self.assertEqual(run.call_count, 1)
            self.assertEqual(out.getvalue(), "")          # never printed

    def test_anonymous_when_gh_is_missing_or_not_logged_in(self):
        refused = subprocess.CompletedProcess(["gh", "auth", "token"], 1, stdout="", stderr="not logged in")
        for answer in (refused, FileNotFoundError("gh")):
            self.w._TOKEN = None
            with mock.patch.dict(os.environ, {}, clear=True), \
                    mock.patch.object(subprocess, "run", side_effect=answer if isinstance(answer, Exception) else None,
                                      return_value=None if isinstance(answer, Exception) else answer):
                self.assertIsNone(self.w._token())

    def test_hf_reads_stay_anonymous_even_with_a_token(self):
        sent = {}

        def fake_open(req, timeout=None):
            sent.update(req.headers)
            return contextlib.closing(io.StringIO("{}"))

        import urllib.request
        with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "from-env"}), \
                mock.patch.object(urllib.request, "urlopen", fake_open):
            self.w.get("https://huggingface.co/api/models/x")
            self.assertNotIn("Authorization", {k.title(): v for k, v in sent.items()})
            self.w.get("https://api.github.com/repos/a/b")
            self.assertEqual({k.title(): v for k, v in sent.items()}.get("Authorization"), "Bearer from-env")


class NominalPassTests(unittest.TestCase):
    """main() over a fake reader: exit 0 same, 1 wake, 2 read error."""

    def run_pass(self, docs, argv=(), url="models?x", skip=None):
        self.w = _load()
        art = {"id": "t", "url": url, "skip": skip, "keys": {"ids": "ids", "newest": "[0].createdAt"},
               "baseline": {"ids": "a/b c/d", "newest": "2026-12-21T10:00:00Z"}, "measured": "x"}
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "m.json")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                json.dump({"artefacts": [art]}, f)
            out = Out()
            with mock.patch.object(self.w, "get", side_effect=docs) as get, \
                    mock.patch("sys.argv", ["qwen4_upstream_watch.py", "--manifest", path, *argv]), \
                    contextlib.redirect_stdout(out):
                code = self.w.main()
        return code, out.getvalue(), get.call_count

    def test_same_and_other_order_exit_0(self):
        # two nominal passes: the baseline order, then the same ids in another order
        for doc in ([{"id": "a/b", "createdAt": "2026-12-21T10:00:00Z"},
                     {"id": "c/d", "createdAt": "2026-12-20T10:00:00Z"}],
                    [{"id": "c/d", "createdAt": "2026-12-21T10:00:00Z"},
                     {"id": "a/b", "createdAt": "2026-12-20T10:00:00Z"}]):
            code, out, calls = self.run_pass([doc])
            self.assertEqual((code, out.count("SAME"), "WAKE" in out, calls), (0, 1, False, 1))

    def test_new_id_exits_1_with_the_id_on_the_line(self):
        code, out, _ = self.run_pass([[{"id": "a/b", "createdAt": "2026-12-21T10:00:00Z"},
                                       {"id": "c/d", "createdAt": "2026-12-20T10:00:00Z"},
                                       {"id": "n/e", "createdAt": "2026-12-20T09:00:00Z"}]])
        self.assertEqual(code, 1)
        self.assertIn("WAKE t  ids: +1 n/e -0 ", out)

    def test_an_id_pushed_out_of_a_full_window_is_not_a_wake(self):
        # the window holds 2: a GGUF repo, hidden by `skip`, entered and pushed c/d out
        doc = [{"id": "z/GGUF", "createdAt": "2026-12-22T10:00:00Z"},
               {"id": "a/b", "createdAt": "2026-12-21T10:00:00Z"}]
        code, out, _ = self.run_pass([doc], url="models?x&limit=2", skip="GGUF")
        self.assertEqual((code, "WAKE" in out), (0, False))
        self.assertIn("SLID t  ids: +0  -1 c/d", out)

    def test_an_id_withdrawn_from_a_list_shorter_than_its_limit_is_a_wake(self):
        code, out, _ = self.run_pass([[{"id": "a/b", "createdAt": "2026-12-21T10:00:00Z"}]],
                                     url="models?x&limit=30")
        self.assertEqual(code, 1)
        self.assertIn("WAKE t  ids: +0  -1 c/d", out)

    def test_a_new_id_in_a_full_window_stays_a_wake(self):
        doc = [{"id": "n/e", "createdAt": "2026-12-22T10:00:00Z"},
               {"id": "a/b", "createdAt": "2026-12-21T10:00:00Z"}]
        code, out, _ = self.run_pass([doc], url="models?x&limit=2")
        self.assertEqual((code, "SLID" in out), (1, False))
        self.assertIn("WAKE t  ids: +1 n/e -1 c/d", out)

    def test_read_error_exits_2(self):
        code, out, _ = self.run_pass(OSError("timed out"))
        self.assertEqual(code, 2)
        self.assertIn("ERR  t", out)

    def test_write_baseline_freezes_a_set_change_not_an_order(self):
        self.w = _load()
        art = {"id": "t", "url": "models?x", "keys": {"ids": "ids"},
               "baseline": {"ids": "a/b c/d"}, "measured": "x"}
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "m.json")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                json.dump({"artefacts": [art]}, f)
            out = Out()
            with mock.patch.object(self.w, "get", return_value=[{"id": "c/d"}, {"id": "a/b"}]), \
                    mock.patch("sys.argv", ["w", "--manifest", path, "--write-baseline"]), \
                    contextlib.redirect_stdout(out):
                self.assertEqual(self.w.main(), 0)
            self.assertNotIn("FROZEN", out.getvalue())
            with open(path, encoding="utf-8") as f:
                self.assertEqual(json.load(f)["artefacts"][0]["baseline"]["ids"], "c/d a/b")
            with mock.patch.object(self.w, "get", return_value=[{"id": "c/d"}, {"id": "a/b"}, {"id": "n/e"}]), \
                    mock.patch("sys.argv", ["w", "--manifest", path, "--write-baseline"]), \
                    contextlib.redirect_stdout(Out()) as out:
                self.assertEqual(self.w.main(), 0)
            self.assertIn("FROZEN t  ids: +1 n/e -0", out.getvalue())


if __name__ == "__main__":
    unittest.main()
