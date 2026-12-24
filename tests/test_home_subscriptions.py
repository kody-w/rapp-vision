"""A channel added after somebody's first visit must appear for them; one they switched off must stay off."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

INDEX = (Path(__file__).resolve().parents[1] / "index.html").read_text(encoding="utf-8")


def block(start, end):
    i = INDEX.index(start)
    return INDEX[i:INDEX.index(end, i)]


@unittest.skipUnless(shutil.which("node"), "Node is required")
class HomeSubscriptions(unittest.TestCase):
    def visit(self, state, channels):
        code = (block("const OFFERED_BEFORE", "const newestFirst") + "\nsubscribeToNew(); console.log(JSON.stringify(state));")
        head = f"let saved=0; const save=()=>{{saved++}}; const state={json.dumps(state)}; const CHANNELS={json.dumps([{'id': c} for c in channels])};\n"
        return json.loads(subprocess.run(["node", "-e", head + code], capture_output=True, text=True, check=True).stdout)

    def test_first_visit_gets_everything(self):
        self.assertEqual(self.visit({"subs": None, "known": None}, ["a", "b"])["subs"], ["a", "b"])

    def test_a_returning_visitor_gets_a_channel_added_since(self):
        self.assertEqual(self.visit({"subs": ["a"], "known": ["a"]}, ["a", "new"])["subs"], ["a", "new"])

    def test_a_channel_switched_off_stays_off(self):
        self.assertEqual(self.visit({"subs": ["a"], "known": ["a", "off"]}, ["a", "off"])["subs"], ["a"])

    def test_a_browser_from_before_this_fix(self):
        got = self.visit({"subs": ["tiny-bureau"], "known": None}, ["tiny-bureau", "signal-garden", "rappter-plays-doublejump"])["subs"]
        self.assertEqual(got, ["tiny-bureau", "rappter-plays-doublejump"])

    def test_undated_videos_do_not_come_first(self):
        code = block("const newestFirst", "function rebuild()") + 'console.log([{id:1},{id:2,published:"2026-01-01"},{id:3,published:"2026-12-24"}].sort(newestFirst).map(v=>v.id).join())'
        self.assertEqual(subprocess.run(["node", "-e", code], capture_output=True, text=True, check=True).stdout.strip(), "3,2,1")


if __name__ == "__main__":
    unittest.main()
