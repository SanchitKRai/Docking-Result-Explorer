"""Docking Results Explorer | Sanchit Kumar Rai | 0.1"""
import csv
import json
import hashlib
from pathlib import Path
from datetime import datetime, timezone
from html import escape

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

class Workspace:
    def __init__(self, cmd):
        self.cmd = cmd
        self.rows = {}
        self.history = []

    def record(self, action, value):
        self.history.append([datetime.now(timezone.utc).isoformat(), action, value])

    def add(self, path):
        p = Path(path).expanduser().resolve(strict=True)
        files = sorted(p.iterdir()) if p.is_dir() else [p]
        files = [f for f in files if f.is_file() and f.suffix.lower() in ('.pdb','.cif','.sdf','.mol2','.pdbqt')]
        if not files:
            raise ValueError('No supported structures found')
        for f in files:
            if any(r['path']==str(f) for r in self.rows.values()):
                continue
            key = self.cmd.get_unused_name('dre_item')
            sha = digest(f)
            self.cmd.load(str(f), key, format=f.suffix[1:].lower())
            if key not in self.cmd.get_names('objects'):
                raise ValueError('Load failed for '+str(f))
            self.rows[key] = dict(path=str(f), sha256=sha, note='', view=None)
            self.record('import', str(f))
            print(key, f.name)

    def focus(self, key):
        row = self.rows[key]
        if key not in self.cmd.get_names('objects'):
            raise ValueError('Object missing from PyMOL')
        for name in self.rows:
            if name in self.cmd.get_names('objects'):
                (self.cmd.enable if name==key else self.cmd.disable)(name)
        if row['view']:
            self.cmd.set_view(row['view'])
        else:
            self.cmd.zoom(key)
        self.record('focus',row['path'])

    def bookmark(self,key):
        self.rows[key]['view'] = list(self.cmd.get_view())
        self.record('bookmark',self.rows[key]['path'])

    def annotate(self,key,note):
        self.rows[key]['note'] = note
        self.record('note',[self.rows[key]['path'],note])

    def save(self,path):
        Path(path).write_text(json.dumps(dict(version=1,items=list(self.rows.values()),
            history=self.history),indent=2),encoding='utf8')

    def restore(self,path):
        if self.rows:
            raise ValueError('Open projects in a fresh PyMOL session')
        data=json.loads(Path(path).read_text(encoding='utf8'))
        if data['version']!=1:
            raise ValueError('Unsupported project version')
        for r in data['items']:
            f=Path(r['path'])
            if not f.is_file() or digest(f)!=r['sha256']:
                raise ValueError('Missing or modified file: '+str(f))
        for r in data['items']:
            self.add(r['path'])
            self.rows[next(reversed(self.rows))].update(note=r['note'],view=r['view'])
        self.history=data['history']
        self.record('restore',str(path))

    def report(self,folder):
        dest=Path(folder)
        dest.mkdir(parents=True,exist_ok=True)
        table=[['Object','Structure','Note','SHA-256']]
        table.extend([k,Path(r['path']).name,r['note'],r['sha256']] for k,r in self.rows.items())
        safe=[[("'" + v if v.lstrip().startswith(('=','+','-','@')) else v) for v in row] for row in table]
        with (dest/'inventory.csv').open('w',newline='',encoding='utf-8-sig') as h:
            csv.writer(h).writerows(safe)
        html="""<!doctype html><meta charset=utf-8><title>DRE inventory</title>
        <style>body{margin:6%;font:16px system-ui;color:#18304a}table{border-collapse:collapse;width:100%}
        td{padding:14px;border-bottom:1px solid #dae3eb}tr:first-child{background:#18304a;color:white}
        td:last-child{font:12px monospace;overflow-wrap:anywhere;max-width:200px}</style>
        <small>DRE / WORKSPACE</small><h1>Structure inventory</h1><table>"""
        html+=''.join('<tr>'+''.join('<td>'+escape(v)+'</td>' for v in row)+'</tr>' for row in table)
        (dest/'inventory.html').write_text(html+'</table>',encoding='utf8')
        self.save(dest/'project.json')
        try:
            from openpyxl import Workbook
        except ImportError:
            return 'CSV, HTML and JSON saved. Install openpyxl for XLSX.'
        book=Workbook()
        sheet=book.active
        for row in safe:
            sheet.append(row)
        sheet.freeze_panes='A2'
        sheet.auto_filter.ref=sheet.dimensions
        for col,width in zip('ABCD',[18,35,55,70]):
            sheet.column_dimensions[col].width=width
        book.save(dest/'inventory.xlsx')
        return 'CSV, HTML, JSON and XLSX saved.'

