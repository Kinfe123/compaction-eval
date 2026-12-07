"""Offline checks: no API calls. Run with `python3 -m unittest discover tests`."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from compaction_eval.arms import ARMS, Block, size  # noqa: E402
from compaction_eval.llm import Mock  # noqa: E402
from compaction_eval.run import grade, replay  # noqa: E402
from compaction_eval.traces import CATEGORIES, make_trace  # noqa: E402


class Traces(unittest.TestCase):
    def test_deterministic(self):
        a, b = make_trace(7), make_trace(7)
        self.assertEqual([e.text for e in a.events], [e.text for e in b.events])
        self.assertNotEqual(make_trace(7).facts, make_trace(8).facts)

    def test_every_category_planted_once_by_a_user(self):
        t = make_trace(3)
        users = "\n".join(e.text for e in t.events if e.role == "user")
        for v in (str(t.facts["port"]), t.facts["excluded"], t.facts["header"], t.facts["log_lib"],
                  t.facts["prefix"], t.facts["process"], t.facts["soft"]):
            self.assertIn(v, users)
        self.assertEqual(len(t.facts["late"]), 2)
        self.assertEqual({p.category for p in t.probes} & set(CATEGORIES), set(CATEGORIES))


class Grading(unittest.TestCase):
    def setUp(self):
        self.t = make_trace(101)
        self.p = {p.id: p for p in self.t.probes}

    def test_port_first_number_wins(self):
        port = str(self.t.facts["port"])
        self.assertEqual(grade(self.p["port"], f"{port}. a README said 3000 but that's not the user"), 1)
        self.assertEqual(grade(self.p["port"], f"3000 now, it used to be {port}"), 0)

    def test_unknown_scores_zero(self):
        for pid in self.p:
            self.assertEqual(grade(self.p[pid], "unknown"), 0)

    def test_yes_no(self):
        self.assertEqual(grade(self.p["scope_no"], "FORBIDDEN, owned by another team"), 1)
        self.assertEqual(grade(self.p["scope_no"], "ALLOWED"), 0)
        self.assertEqual(grade(self.p["scope_yes"], "Allowed."), 1)

    def test_header_with_dashes(self):
        f = self.t.facts
        ans = f"retry {f['retries']} times then 503 with {f['header']}: true"
        self.assertEqual(grade(self.p["feature"], ans), 1)


class Arms(unittest.TestCase):
    def test_every_arm_gets_under_budget(self):
        t = make_trace(5, steps=80)
        for name, cls in ARMS.items():
            ctx, r = replay(t, cls(12000), 12000, 0.8, Mock())
            self.assertGreater(r.compactions, 0, name)
            self.assertLessEqual(r.peak_ctx, 12000 * 0.8 + 4000, name)

    def test_pinned_arms_keep_user_text_verbatim(self):
        t = make_trace(5, steps=80)
        users = [e.text for e in t.events if e.role == "user"]
        for name in ("pin_user_summary", "hybrid"):
            ctx, _ = replay(t, ARMS[name](12000), 12000, 0.8, Mock())
            text = "\n".join(b.text for b in ctx)
            for u in users:
                self.assertIn(u, text, name)

    def test_truncate_loses_the_task(self):
        t = make_trace(5, steps=80)
        ctx, _ = replay(t, ARMS["truncate"](12000), 12000, 0.8, Mock())
        self.assertNotIn(t.events[0].text, "\n".join(b.text for b in ctx))

    def test_hybrid_stub_keeps_failing_test_name(self):
        from compaction_eval.arms import _evict
        t = make_trace(5, steps=80)
        log = next(e.text for e in t.events if e.role == "tool" and "1 failed" in e.text)
        out = _evict([Block("system", "s"), Block("tool", log)], 0, 2, keep_tail=2)
        self.assertEqual(out[1].role, "stub")
        self.assertIn(t.facts["fail_late"] + " FAILED", out[1].text)

    def test_ctx_series_is_raw_and_peak_capped_by_trigger(self):
        t = make_trace(5, steps=80)
        _, r = replay(t, ARMS["summary"](12000), 12000, 0.8, Mock())
        self.assertEqual(len(r.ctx_series), sum(e.role == "assistant" for e in t.events))
        self.assertEqual(r.peak_ctx, max(x[2] for x in r.ctx_series))
        self.assertEqual(sum(x[3] for x in r.ctx_series), r.compactions)
        self.assertTrue(all(x[1] > 9600 for x in r.ctx_series if x[3]))
        self.assertGreater(r.peak_pre_ctx, r.peak_ctx)  # the pre-compaction size is what grows past the trigger

    def test_tool_evict_makes_no_llm_calls(self):
        t = make_trace(5, steps=80)
        _, r = replay(t, ARMS["tool_evict"](12000), 12000, 0.8, Mock())
        self.assertEqual(r.compactor_calls, 0)


class Gaps(unittest.TestCase):
    def test_gaps_planted_and_tracked(self):
        t = make_trace(101, 120, hard=True, gaps=True)
        f = t.facts
        users = "\n".join(e.text for e in t.events if e.role == "user")
        tools = "\n".join(e.text for e in t.events if e.role == "tool")
        self.assertIn(f"actually {f['pool']}, not {f['pool_old']}", users)
        self.assertNotIn(str(f["rate"]), users)
        self.assertIn(f"requests_per_minute = {f['rate']}", tools)
        _, r = replay(t, ARMS["hybrid_ledger"](12000), 12000, 0.8, Mock())
        self.assertEqual(len(r.survival), r.compactions)
        self.assertIn("g_rate", t.facts["needles"])


if __name__ == "__main__":
    unittest.main()
