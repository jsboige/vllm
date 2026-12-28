# -*- coding: utf-8 -*-
"""Tests of mini_appoint_rerank.py (the mini as an appoint of a big model : which files to read first).
No network, no key, no model : the servers are replaced by canned answers. Standard library only.
    python -I myia_vllm/scripts/testing/test_mini_appoint_rerank.py"""
import importlib.util
import json
import math
import os
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("mini_appoint_rerank", HERE / "mini_appoint_rerank.py")
m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m)


def lp(p):
    return math.log(p)


def resp(top):
    """An OpenAI-shaped answer whose first token carries `top` [(token, probability), ...]."""
    return {"choices": [{"message": {"content": top[0][0]}, "logprobs": {"content": [
        {"token": top[0][0], "logprob": lp(top[0][1]), "top_logprobs": [
            {"token": t, "logprob": lp(p)} for t, p in top]}]}}], "usage": {"prompt_tokens": 300, "completion_tokens": 1}}


def text_resp(content, pt=1311, ct=15):
    return {"choices": [{"message": {"content": content}}], "usage": {"prompt_tokens": pt, "completion_tokens": ct}}


class YesNo(unittest.TestCase):
    def test_probabilities_of_both_words(self):
        py, pn = m.yes_no_from_response(resp([("no", 0.6), ("yes", 0.3), ("The", 0.1)]))
        self.assertAlmostEqual(py, 0.3, places=6)
        self.assertAlmostEqual(pn, 0.6, places=6)
        self.assertAlmostEqual(m.score_of(py, pn), 1 / 3, places=6)

    def test_case_marks_and_leading_space_are_folded(self):
        py, pn = m.yes_no_from_response(resp([("Yes", 0.2), (" yes", 0.1), ("No", 0.3), ("`no`", 0.05), ("the", 0.35)]))
        self.assertAlmostEqual(py, 0.3, places=6)
        self.assertAlmostEqual(pn, 0.35, places=6)

    def test_unreadable_answer_scores_nothing(self):
        self.assertEqual(m.yes_no_from_response({"choices": []}), (None, None))
        self.assertEqual(m.yes_no_from_response({"choices": [{"logprobs": None}]}), (None, None))
        self.assertEqual(m.yes_no_from_response(resp([("The", 0.9), ("This", 0.1)])), (0.0, 0.0))
        self.assertIsNone(m.score_of(None, None))
        self.assertIsNone(m.score_of(0.0, 0.0))

    def test_prompt_carries_the_excerpt_only_when_asked(self):
        cand = {"path": "a/b.py", "lines": [10, 40], "excerpt": "import os"}
        with_x = m.user_message("find the watchdog", cand, True)
        self.assertIn("path: a/b.py (lines 10-40)\nimport os", with_x)
        self.assertIn("Need: find the watchdog", with_x)
        self.assertEqual(m.user_message("find the watchdog", cand, False), "Need: find the watchdog\n\nResult:\npath: a/b.py")
        self.assertNotIn("import os", m.user_message("find the watchdog", {"path": "a/b.py"}, True))
        p = m.payload_for("find the watchdog", cand)
        self.assertEqual((p["max_tokens"], p["temperature"], p["top_logprobs"]), (1, 0, 10))
        self.assertEqual(p["chat_template_kwargs"], {"enable_thinking": False})
        self.assertNotIn("logit_bias", p)   # llama.cpp ignores it silently : not relied upon


class PointwiseOrder(unittest.TestCase):
    def test_score_descending_then_search_order(self):
        cands = [{"path": str(i)} for i in range(4)]
        self.assertEqual(m.order_by_score(cands, [0.2, 0.9, 0.9, 0.5]), [1, 2, 3, 0])

    def test_a_candidate_without_score_goes_last(self):
        cands = [{"path": str(i)} for i in range(3)]
        self.assertEqual(m.order_by_score(cands, [None, 0.1, None]), [1, 0, 2])

    def test_reciprocal_rank_fusion(self):
        # search : a b c ; mini : c a b  ->  a and c tie on fused score, a first (lower search rank)
        self.assertEqual(m.fuse_rrf([1, 2, 3], [2, 3, 1]), [0, 2, 1])
        self.assertEqual(m.fuse_rrf([1, 2], [None, None]), [0, 1])


