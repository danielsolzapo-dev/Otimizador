import json
import os
import tempfile
import threading
import time
import unittest
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import patch
import winreg

from optimizer import core, studio, updater


class OptimizerTests(unittest.TestCase):
    def setUp(self):
        Path("build").mkdir(exist_ok=True)
        temp = tempfile.TemporaryDirectory(dir=Path("build").resolve())
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.folder = self.base / "files"
        self.folder.mkdir()
        self.start = patch.multiple(core, APP_DIR=self.base, STATE_PATH=self.base/"state.json",
                                    HISTORY_PATH=self.base/"activity.json")
        self.start.start()
        self.addCleanup(self.start.stop)
        self.env = patch.dict(os.environ, TEMP=str(self.folder))
        self.env.start()
        self.addCleanup(self.env.stop)
        self.values = {}

        def query(h, name):
            if (h, name) not in self.values:
                raise FileNotFoundError
            return self.values[h, name], winreg.REG_DWORD

        def write(h, name, reserved, kind, value):
            self.values[h, name] = value

        def delete(h, name):
            self.values.pop((h, name), None)

        registry = patch.multiple(winreg, OpenKey=lambda hive, path, *args: nullcontext(path),
                                  CreateKeyEx=lambda hive, path, *args: nullcontext(path),
                                  QueryValueEx=query, SetValueEx=write, DeleteValue=delete)
        registry.start()
        self.addCleanup(registry.stop)

    def test_all_roundtrip(self):
        for key, spec in core.TWEAKS.items():
            with self.subTest(key=key):
                path, name, _ = spec["values"][0]
                self.values[path, name] = 42
                original = self.values.copy()
                core.apply_tweak(key)
                core.apply_tweak(key)
                self.assertIn(key, core._state()["registry"])
                for path, name, target in spec["values"]:
                    self.assertEqual(self.values[path, name], target)
                core.restore_tweak(key)
                self.assertEqual(self.values, original)
                self.assertEqual(core.saved_changes(), [])

    def test_restore_absent(self):
        core.apply_tweak("game_mode")
        core.restore_all()
        self.assertFalse(self.values)

    def test_stale_review(self):
        rows = studio.preview()
        self.values[studio.EXPLORER, "HideFileExt"] = 1
        result = studio.apply_reviewed({"extensions": rows["extensions"]})
        self.assertIn("Ignorado", result[0])
        self.assertFalse(core.saved_changes())

    def test_batch_failure(self):
        rows = studio.preview()
        original = core.apply_tweak
        def partial(k):
            if k == "game_mode":
                raise OSError("simulado")
            return original(k)
        with patch.object(core, "apply_tweak", partial):
            result = studio.apply_reviewed({k: rows[k] for k in ("game_mode", "extensions")})
        self.assertIn("Falha", result[0])
        self.assertIn("Aplicado", result[1])

    def test_drift(self):
        core.apply_tweak("extensions")
        self.values[studio.EXPLORER, "HideFileExt"] = 1
        self.assertEqual(studio.preview()["extensions"][0], "Divergente")

    def test_already_set(self):
        self.values[studio.EXPLORER, "HideFileExt"] = 0
        self.assertEqual(studio.preview()["extensions"][0], "Já configurado")

    def test_bad_backup(self):
        core.STATE_PATH.write_text("{")
        with self.assertRaises(RuntimeError):
            core.apply_tweak("game_mode")
        self.assertEqual(core.STATE_PATH.read_text(), "{")
        self.assertFalse(self.values)

    def test_profile(self):
        p = self.base / "test.json"
        for keys in studio.GROUPS.values():
            keys = [k for k in keys if studio.supported(k)]
            studio.write_profile(p, keys)
            self.assertEqual(studio.read_profile(p), keys)

    def test_unknown(self):
        p = self.base / "test.json"
        for keys in [[], ["game_mode"] * 2, ["unknown"], [None], [{}], "bad"]:
            studio.write_profile(p, keys)
            with self.assertRaises(ValueError):
                studio.read_profile(p)
        for data in ["{}", "x"*17000, "null", '{"schema":2,"items":[]}']:
            p.write_text(data)
            with self.assertRaises(ValueError):
                studio.read_profile(p)

    def test_compatibility(self):
        with patch.object(studio.sys, "getwindowsversion") as w:
            w.return_value.build = 19045
            self.assertFalse(studio.supported("compact"))
            self.assertTrue(studio.supported("extensions"))

    def old(self, name="old.log", age=10):
        p = self.folder / name
        p.write_bytes(b"12345")
        stamp = time.time() - core.DAY_SECONDS*age
        os.utime(p, (stamp, stamp))
        return p

    def test_clean(self):
        p = self.old()
        new = self.old("new", 1)
        self.assertEqual(len(core.scan_temp_files(14)), 0)
        self.assertEqual(core.clean_temp_files(core.scan_temp_files()), (1, 5, []))
        self.assertTrue(new.exists())
        self.assertFalse(p.exists())

    def test_changed(self):
        p = self.old()
        items = core.scan_temp_files()
        p.write_bytes(b"changed")
        self.assertEqual(core.clean_temp_files(items)[0], 0)
        self.assertTrue(p.exists())

    def test_age_rechecked(self):
        self.old()
        self.assertEqual(core.clean_temp_files(core.scan_temp_files(), 30)[0], 0)

    def test_outside(self):
        p = self.old()
        rows = core.scan_temp_files()
        outside = self.base / "outside"
        p.rename(outside)
        rows[0]["path"] = str(outside)
        self.assertEqual(core.clean_temp_files(rows)[0], 0)
        self.assertTrue(outside.exists())

    def test_cancel(self):
        self.old()
        cancel = threading.Event()
        cancel.set()
        self.assertEqual(core.scan_temp_files(cancel=cancel), [])

    def test_group(self):
        self.assertEqual(studio.temp_group("a.LOG"), "Logs")
        self.assertEqual(studio.temp_group("unknown"), "Outros")

    def test_delta(self):
        rows = list(studio.comparison({"RAM (%)": 52}, {"RAM (%)": 49, "Data": "hoje"}))
        self.assertEqual(rows[0][-1], "-3 p.p.")
        self.assertEqual(rows[1][-1], "—")

    def test_version(self):
        self.assertGreater(updater._version_tuple("v0.2.0"), updater._version_tuple("v0.1.2"))

    def test_new_catalog(self):
        from optimizer import catalog
        extra = [k for pack in catalog.PACKS.values() for k in pack]
        self.assertEqual(len(set(extra)), 40)
        self.assertEqual(len(core.TWEAKS), 88)
        self.assertEqual(len(set(catalog.QUICK)), 12)
        self.assertEqual(len({tuple(core.TWEAKS[k]["values"][0][:2]) for k in extra}), 40)

    def test_click_roundtrip(self):
        from optimizer import boost
        core.apply_tweak("extensions")
        previous = self.values.copy()
        report = boost.run()
        self.assertEqual(len(report["items"]), 12)
        self.assertTrue(all(i["state"] == "Aplicado" for i in report["items"]))
        self.assertTrue(boost.latest_batch())
        self.assertEqual(len(boost.undo()), 12)
        self.assertEqual(self.values, previous)
        self.assertIsNone(boost.latest_batch())

    def test_click_repeat(self):
        from optimizer import boost
        boost.run()
        batch = boost.latest_batch()
        self.assertFalse(any(i["state"] == "Aplicado" for i in boost.run()["items"]))
        self.assertEqual(batch, boost.latest_batch())
        boost.undo()
        self.assertFalse(self.values)

    def test_click_preserve_manual(self):
        from optimizer import boost
        core.apply_tweak("game_mode")
        baseline = self.values.copy()
        boost.run()
        boost.undo()
        self.assertEqual(self.values, baseline)
        self.assertEqual(len(core.saved_changes()), 1)

    def test_click_preserve_external(self):
        from optimizer import boost
        boost.run()
        self.values[studio.EXPLORER, "TaskbarAnimations"] = 1
        self.assertTrue(any("Preservado" in item for item in boost.undo()))
        self.assertEqual(self.values[studio.EXPLORER, "TaskbarAnimations"], 1)
        self.assertEqual(len(core.saved_changes()), 1)

    def test_click_rollback(self):
        from optimizer import boost
        old = winreg.SetValueEx
        def write(h, name, *args):
            if name == "EnableTransparency":
                raise PermissionError("simulado")
            return old(h, name, *args)
        with patch.object(winreg, "SetValueEx", write):
            report = boost.run()
        self.assertTrue(report["status"].startswith("Falha"))
        self.assertFalse(self.values)
        self.assertFalse(core.saved_changes())

    def test_click_fails_closed(self):
        from optimizer import boost
        with patch.object(core, "_save_json", side_effect=OSError("sem espaço")):
            with self.assertRaises(OSError):
                boost.run()
        self.assertFalse(self.values)

    def test_preview_is_read_only(self):
        from optimizer import boost
        self.assertEqual(len(boost.preview()["items"]), 12)
        self.assertFalse(self.values)
        self.assertFalse(core.STATE_PATH.exists())

    def test_original_string(self):
        from optimizer import catalog
        self.values[catalog.DESK, "MenuShowDelay"] = "470"
        core.apply_tweak("menus")
        self.assertEqual(self.values[catalog.DESK, "MenuShowDelay"], "150")
        core.restore_tweak("menus")
        self.assertEqual(self.values[catalog.DESK, "MenuShowDelay"], "470")

    def test_maximum_isolated(self):
        from optimizer import boost
        boost.run()
        previous = self.values.copy()
        quick = boost.latest_batch()
        self.assertEqual(len(boost.run(maximum=True)["items"]), 25)
        self.assertNotEqual(quick, boost.latest_batch(True))
        self.assertEqual(quick, boost.latest_batch())
        self.assertEqual(len(boost.last()["items"]), 12)
        self.assertEqual(len(boost.last(True)["items"]), 25)
        boost.undo(maximum=True)
        self.assertEqual(self.values, previous)
        boost.undo()
        self.assertFalse(self.values)

    def test_maximum_first(self):
        from optimizer import boost
        boost.run(maximum=True)
        self.assertIsNone(boost.latest_batch())
        self.assertTrue(boost.latest_batch(True))
        boost.undo(maximum=True)
        self.assertFalse(self.values)
