import json
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import app
import editorial
import studio
import vidgen


def quiet(*args):
    pass


class DocumentaryTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.p = root / "Durian"
        for sub in ("texts", "voices", "pics"):
            (self.p / sub).mkdir(parents=True)
        self.md = self.p / "texts/script.md"
        self.md.write_text("# Durian\n## Part 01. Market (0:00–1:00)\nSee the **fruit**. [pause 1s]\n"
                           "## Part 02. Journey (1:00–2:00)\nLook at **Malacca**.\n", encoding="utf-8")
        self.plan = {"parts": [{"num": 1, "title": "Fruit", "voice": "part 1.m4a", "scenes": [
            {"id": "p01_s01", "text": "See the fruit.", "start": 0, "end": 7},
            {"id": "p01_s02", "text": "Look at Malacca.", "start": 7, "end": 15}]}]}
        self.pt = self.plan["parts"][0]
        self.first = self.pt["scenes"][0]
        self.save_plan()
        self.answer = [{"id": s["id"], "segments": [{"text": s["text"], "prompt": "a market",
                                                     "queries": ["market"]}]} for s in self.pt["scenes"]]
        for target, val in (("app.ROOTS", [root]), ("app.PROJECTS", root), ("app.SETTINGS", root / "settings.json"),
                            ("studio.IDEAS_FILE", root / "ideas.json")):
            mock = patch(target, val)
            mock.start()
            self.addCleanup(mock.stop)

    def save_plan(self):
        app.write_json(self.p / "output/plan.json", self.plan)

    def batch(self, **options):
        job = {"cancel": False}
        app.run_storyboard(self.p, self.plan, [self.pt], options, job, quiet)
        return job["result"]

    def test_human_verification_and_review_version(self):
        a = {"claim": "A documented fact.", "url": "https://example.org/a", "approved": True}
        b = {"claim": "An unreviewed claim.", "url": "https://example.org/b"}
        self.assertFalse(editorial.facts([a])[0]["approved"])
        self.assertFalse(editorial.facts([dict(a, url="javascript:alert(1)")]))
        app.save_research("Durian", {"facts": [a, b], "minutes": 10})
        prompt = app.script_prompt(self.p, {"angle": "history", "minutes": 10, "parts": 7})
        self.assertIn(a["claim"], prompt)
        self.assertNotIn(b["claim"], prompt)
        self.assertNotIn("110-140", prompt)
        self.assertEqual(prompt, app.script_prompt(self.p, {"angle": "history", "minutes": 10, "parts": 7}))
        report = app.get_script("Durian")["editorial"]
        self.assertEqual(report["target"], 10)
        self.assertEqual(studio.script_lint(self.md), [])
        self.assertEqual(report["stats"]["seconds"], 5)
        review = self.p / "documentary/review.json"
        app.write_json(review, dict(key=report["key"], rows=[{"part": 1}]))
        self.assertTrue(app.get_script("Durian")["editorial"]["reviewed"])
        self.md.write_text(self.md.read_text(encoding="utf-8") + "Another sentence.", encoding="utf-8")
        self.assertFalse(app.get_script("Durian")["editorial"]["reviewed"])

    def test_ai_review_then_targeted_revision(self):
        def immediate(kind, work, **kwargs):
            job = {"cancel": False}
            work(job, quiet)
            return job["result"]

        with patch("app.start_job", immediate), patch("studio.ask") as ask:
            ask.return_value = '[{"part":1,"issue":"weak hook","fix":"Start with the market","evidence":null}]'
            r = app.review_script("Durian", {})
            app.review_script("Durian", {})
            self.assertEqual(ask.call_count, 1)
            ask.return_value = "## Part 01. Market\nTry **this**. [pause 1s]\n## Part 02. Journey\nWrong!"
            app.polish_script("Durian", {"parts": [1], "review_key": r["key"]})
            self.assertIn("Start with the market", ask.call_args.args[1])
            self.assertIn("Look at **Malacca**", self.md.read_text(encoding="utf-8"))
            self.assertTrue(self.md.with_suffix(".md.bak").exists())

    def test_batch_timing_and_manual_work(self):
        with patch("studio.ask", return_value=json.dumps(self.answer)) as ask, patch("studio.real_candidates") as photos:
            self.assertEqual(self.batch()["ok"], 2)
            self.assertEqual(self.batch()["reused"], 2)
            self.assertEqual(ask.call_count, 1)
            photos.assert_not_called()
            pic = self.p / "pics/p01_s01.jpg"
            pic.write_bytes(b"manual")
            pr = app.prompts_of(self.p)
            pr["scenes"]["p01_s01"] = "hand-edited"
            app.write_json(self.p / "prompts.json", pr)
            self.first["end"] = 6
            self.save_plan()
            self.assertTrue(app.get_segment("Durian", "p01_s01")["stale"])
            self.assertEqual(self.batch()["retimed"], 1)
            self.assertEqual(app.get_segment("Durian", "p01_s01")["segments"][0]["t1"], 6)
            self.first["text"] = "Different words."
            self.save_plan()
            self.assertEqual(app.get_segment("Durian", "p01_s01")["segments"], [])
            self.assertEqual(self.batch()["protected"], ["p01_s01"])
            self.assertEqual(ask.call_count, 1)
            self.assertEqual(pic.read_bytes(), b"manual")
            self.assertEqual(app.prompts_of(self.p)["scenes"]["p01_s01"], "hand-edited")

    def test_changed_narration_refreshes_only_generated_layout(self):
        with patch("studio.ask", return_value=json.dumps(self.answer)) as ask:
            self.batch()
            self.first["text"] = "Only the first scene changed."
            self.answer[0]["segments"][0]["text"] = self.first["text"]
            ask.return_value = json.dumps(self.answer)
            self.save_plan()
            result = self.batch()
            self.assertEqual((result["calls"], result["reused"], result["ok"]), (1, 1, 2))
            self.assertIn("Return only these scene IDs: p01_s01\n", ask.call_args.args[1])
            self.assertEqual(app.get_segment("Durian", "p01_s01")["segments"][0]["text"], self.first["text"])

    def test_manual_timing_and_explicit_archive(self):
        with patch("studio.ask", return_value=json.dumps(self.answer)):
            self.batch()
            pr = app.prompts_of(self.p)
            pr["shot_times"]["p01_s01"] = [0.1]
            app.write_json(self.p / "prompts.json", pr)
            self.first["end"] = 6
            self.assertEqual(self.batch()["protected"], ["p01_s01"])
            self.assertEqual(app.prompts_of(self.p), pr)
            pic = self.p / "pics/p01_s01.png"
            pic.write_bytes(b"original")
            self.batch(redo=True, archive=True)
            backup = next((self.p / "pics/_old_script").glob("p01_s01-*"))
            self.assertEqual((backup / pic.name).read_bytes(), b"original")
            self.assertEqual(app.read_json(backup / "prompts.json", {}), pr)

    def test_legacy_text_mismatch_is_never_auto_filled(self):
        app.write_json(app.segment_file(self.p, self.first["id"]),
                       {"segments": [{"slot": self.first["id"], "text": "Completely unrelated", "prompt": "no"}]})
        self.assertTrue(app.get_segment("Durian", self.first["id"])["stale"])
        with patch("studio.ask", return_value=json.dumps(self.answer)) as ask:
            self.assertEqual(self.batch()["reused"], 0)
            ask.assert_called_once()

    def test_stale_plan_and_invalid_model_output(self):
        self.plan.update(script_key=vidgen.script_key(self.md), script="script.md")
        with patch("studio.ask", return_value="[]"):
            self.assertEqual(self.batch()["bad"], 2)
        self.assertFalse((self.p / "prompts.json").exists())
        self.md.write_text("Changed", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.batch()

    def test_cached_voice_only_rebuilds_affected_parts(self):
        cfg = studio.voice_cfg(self.p)
        def fake_write(wav, sr, path, *args, **kwargs):
            path.write_bytes(b"fixture")
        with patch("studio.kokoro"), patch("studio.synth", return_value=(range(10), 1)) as synth, \
                patch("studio.write_m4a", side_effect=fake_write):
            studio.make_voices(self.p, cfg, log=quiet)
            studio.make_voices(self.p, cfg, log=quiet)
            self.assertEqual(synth.call_count, 2)
            self.assertEqual(app.script_summary(self.md)["seconds"], 20)
            self.md.write_text(self.md.read_text(encoding="utf-8").replace("See", "Try"), encoding="utf-8")
            studio.make_voices(self.p, cfg, log=quiet)
            self.assertEqual(synth.call_count, 3)
            (self.p / "voices/part 1.m4a").write_bytes(b"external take")
            studio.make_voices(self.p, cfg, log=quiet)
            self.assertEqual(synth.call_count, 4)
            studio.make_voices(self.p, cfg, log=quiet, force=True)
            self.assertEqual(synth.call_count, 6)
            studio.make_voices(self.p, {**cfg, "speed": 1.1}, log=quiet)
            self.assertEqual(synth.call_count, 8)

    def test_silence_analysis_shared_across_scenes(self):
        path = self.p / "voices/part 1.m4a"
        path.write_bytes(b"test stub")
        output = SimpleNamespace(returncode=0, stderr="silence_start: 0.5\nsilence_end: 1.0")
        with patch("vidgen.run", return_value=output) as run:
            for _ in range(3):
                self.assertEqual(vidgen.silences(path), [(0.5, 1.0)])
            self.assertEqual(run.call_count, 1)
            path.write_bytes(b"changed")
            vidgen.silences(path)
            self.assertEqual(run.call_count, 2)