class RerankWithFakeServer(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.answers = {}

        def fake_post(base, path, key, body, timeout=120):
            path_ = body["messages"][1]["content"].split("path: ")[1].split("\n")[0]
            self.calls.append((path_, body["max_tokens"], key))
            if path_ == "a/err.py":
                return 503, {"error": {"message": "busy"}}
            if path_ == "a/mute.py":
                return 200, resp([("The", 1.0)])
            return (200, resp([("yes", 0.9), ("no", 0.1)])) if path_ == "a/good.py" else (200, resp([("no", 0.8), ("yes", 0.2)]))

        self._saved, m._post = m._post, fake_post

    def tearDown(self):
        m._post = self._saved

    def test_order_tokens_and_errors(self):
        cands = [{"path": "a/bad.py", "score": 0.9}, {"path": "a/err.py", "score": 0.8},
                 {"path": "a/good.py", "score": 0.7}, {"path": "a/mute.py", "score": 0.6}]
        out = m.rerank("the need", cands, key="k", workers=2)
        self.assertEqual(out["order"], [2, 0, 1, 3])          # good, bad, then the two without a score in search order (error, unreadable)
        self.assertAlmostEqual(out["scores"][2], 0.9, places=6)
        self.assertIsNone(out["scores"][1])
        self.assertIsNone(out["scores"][3])
        self.assertEqual(out["errors"], 1)
        self.assertEqual(out["prompt_tokens"], 900)           # three answers of 300 prompt tokens
        self.assertEqual(len(self.calls), 4)
        self.assertTrue(all(c[1] == 1 for c in self.calls))   # one token per judgment
        self.assertEqual({c[2] for c in self.calls}, {"k"})

    def test_one_judgment(self):
        j = m.judge_one("the need", {"path": "a/good.py"}, key="k")
        self.assertAlmostEqual(j["score"], 0.9, places=6)
        self.assertEqual((j["http"], j["prompt_tokens"]), (200, 300))
        self.assertIsNone(m.judge_one("the need", {"path": "a/err.py"}, key="k")["score"])


class ListwisePick(unittest.TestCase):
    def setUp(self):
        self._saved, m._post = m._post, self.fake_post
        self.calls = []

    def tearDown(self):
        m._post = self._saved

    def fake_post(self, base, path, key, body, timeout=120):
        """Answers 'last file, 3, 1' : the number of numbered lines tells how many paths were sent."""
        self.calls.append((base, path, key, body["max_tokens"], body))
        user = body["messages"][1]["content"]
        block = user.split("\nFiles:\n")[1].split("\n\nAnswer with")[0]
        n = block.count("\n") + 1
        if key == "down":
            return 503, {"error": {"message": "busy"}}
        if key == "lazy":
            return 200, text_resp("1,2,3,4,5", pt=1311, ct=15)
        return 200, text_resp("%d, 3, 1" % n, pt=1311, ct=15)

    def test_numbers_of_the_answer(self):
        self.assertEqual(m.parse_numbers("3, 1, 60, 61, 3, 2", 60), [3, 1, 60, 2])
        self.assertEqual(m.parse_numbers("", 60), [])
        self.assertEqual(m.parse_numbers(None, 60), [])
        self.assertEqual(m.parse_numbers("The files are 7 and 8.", 60), [7, 8])

    def test_cited_first_then_search_order(self):
        self.assertEqual(m.order_with_pick(list(range(6)), [4, 1, 4, 99, 0]), [3, 0, 1, 2, 4, 5])
        self.assertEqual(m.order_with_pick(list(range(3)), []), [0, 1, 2])
        self.assertEqual(m.order_with_pick(list(range(3)), None), [0, 1, 2])

    def test_prompt_is_the_measured_one(self):
        paths = ["a/%d.py" % i for i in range(70)]
        p = m.listwise_payload("the need", paths)
        user = p["messages"][1]["content"]
        self.assertTrue(user.startswith("Need: the need\n\nFiles:\n1. a/0.py\n2. a/1.py\n"))
        self.assertTrue(user.endswith("Answer with the 5 numbers most likely to contain the answer, most likely first, "
                                      "comma-separated."))
        self.assertEqual((p["max_tokens"], p["temperature"]), (24, 0))
        self.assertEqual(p["chat_template_kwargs"], {"enable_thinking": False})
        self.assertNotIn("logprobs", p)                        # numbers are read as text, not as probabilities
        self.assertNotIn("logit_bias", p)
        self.assertEqual(p["messages"][0]["role"], "system")

    def test_one_call_and_what_it_reports(self):
        cands = [{"path": "a/%d.py" % i, "score": 0.9 - i / 100} for i in range(12)]
        res = m.pick("the need", cands, key="k", n=5)
        self.assertEqual(res["picked"], [12, 3, 1])
        self.assertEqual((res["http"], res["prompt_tokens"], res["completion_tokens"]), (200, 1311, 15))
        self.assertFalse(res["lazy"])
        self.assertEqual(len(self.calls), 1)                    # ONE call, whatever the number of files
        self.assertEqual(self.calls[0][1:4], ("/v1/chat/completions", "k", 24))

    def test_lazy_answer_is_flagged_and_changes_nothing(self):
        cands = [{"path": "a/%d.py" % i} for i in range(12)]
        res = m.pick("the need", cands, key="lazy")
        self.assertTrue(res["lazy"])
        self.assertEqual(m.order_with_pick(cands, res["picked"])[:5], [0, 1, 2, 3, 4])

    def test_mini_silent_keeps_the_search_order(self):
        cands = [{"path": "a/%d.py" % i} for i in range(12)]
        res = m.pick("the need", cands, key="down")
        self.assertEqual((res["http"], res["picked"], res["prompt_tokens"]), (503, [], None))
        self.assertEqual(m.order_with_pick(cands, res["picked"]), list(range(12)))

    def test_more_than_sixty_paths_are_cut(self):
        cands = [{"path": "a/%d.py" % i} for i in range(80)]
        m.pick("the need", cands, key="k")
        sent = self.calls[0][4]["messages"][1]["content"]
        self.assertIn("60. a/59.py", sent)
        self.assertNotIn("61. a/60.py", sent)


class DeepList(unittest.TestCase):
    def test_distinct_live_files_best_score_first(self):
        with tempfile.TemporaryDirectory() as d:
            root = os.path.join(d, "root")
            os.makedirs(os.path.join(root, "v1", "core"))
            for f in ("v1/core/a.py", "v1/core/b.py", "v1/c.py"):
                open(os.path.join(root, f), "w", encoding="utf-8").close()
            open(os.path.join(d, "outside.py"), "w", encoding="utf-8").close()   # exists, above the root
            pts = [{"payload": {"filePath": "v1\\core\\a.py", "startLine": 1}, "score": 0.70},
                   {"payload": {"filePath": "v1/core/b.py", "startLine": 1}, "score": 0.80},   # forward slashes too
                   {"payload": {"filePath": "v1/core/a.py", "startLine": 40}, "score": 0.75},  # same file : best score kept
                   {"payload": {"filePath": "v1/gone.py", "startLine": 1}, "score": 0.95},     # dead path : dropped
                   {"payload": {"filePath": "v1/c.py", "startLine": 1}, "score": 0.80},        # tie : search order
                   {"payload": {"filePath": "../outside.py"}, "score": 0.99},                  # escapes the root : dropped
                   {"payload": {"filePath": os.path.join(d, "outside.py")}, "score": 0.99},    # absolute : dropped
                   {"payload": {}, "score": 0.9}]
            self.assertEqual(m.deep_files(pts, root), [{"path": "v1/core/b.py", "score": 0.8}, {"path": "v1/c.py", "score": 0.8},
                                                       {"path": "v1/core/a.py", "score": 0.75}])
            self.assertEqual(m.deep_files(pts, root, top=2), [{"path": "v1/core/b.py", "score": 0.8}, {"path": "v1/c.py", "score": 0.8}])
            self.assertEqual(m.deep_files([], root), [])


class SearchWithFakeServices(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = self.tmp.name
        os.makedirs(os.path.join(d, "v1"))
        for i in range(5):
            open(os.path.join(d, "v1", "f%d.py" % i), "w", encoding="utf-8").close()
        self.key_file = os.path.join(d, "mini-key.txt")
        with open(self.key_file, "w", encoding="utf-8") as fh:
            fh.write("# the mini's key\nk\n")
        self.paths_file = os.path.join(d, "paths.txt")
        with open(self.paths_file, "w", encoding="utf-8") as fh:
            fh.write("\n".join("v1/f%d.py" % i for i in range(5)))
        self.points = [{"payload": {"filePath": "v1/f%d.py" % i}, "score": 0.9 - i / 10} for i in range(5)]
        self.calls = []

        def fake_post(base, path, key, body, timeout=120):
            self.calls.append(("mini", key))
            return 200, text_resp("4, 1", pt=900, ct=6)

        self.saved = (m._post, m._post_url)
        m._post = fake_post
        m._post_url = self.fake_url

    def tearDown(self):
        m._post, m._post_url = self.saved
        self.tmp.cleanup()

    def fake_url(self, url, headers, body, timeout=90):
        self.calls.append((url.rsplit("/", 2)[-2:], body.get("limit"), sorted(headers)))
        if url.endswith("/v1/embeddings"):
            return 200, {"data": [{"embedding": [0.1, 0.2]}]}
        return 200, {"result": {"points": self.points}}

    def test_deep_list_then_one_pick(self):
        out = m.search("the need", self.tmp.name, "ws-test", emb_key="e", qdrant_key="q", key="k")
        self.assertEqual([r["path"] for r in out["order"]], ["v1/f3.py", "v1/f0.py", "v1/f1.py", "v1/f2.py", "v1/f4.py"])
        self.assertEqual([r["rank"] for r in out["order"]], [1, 2, 3, 4, 5])
        self.assertEqual([r["search_rank"] for r in out["order"]], [4, 1, 2, 3, 5])
        self.assertEqual((out["segments"], out["live_files"]), (5, 5))
        self.assertEqual(out["mini"]["picked"], [4, 1])
        self.assertEqual((out["mini"]["prompt_tokens"], out["mini"]["http"]), (900, 200))
        self.assertEqual(len(self.calls), 3)                    # one embedding, one segment query, one mini call
        self.assertEqual(self.calls[0][0], ["v1", "embeddings"])
        self.assertEqual(self.calls[0][2], ["Authorization"])   # as passed ; the JSON content type is added by the poster
        self.assertEqual(self.calls[1][2], ["api-key"])         # as its service expects ; the JSON content type is added by the poster
        self.assertEqual(self.calls[1][1], 600)                # the deep read of the measured list

    def test_search_service_down_raises(self):
        m._post_url = lambda url, headers, body, timeout=90: (503, {})
        with self.assertRaises(m.ServiceError):
            m.search("the need", self.tmp.name, "ws-test", emb_key="e", qdrant_key="q", key="k")

    def test_a_malformed_200_is_a_service_error_not_a_traceback(self):
        import contextlib
        import io
        bad_emb = lambda url, headers, body, timeout=90: (200, {"data": []})
        m._post_url = bad_emb
        with self.assertRaisesRegex(m.ServiceError, "embeddings HTTP 200 with no vector"):
            m.search("the need", self.tmp.name, "ws-test", emb_key="e", qdrant_key="q", key="k")
        bad_qdrant = lambda url, headers, body, timeout=90: (200, {"data": [{"embedding": [0.1]}]}) if url.endswith("/v1/embeddings") \
            else (200, {"result": {}})
        m._post_url = bad_qdrant
        with self.assertRaisesRegex(m.ServiceError, "qdrant HTTP 200 with no points"):
            m.search("the need", self.tmp.name, "ws-test", emb_key="e", qdrant_key="q", key="k")
        env = os.path.join(self.tmp.name, "emb2.env")
        with open(env, "w", encoding="utf-8") as fh:
            fh.write("VLLM_API_KEY=e\nQDRANT_API_KEY=q\n")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = m.main(["search", "--need", "the need", "--root", self.tmp.name, "--collection", "ws-test", "--env-emb", env,
                         "--key-file", self.key_file])
        self.assertEqual(rc, 2)
        self.assertIn("search service unavailable", buf.getvalue())

    def test_no_live_file_no_mini_call(self):
        self.points = [{"payload": {"filePath": "v1/nowhere.py"}, "score": 0.9}]
        out = m.search("the need", self.tmp.name, "ws-test", emb_key="e", qdrant_key="q", key="k")
        self.assertEqual((out["order"], out["live_files"], out["mini"]["http"]), ([], 0, 0))
        self.assertFalse(any(c == ("mini", "k") for c in self.calls))

    def test_cli_pick_prints_the_order(self):
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = m.main(["pick", "--need", "the need", "--paths", self.paths_file, "--top", "2", "--key-file", self.key_file])
        self.assertEqual(rc, 0)
        lines = buf.getvalue().splitlines()
        self.assertEqual(lines[0], " 1  " + "v1/f3.py".ljust(62) + " search  4")
        self.assertEqual(lines[1], " 2  " + "v1/f0.py".ljust(62) + " search  1")
        self.assertTrue(lines[2].startswith("mini: HTTP 200, 900 prompt tokens, "))
        self.assertTrue(lines[2].endswith(" s, lazy=False"))
        self.assertEqual(self.calls, [("mini", "k")])           # the key came from the file, in process

    def test_cli_search_json(self):
        import contextlib
        import io
        env = os.path.join(self.tmp.name, "emb.env")
        with open(env, "w", encoding="utf-8") as fh:
            fh.write("VLLM_API_KEY=e\nQDRANT_API_KEY=q\n")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = m.main(["search", "--need", "the need", "--root", self.tmp.name, "--collection", "ws-test", "--env-emb", env,
                         "--key-file", self.key_file, "--json"])
        self.assertEqual(rc, 0)
        out = json.loads(buf.getvalue())
        self.assertEqual(out["mini"]["picked"], [4, 1])
        self.assertEqual(set(out), {"need", "segments", "live_files", "order", "mini"})   # no key, no header in the output
        for word in ("Bearer", "api-key", "VLLM_API_KEY", "QDRANT_API_KEY"):
            self.assertNotIn(word, buf.getvalue())
        self.assertEqual(out["order"][0]["path"], "v1/f3.py")


if __name__ == "__main__":
    unittest.main()
