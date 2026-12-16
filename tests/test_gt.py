import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
import tempfile
from optimizer import gttools as gt, desktop, media, studio, core


class GTTests(TestCase):
    def test_app_ids(self):
        self.assertEqual(len(gt.catalog()), 363)
        with patch.object(gt, 'manager', return_value="manager.exe"):
            for k, item in gt.catalog().items():
                for engine in ("winget","choco"):
                    if item[engine]:
                        for op in ("install","uninstall","upgrade"):
                            cmd=gt.command(engine, op, k)
                            self.assertIn(item[engine], cmd)
                            self.assertNotIn("", cmd)

    def test_reject_unknown(self):
        with patch.object(gt,'execute') as execute:
            for keys in [[], ["7zip"]*2, ["anything.exe"], ["7zip", ";echo"]]:
                with self.assertRaises((KeyError, ValueError)):
                    gt.packages({"op":"install", "engine":"winget", "keys":keys})
            execute.assert_not_called()

    def test_silent_preview(self):
        with patch.object(gt, "execute") as run, patch.object(gt.os,"startfile") as launch:
            data = desktop.Desktop().request("suite")["result"]
            self.assertEqual(len(data["apps"]), 363)
            self.assertIn("MIT License",data["license"])
            run.assert_not_called()
            launch.assert_not_called()

    def test_batch(self):
        with patch.object(gt,"manager",return_value="winget.exe"), patch.object(gt,"execute",side_effect=[(0,"ok"),(1,"test")]), patch.object(core,"_record"):
            results=gt.packages({"keys":["7zip","firefox"],"op":"install","engine":"winget"})
            self.assertEqual(results[0][1],"Concluído")
            self.assertIn("test",results[1][1])

    def test_fixed_operations(self):
        with patch.object(gt,'execute') as execute,patch.object(gt.os,'startfile') as launch:
            with self.assertRaises(KeyError):
                gt.admin('unknown')
            with self.assertRaises(KeyError):
                gt.open_panel('unknown')
            execute.assert_not_called()
            launch.assert_not_called()

    def test_profile_catalog(self):
        self.assertEqual(len([k for k in core.TWEAKS if k.startswith("gt_")]),36)
        for group, items in studio.GROUPS.items():
            self.assertTrue(all(k in core.TWEAKS for k in items),group)

    def test_no_unsafe_power_remove(self):
        with patch.object(core,'_load_json',return_value={}),patch.object(core,'power_plans',return_value=([],None)),patch.object(core,'_run_powercfg') as run:
            with self.assertRaises(ValueError):
                gt.ultimate(True)
            run.assert_not_called()

    def test_media(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"in"
            root.mkdir()
            with self.assertRaises(ValueError):
                media.validate_source(root)
            for name in ["setup.exe","sources/boot.wim","boot/etfsboot.com","efi/microsoft/boot/efisys.bin","sources/install.esd"]:
                f=root/name
                f.parent.mkdir(exist_ok=True, parents=True)
                f.write_bytes(b"fixture")
            self.assertEqual(media.validate_source(root).suffix,".esd")
            out=Path(tmp)/"out"
            self.assertEqual(media.copy_new(root,out),5)
            self.assertEqual(media.file_hash(root/"setup.exe"),media.file_hash(out/"setup.exe"))
            with self.assertRaises(ValueError):
                media.copy_new(root,out)
            with self.assertRaises(ValueError):
                media.copy_new(root,root/"inside")

    def test_system_data(self):
        d=json.loads((gt.DATA/"system.json").read_text())
        self.assertEqual(len(d["services"]),275)
        self.assertEqual(len(d["tasks"]),13)
