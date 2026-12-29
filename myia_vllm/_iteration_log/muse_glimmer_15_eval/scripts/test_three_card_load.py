"""Unit tests of `three_card_load.py` — stdlib only, no GPU, no network.

    python -I myia_vllm/_iteration_log/muse_glimmer_15_eval/scripts/test_three_card_load.py
"""
import argparse
import contextlib
import importlib.util
import io
import pathlib
import unittest

HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("three_card_load", HERE / "three_card_load.py")
t = importlib.util.module_from_spec(spec)
spec.loader.exec_module(t)

# Real answer of 29 Dec 04:3xZ, GPU 1 lost: no row for it, its message goes to stderr.
TWO = """0, GPU-aaa, 00000000:01:00.0, 4, 8, 400.28, 480.00, 60, 99, 21792
2, GPU-ccc, 00000000:72:00.0, 4, 4, 404.10, 480.00, 58, 98, 20656
"""
THREE = TWO + "1, GPU-bbb, 00000000:02:00.0, 4, 8, 390.00, 480.00, 61, 97, 20900\n"
ALL = tuple(t.SLOTS)


def samples(n, ok=ALL, util=99, step=60):
    return [{"t": f"T{i}", "epoch": i * step, "ok": list(ok), "util": {b: util for b in ALL},
             "watts": {b: 400.0 for b in ALL}, "temp": {b: 60.0 for b in ALL}, "uuid": {}} for i in range(n)]


class Cards(unittest.TestCase):
    def test_a_lost_card_has_no_row(self):
        self.assertEqual(t.readable(t.parse_cards(TWO)), {"01:00.0", "72:00.0"})

    def test_three_cards_are_keyed_by_bus(self):
        cards = t.parse_cards(THREE)
        self.assertEqual(t.readable(cards), set(ALL))
        self.assertEqual(cards["02:00.0"]["uuid"], "GPU-bbb")

    def test_a_row_without_numbers_is_not_a_readable_card(self):
        row = "1, GPU-bbb, 00000000:02:00.0, [N/A], [N/A], [GPU is lost], [N/A], [N/A], [GPU is lost], [N/A]\n"
        self.assertEqual(t.readable(t.parse_cards(TWO + row)), {"01:00.0", "72:00.0"})


def held_mib(slot1, slot2, slot3):
    rows = zip((0, 1, 2), ("01", "02", "72"), (slot1, slot2, slot3))
    return t.parse_cards("".join(f"{i}, GPU-{b}, 00000000:{b}:00.0, 4, 8, 25.0, 480.00, 30, 0, {m}\n" for i, b, m in rows))


class FreeCard(unittest.TestCase):
    def test_the_second_engine_takes_the_card_prod_does_not_use(self):
        self.assertEqual(t.free_bus(held_mib(22318, 0, 21074)), "02:00.0")   # prod on slots 1 and 3 since 29 Dec
        self.assertEqual(t.free_bus(held_mib(21748, 20662, 78)), "72:00.0")  # prod on slots 1 and 2 before

    def test_no_choice_when_the_study_or_nobody_holds_the_cards(self):
        self.assertIsNone(t.free_bus(held_mib(22318, 20500, 21074)))
        self.assertIsNone(t.free_bus(held_mib(0, 0, 0)))
        self.assertIsNone(t.free_bus(t.parse_cards(TWO)))


class Verdict(unittest.TestCase):
    def test_held(self):
        self.assertEqual(t.verdict(samples(121), [], 120), (True, []))

    def test_corrected_pcie_errors_do_not_fail_the_test_but_are_reported(self):
        ev = [("2026-12-30T10:00:00Z", "Microsoft-Windows-WHEA-Logger", "17", "00:01.1 uncorrectable=0x0 corrected=0x1")]
        self.assertTrue(t.verdict(samples(121), ev, 120)[0])
        self.assertEqual(t.summary(samples(3), ev)["pcie_events"],
                         ["2026-12-30T10:00:00Z id 17 00:01.1 uncorrectable=0x0 corrected=0x1"])

    def test_the_signature_of_the_two_losses_fails(self):
        ev = [("2026-12-28T23:54:58Z", "Microsoft-Windows-WHEA-Logger", "17", "00:01.1 uncorrectable=0x4000 corrected=0x2001")]
        held, why = t.verdict(samples(121), ev, 120)
        self.assertFalse(held)
        self.assertIn("uncorrectable PCIe error(s), first 2026-12-28T23:54:58Z 00:01.1", why[0])

    def test_a_lost_card_names_its_slot_and_time(self):
        s = samples(50)
        s[-1]["ok"] = ["01:00.0", "72:00.0"]
        held, why = t.verdict(s, [], 120)
        self.assertFalse(held)
        self.assertIn("card lost at T49: slot 2 (02:00.0)", why[0])

    def test_an_idle_card_does_not_prove_anything(self):
        s = samples(121)
        for x in s[:30]:
            x["util"]["02:00.0"] = 0
        held, why = t.verdict(s, [], 120)
        self.assertFalse(held)
        self.assertIn("computed together in 75%", why[0])

    def test_a_driver_event_fails(self):
        held, why = t.verdict(samples(121), [("T", "nvlddmkm", "153", "GPUID:200")], 120)
        self.assertFalse(held)
        self.assertIn("driver event", why[0])

    def test_too_short_or_unread_log_is_not_a_success(self):
        self.assertFalse(t.verdict(samples(60), [], 120)[0])
        self.assertFalse(t.verdict(samples(121), None, 120)[0])
        self.assertFalse(t.verdict([], [], 120)[0])


class Start(unittest.TestCase):
    def run_start(self, rows, prod=True, study=()):
        t.read_cards, t.healthy = (lambda: (t.parse_cards(rows), "")), (lambda port: prod)
        t.study_pids = lambda: None if study is None else list(study)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = t.cmd_start(argparse.Namespace(apply=False))
        return rc, out.getvalue()

    def test_dry_run_names_the_free_card_by_uuid(self):
        rc, out = self.run_start(THREE.replace("20656", "78"))
        self.assertEqual(rc, 0)
        self.assertIn("DRY wsl.exe", out)
        self.assertIn("CUDA_DEVS=GPU-ccc CHECK_GPUS=GPU-ccc", out)
        self.assertIn(f"PORT={t.SPARE} ", out)
        self.assertRegex(out, r"bash /mnt/[a-z]/\S+/serve_muse_single_card_wsl\.sh")

    def test_refusals(self):
        self.assertEqual(self.run_start(TWO)[0], 1)                                     # a card is missing
        self.assertEqual(self.run_start(THREE)[0], 1)                                   # the free card is in use
        self.assertEqual(self.run_start(THREE.replace("20656", "78"), prod=False)[0], 1)  # prod is down

    def test_the_study_of_gpu_1_must_be_over(self):
        # Seen on 29 Dec 15:02Z: the study computes with 470 MiB on the card, so memory does not show it.
        rows = THREE.replace("20900", "470")
        self.assertEqual(self.run_start(rows)[0], 0)
        rc, out = self.run_start(rows, study=("64568",))
        self.assertEqual(rc, 1)
        self.assertIn("STOP", out)
        self.assertEqual(self.run_start(rows, study=None)[0], 1)   # unreadable is not « over »


if __name__ == "__main__":
    unittest.main()
