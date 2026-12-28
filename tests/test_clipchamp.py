"""Exercise Clipchamp planning and publishing with byte fixtures, no browser or audio."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import app
import clipchamp as cc


class ClipchampTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.p = self.root / "Durian"
        self.md = self.p / "texts/script.md"
        self.md.parent.mkdir(parents=True)
        self.script("One.", "Two.", "Three.")
        self.calls = []
        self.mixes = []
        self.fail = None
        for target, replacement in [
            ("app.ROOTS", [self.root]), ("app.PROJECTS", self.root), ("app.SETTINGS", self.root / "settings.json"),
            ("clipchamp._node", self.node), ("clipchamp.finish", self.finish)
        ]:
            mock = patch(target, replacement)
            mock.start()
            self.addCleanup(mock.stop)

    def script(self, *parts):
        self.md.write_text("\n".join(f"## Part {n:02}. Fruit\n{t}" for n, t in enumerate(parts, 1)), encoding="utf-8")

    def node(self, args, log, cancel, on_line, keys):
        txt, raw = [Path(args[args.index(flag) + 1]) for flag in ("--texts", "--out")]
        nums = sorted(int(f.stem.split()[1]) for f in txt.glob("part *.txt"))
        self.calls.append(nums)
        for n in nums:
            if n == self.fail:
                raise RuntimeError("cancelled")
            (raw / f"part {n}.mp3").write_bytes(b"stub " + (txt / f"part {n}.txt").read_bytes())
            on_line(f"done part {n}")

    def finish(self, stage, log, force, parts):
        n = parts[0]
        self.mixes.append(n)
        _, raw, take = cc._files(stage, n)
        take.write_bytes(b"final " + raw.read_bytes())
        return [take.name]

    def update(self, **options):
        return cc.run(self.p, log=lambda *a: None, **options)

    def test_voice_catalog_and_failed_sync(self):
        cache = self.root / "data" / "clipchamp-voices.json"
        rows = ["Andrew Multilingual", "Andrew", "andrew", "  Rémy   Multilingue ", ""]

        def read(args, log, cancel, on_line, keys):
            self.assertEqual(args, ["--list-voices-json"])
            on_line("browser ready")
            on_line("VIDGEN_VOICES=" + json.dumps({"language": "English", "voices": rows}))

        with patch.object(cc, "CATALOG", cache), patch.object(cc, "_node", read):
            bundled = app.clipchamp_info()
            self.assertFalse(bundled["synced"])
            self.assertIn("Andrew", bundled["voices"])
            self.assertIn(cc.DEFAULT_VOICE, bundled["voices"])
            catalog = cc.sync_voices(print, lambda: False, {})
            self.assertEqual(catalog["voices"], ["Andrew", "Andrew Multilingual", "Rémy Multilingue"])
            self.assertEqual(app.clipchamp_info(), catalog)
            rows[:] = ["Adam Multilingual"]
            with self.assertRaises(ValueError):
                cc.sync_voices(print, lambda: False, {})
            self.assertEqual(app.clipchamp_info(), catalog)
            cache.write_text("{", encoding="utf-8")
            self.assertEqual(app.clipchamp_info(), bundled)

    def test_sync_cannot_interrupt_a_take(self):
        with patch.object(app, "JOBS", {"1": {"kind": "clipchamp", "status": "running"}}):
            with self.assertRaises(app.HTTPException) as error:
                app.clipchamp_refresh()
            self.assertEqual(error.exception.status_code, 409)

    def test_sparse_updates_and_voice_changes(self):
        self.update()
        self.assertEqual(self.update(), [])
        self.script("Hello.", "Two.", "New ending.")
        self.update()
        self.assertEqual(self.calls, [[1, 2, 3], [1, 3]])
        self.update(voice="Samuel", parts=(2, 2))
        self.update(voice="Samuel", parts=(2, 2), pace=.95)
        self.update(voice="Samuel", parts=(2, 2), pace=.95, force=True)
        self.assertEqual(self.calls[2:], [[2], [2], [2]])
        self.assertEqual(self.update(parts=(1, 1)), [])

    def test_mix_only_and_missing_output(self):
        self.update()
        (self.p / "voice.json").write_text('{"loudness":-14}', encoding="utf-8")
        self.update()
        cc._files(self.p, 2)[2].unlink()
        self.update()
        self.assertEqual(self.calls, [[1, 2, 3]])
        self.assertEqual(self.mixes, [1, 2, 3, 1, 2, 3, 2])

    def test_manual_text_conflict_and_archive(self):
        self.update()
        text, _, take = cc._files(self.p, 2)
        text.write_text("Two!", encoding="utf-8")
        self.update()
        self.assertEqual(self.calls[-1], [2])
        self.assertEqual(text.read_text(encoding="utf-8"), "Two!")
        self.script("One.", "Changed.", "Three.")
        before = take.read_bytes()
        with self.assertRaises(ValueError):
            self.update()
        self.assertEqual(before, take.read_bytes())
        self.update(parts=(2, 2), force=True)
        archives = (self.p / cc.DIR / "_old").glob("*/part 2.txt")
        self.assertTrue(any(path.read_text(encoding="utf-8") == "Two!" for path in archives))
        self.assertEqual(text.read_text(encoding="utf-8").strip(), "Changed.")

    def test_modified_take_is_protected(self):
        self.update()
        take = cc._files(self.p, 1)[2]
        take.write_bytes(b"custom")
        with self.assertRaises(ValueError):
            self.update()
        self.assertEqual(take.read_bytes(), b"custom")

    def test_failure_keeps_previous_takes_and_resumes(self):
        self.update()
        previous = cc._files(self.p, 3)[2].read_bytes()
        self.script("One!", "Two.", "Three!")
        self.fail = 3
        with self.assertRaisesRegex(RuntimeError, "cancelled"):
            self.update()
        self.assertEqual(cc._files(self.p, 3)[2].read_bytes(), previous)
        with self.assertRaises(app.HTTPException) as e:
            app.apply_agent_voices("Durian", "clipchamp", {})
        self.assertEqual(e.exception.status_code, 409)
        self.fail = None
        self.update()
        self.assertEqual(self.calls[-1], [3])

    def test_polish_json_and_cache(self):
        answer = json.dumps({"parts": {"1": "One!", "2": "Different words!", "3": "Three?"}})
        with patch("studio.ask", return_value=answer) as ask:
            self.update(site="chatgpt")
            self.assertEqual(cc._text(cc._files(self.p, 1)[0]), "One!")
            self.assertEqual(cc._text(cc._files(self.p, 2)[0]), "Two.")
            self.update(site="chatgpt", parts=(1, 1))
            ask.assert_called_once()

    def test_legacy_text_and_deleted_part(self):
        txt, _, take = cc._files(self.p, 1)
        txt.parent.mkdir(parents=True)
        txt.write_text("One!", encoding="utf-8")
        take.write_bytes(b"legacy")
        self.update()
        self.assertTrue(list((take.parent / "_old").glob("*/part 1.m4a")))
        self.assertEqual(cc._text(txt), "One!")
        self.script("One.", "Two.")
        self.update()
        with patch("vidgen.cmd_plan"):
            result = app.apply_agent_voices("Durian", "clipchamp", {})
        self.assertEqual(result["parts"], [1, 2])
        self.assertFalse((self.p / "voices/part 3.m4a").exists())