window=None
def panel():
    global window
    from pymol.Qt import QtWidgets as Q
    if window:
        window.show()
        window.raise_()
        return
    window=Q.QDialog()
    window.setWindowTitle('Docking Results Explorer')
    window.resize(670,430)
    layout=Q.QVBoxLayout(window)
    layout.addWidget(Q.QLabel('<h2>Structure workspace</h2>'))
    search=Q.QLineEdit()
    search.setPlaceholderText('Search filenames, objects and notes')
    layout.addWidget(search)
    grid=Q.QTableWidget(0,3)
    grid.setHorizontalHeaderLabels(['Object','Structure','Note'])
    grid.horizontalHeader().setStretchLastSection(True)
    grid.setEditTriggers(Q.QAbstractItemView.NoEditTriggers)
    grid.setSelectionBehavior(Q.QAbstractItemView.SelectRows)
    grid.setSelectionMode(Q.QAbstractItemView.SingleSelection)
    layout.addWidget(grid)
    def refresh(*args):
        grid.setSortingEnabled(False)
        grid.setRowCount(0)
        for key,r in ws.rows.items():
            cells=[key,Path(r['path']).name,r['note']]
            if search.text().casefold() in ' '.join(cells).casefold():
                i=grid.rowCount()
                grid.insertRow(i)
                for j,v in enumerate(cells):
                    grid.setItem(i,j,Q.QTableWidgetItem(v))
        grid.resizeColumnToContents(1)
        grid.setSortingEnabled(True)
    def selected():
        if grid.currentRow()<0:
            raise ValueError('Select a structure first')
        return grid.item(grid.currentRow(),0).text()
    def run(fn):
        try:
            fn()
        except Exception as exc:
            Q.QMessageBox.warning(window,'DRE',str(exc))
        refresh()
    def note():
        k=selected()
        v,ok=Q.QInputDialog.getText(window,'Annotation','Note',text=ws.rows[k]['note'])
        if ok:
            ws.annotate(k,v)
    def choose(fn):
        d=Q.QFileDialog
        if fn==ws.save:
            p=d.getSaveFileName(window,'Save project','project.json','JSON (*.json)')[0]
        elif fn==ws.restore:
            p=d.getOpenFileName(window,'Open project','','JSON (*.json)')[0]
        else:
            p=d.getExistingDirectory(window,'Choose folder')
        if p:
            result=fn(p)
            if result:
                Q.QMessageBox.information(window,'DRE',result)
    bar=Q.QHBoxLayout()
    layout.addLayout(bar)
    for title,fn in [('Import folder',lambda:choose(ws.add)),('Note',note),
        ('Save view',lambda:ws.bookmark(selected())),('Save',lambda:choose(ws.save)),
        ('Open',lambda:choose(ws.restore)),('Report',lambda:choose(ws.report)),('Refresh',refresh)]:
        b=Q.QPushButton(title)
        b.clicked.connect(lambda checked=False,f=fn:run(f))
        bar.addWidget(b)
    def focus(i,j):
        try:
            ws.focus(grid.item(i,0).text())
        except Exception as exc:
            Q.QMessageBox.warning(window,'DRE',str(exc))
    grid.cellClicked.connect(focus)
    search.textChanged.connect(refresh)
    refresh()
    window.show()

def __init_plugin__(app=None):
    global ws
    from pymol import cmd
    from pymol.plugins import addmenuitemqt
    ws=Workspace(cmd)
    addmenuitemqt('Docking Results Explorer',panel)
    for name,fn in dict(panel=panel,load=ws.add,focus=ws.focus,note=ws.annotate,
        view=ws.bookmark,save=ws.save,open=ws.restore,report=ws.report).items():
        cmd.extend('dre_'+name,fn)
