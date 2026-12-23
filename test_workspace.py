from unittest import TestCase,main
from unittest.mock import Mock
from tempfile import TemporaryDirectory
from pathlib import Path
from dre import Workspace
import csv

class Tests(TestCase):
    def setUp(self):
        d=TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.p=Path(d.name)
        self.f=self.p/'sample.pdb'
        self.f.write_text('END')
        self.c=Mock()
        self.c.get_unused_name.return_value='dre_item'
        self.c.get_names.return_value=['dre_item']
        self.c.get_view.return_value=list(range(18))
        self.w=Workspace(self.c)
        self.w.add(self.p)
    def test_visibility(self):
        self.w.visible('dre_item','off')
        self.c.disable.assert_called_once_with('dre_item')
        self.w.visible('dre_item','on')
        self.c.enable.assert_called_once_with('dre_item')
        with self.assertRaises(ValueError):
            self.w.visible('dre_item','unknown')

    def test_missing_object(self):
        self.c.get_names.return_value=[]
        with self.assertRaises(ValueError):
            self.w.visible('dre_item','on')

    def test_untrack(self):
        self.w.forget('dre_item')
        self.assertFalse(self.w.rows)
        self.c.delete.assert_not_called()
        self.assertTrue(self.f.exists())

    def test_filters(self):
        k = 'dre_item'
        for field,value in [('alias','Sample A'),('tags','demo, blue'),('collection','Group A'),('favorite','on')]:
            self.w.edit(k,field,value)
        self.assertTrue(self.w.matches(k,'name:sample group:Group fav:yes tag:BLUE format:pdb'))
        self.assertFalse(self.w.matches(k,'format:pdbqt'))
        self.assertFalse(self.w.matches(k,'fav:no'))

    def test_details(self):
        self.c.count_atoms.return_value=3
        self.c.get_chains.return_value=['A']
        self.assertEqual(self.w.metadata('dre_item'),dict(format='PDB',bytes=3,atoms=3,chains=1))

    def test_style_restore(self):
        self.w.edit('dre_item','favorite',True)
        self.w.edit('dre_item','collection','Demo')
        self.w.style('dre_item','representation','sticks')
        self.w.style('dre_item','color','cyan')
        self.w.save(self.p/'p.json')
        copy=Workspace(self.c)
        copy.restore(self.p/'p.json')
        self.assertEqual(copy.rows,self.w.rows)
        self.assertEqual(self.c.show_as.call_count,2)
        self.assertEqual(self.c.color.call_count,2)
        with self.assertRaises(ValueError):
            self.w.style('dre_item','color','invalid')

    def test_legacy(self):
        import json
        row={k:v for k,v in self.w.rows['dre_item'].items() if k in ['path','sha256']}
        row.update(note='old',view=list(range(18)))
        f=self.p/'legacy.json'
        f.write_text(json.dumps(dict(version=1,items=[row],history=[])))
        copy=Workspace(self.c)
        copy.restore(f)
        self.assertEqual(copy.rows['dre_item']['note'],'old')
        self.assertFalse(copy.rows['dre_item']['favorite'])
        copy.focus('dre_item')
        self.c.set_view.assert_called_once_with(row['view'])

    def display_ui(self):
        import runpy
        from unittest.mock import patch
        with patch.dict('sys.modules', {'pymol':Mock(), 'pymol.Qt':Mock()}):
            return runpy.run_path(str(Path(__file__).parent / 'dre' / 'ui.py'))

    def test_target_rules(self):
        targets = self.display_ui()['display_targets']
        self.assertEqual(targets([], ['a']), ['a'])
        self.assertEqual(targets([], ['a','b']), [])
        self.assertEqual(targets(['b'], ['a']), ['b'])

    def test_display_click_and_reopen(self):
        ui = self.display_ui()
        actions = {}
        menu = Mock()
        menu.addAction.side_effect = lambda name: actions.setdefault(name, Mock())
        def show(kind):
            actions.clear()
            ui['populate_display'](menu, self.w, kind, ['dre_item'], lambda f:f())
        for kind, values in ui['OPTIONS'].items():
            for choice in values:
                show(kind)
                actions[choice.title()].triggered.connect.call_args.args[0](True)
                method = self.c.show_as if kind == 'representation' else self.c.color
                method.assert_called_with(choice, 'dre_item')
                show(kind)
                for name, action in actions.items():
                    action.setChecked.assert_called_with(name.lower()==choice)
        self.assertEqual(self.w.rows['dre_item']['representation'], 'lines')
        self.assertEqual(self.c.refresh.call_count, 13)

    def test_rejected_style(self):
        self.w.style('dre_item','color','orange')
        self.c.color.return_value = -1
        with self.assertRaises(RuntimeError):
            self.w.style('dre_item','color','cyan')
        self.assertEqual(self.w.rows['dre_item']['color'],'orange')

    def prepare_pair(self):
        self.w.rows["other"] = dict(self.w.rows["dre_item"])
        self.c.get_names.side_effect = lambda kind, enabled_only=0: (
            ["dre_item", "background"] if enabled_only else ["dre_item", "other", "background"])
        self.c.get_setting_int.side_effect = lambda name, *args: {
            "grid_max": 5, "grid_mode": 0, "grid_slot": -1}[name]

    def test_easy_names(self):
        self.prepare_pair()
        self.w.rows["other"].update(path="water.pdb", alias="Demo")
        self.w.easy_compare("grid", "WATER", "sample.pdb")
        self.assertEqual(self.w.comparison["pair"], ("other","dre_item"))
        self.assertEqual(self.w.resolve("demo"), "other")

    def test_easy_checked(self):
        self.prepare_pair()
        self.c.get_names.side_effect = lambda *a, **kw: ["other","dre_item"]
        self.w.easy_compare("overlay")
        self.assertEqual(self.w.comparison["mode"], "overlay")

    def test_easy_ambiguous(self):
        self.prepare_pair()
        with self.assertRaises(ValueError):
            self.w.easy_compare("grid", "sample", "other")
        with self.assertRaises(ValueError):
            self.w.easy_compare("grid")
        self.c.set.assert_not_called()

    def test_grid_overlay_swap(self):
        self.prepare_pair()
        self.w.compare("dre_item", "other")
        self.c.disable.assert_called_with("background")
        self.c.set.assert_any_call("grid_mode", 1)
        self.w.compare("other", "dre_item")
        self.c.set.assert_any_call("grid_slot", 1, "other")
        self.w.compare("other", "dre_item", "overlay")
        self.c.set.assert_called_with("grid_mode", 0)
        self.c.zoom.assert_called_once()
        self.w.end_compare()
        self.c.set.assert_any_call("grid_slot", -1, "other")
        self.c.set.assert_any_call("grid_max", 5)
        self.c.enable.assert_any_call("background")
        self.c.disable.assert_called_with("other")
        self.c.set_view.assert_called_once_with(list(range(18)))
        self.assertIsNone(self.w.comparison)

    def test_invalid_pair_no_changes(self):
        self.prepare_pair()
        for other in ["dre_item", "missing", "background"]:
            with self.assertRaises(ValueError):
                self.w.compare("dre_item", other)
        self.c.set.assert_not_called()

    def test_comparison_rollback(self):
        self.prepare_pair()
        self.c.zoom.side_effect = RuntimeError("zoom failed")
        with self.assertRaises(RuntimeError):
            self.w.compare("dre_item", "other")
        self.assertIsNone(self.w.comparison)
        self.c.set_view.assert_called_once_with(list(range(18)))
        self.c.enable.assert_any_call("background")

    def test_end_with_missing_object(self):
        self.prepare_pair()
        self.w.compare("other","dre_item")
        self.c.get_names.side_effect = None
        self.c.get_names.return_value = ["dre_item"]
        self.c.set.reset_mock()
        self.w.end_compare()
        self.w.end_compare()
        self.assertEqual(self.c.set.call_count, 3)

    def test_duplicate(self):
        self.w.add(self.f)
        self.c.load.assert_called_once()
    def test_roundtrip(self):
        self.w.bookmark('dre_item')
        self.w.annotate('dre_item','hello')
        self.w.save(self.p/'p.json')
        copy=Workspace(self.c)
        copy.restore(self.p/'p.json')
        self.assertEqual(copy.rows,self.w.rows)
        copy.focus('dre_item')
        self.c.set_view.assert_called_once_with(list(range(18)))
    def test_change(self):
        self.w.save(self.p/'p.json')
        self.f.write_text('different')
        with self.assertRaises(ValueError):
            Workspace(self.c).restore(self.p/'p.json')
    def test_portable_move(self):
        from zipfile import ZipFile
        import json, hashlib
        self.w.annotate("dre_item", "checked note")
        self.w.rows["hidden"] = dict(self.w.rows["dre_item"], note="private text")
        self.w.pack(self.p, ["dre_item"])
        self.f.rename(self.p / "moved.pdb")
        dest = self.p / "other"
        with ZipFile(next(self.p.glob("*.zip"))) as z:
            self.assertIsNone(z.testzip())
            z.extractall(dest)
        raw = (dest / "project.json").read_text(encoding="utf8")
        self.assertNotIn("private text", raw)
        self.assertNotIn(str(self.p), str(json.loads(raw)))
        for line in (dest / "SHA256SUMS.txt").read_text().splitlines():
            sha, name = line.split("  ", 1)
            self.assertEqual(hashlib.sha256((dest/name).read_bytes()).hexdigest(),sha)
        restored = Workspace(self.c)
        restored.restore(dest / "project.json")
        self.assertEqual(restored.rows["dre_item"]["note"], "checked note")
        self.assertEqual(len(restored.rows),1)

    def test_portable_changed(self):
        self.f.write_text("changed")
        with self.assertRaises(ValueError):
            self.w.pack(self.p)
        self.assertFalse(list(self.p.glob("*.zip")))

    def test_portable_empty(self):
        with self.assertRaises(ValueError):
            self.w.pack(self.p, [])

    def test_portable_traversal(self):
        import json
        f = self.p / "project.json"
        f.write_text(json.dumps(dict(portable=True, version=1, items=[dict(path="../bad.pdb")])))
        with self.assertRaisesRegex(ValueError, "outside"):
            Workspace(self.c).restore(f)

    def test_reports(self):
        self.w.annotate('dre_item','=1+1<script>')
        self.w.report(self.p)
        self.assertIn('&lt;script&gt;',(self.p/'inventory.html').read_text())
        with (self.p/'inventory.csv').open(encoding='utf-8-sig') as f:
            self.assertEqual(list(csv.reader(f))[1][2],"'=1+1<script>")
        from openpyxl import load_workbook
        self.assertEqual(load_workbook(self.p/'inventory.xlsx').active['C2'].data_type,'s')
if __name__=='__main__':
    main()
