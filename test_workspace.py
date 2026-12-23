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
