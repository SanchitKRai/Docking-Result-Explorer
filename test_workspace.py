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
