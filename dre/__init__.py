"""Docking Results Explorer | Sanchit Kumar Rai | 0.4.1"""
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
        self.comparison = None

    def record(self, action, value):
        self.history.append([datetime.now(timezone.utc).isoformat(), action, value])

    def add(self, path):
        self.end_compare()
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
            self.rows[key] = dict(path=str(f), sha256=sha, note='', view=None, alias='', collection='', tags='', favorite=False, representation='', color='')
            self.record('import', str(f))
            print(key, f.name)

    def edit(self, key, field, value):
        if field not in ("alias", "collection", "tags", "favorite"):
            raise ValueError("Unknown field")
        row = self.rows[key]
        if field == "favorite":
            if str(value).lower() not in ("true", "false", "on", "off"):
                raise ValueError("Use on or off")
            value = str(value).lower() in ("on", "true")
        else:
            value = value.strip()
        row[field] = value
        self.record(field, [row["path"], value])

    def matches(self, key, query):
        row = self.rows[key]
        path = Path(row["path"])
        fields = dict(name=row["alias"]+" "+path.name, format=path.suffix[1:],
                      group=row["collection"], tag=row["tags"], note=row["note"],
                      fav="yes" if row["favorite"] else "no", object=key)
        for term in query.casefold().split():
            field, sep, val = term.partition(":")
            if sep and field in fields:
                if field in ("format", "fav"):
                    if val != fields[field].casefold():
                        return False
                elif val not in fields[field].casefold():
                    return False
            elif term not in " ".join(fields.values()).casefold():
                return False
        return True

    def metadata(self, key):
        path = Path(self.rows[key]["path"])
        if key not in self.cmd.get_names("objects"):
            raise ValueError("Object missing from PyMOL")
        return dict(format=path.suffix[1:].upper(), bytes=path.stat().st_size,
                    atoms=self.cmd.count_atoms(key), chains=len(self.cmd.get_chains(key)))

    def style(self, key, kind, value):
        row = self.rows[key]
        if key not in self.cmd.get_names("objects"):
            raise ValueError("Object missing from PyMOL")
        if kind == "representation" and value in ("cartoon","sticks","spheres","surface","lines"):
            result = self.cmd.show_as(value, key)
        elif kind == "color" and value in ("cyan","green","orange","magenta","yellow","white","blue","red"):
            result = self.cmd.color(value, key)
        else:
            raise ValueError("Unsupported display option")
        if isinstance(result, (int, float)) and result < 0:
            raise RuntimeError("PyMOL rejected {} for {}".format(value, key))
        row[kind] = value
        self.record(kind, [row["path"], value])

    def resolve(self, name):
        text = name.strip().casefold()
        if text in self.rows:
            return text
        matches = []
        for key, row in self.rows.items():
            path = Path(row["path"])
            if text and text in (path.name.casefold(), path.stem.casefold(),
                                 row.get("alias", "").casefold(), key.casefold()):
                matches.append(key)
        if not matches:
            raise ValueError("No DRE file named " + name)
        if len(matches) > 1:
            raise ValueError("Ambiguous name. Use an object ID: " + ", ".join(matches))
        return matches[0]

    def easy_compare(self, mode, first="", second=""):
        if first or second:
            if not first or not second:
                raise ValueError("Enter two filenames separated by a comma")
            ids = [self.resolve(first), self.resolve(second)]
        else:
            enabled = set(self.cmd.get_names("objects", enabled_only=1))
            ids = [k for k in self.rows if k in enabled]
            if len(ids) != 2:
                raise ValueError("Tick exactly two files or specify both names")
            if self.comparison and set(ids) == set(self.comparison["pair"]):
                ids = self.comparison["pair"]
        self.compare(ids[0], ids[1], mode)

    def compare(self, first, second, mode="grid"):
        """Compare two tracked objects in grid or overlay mode."""
        cmd = self.cmd
        pair = (first, second)
        if mode not in ("grid", "overlay"):
            raise ValueError("Use grid or overlay")
        objects = set(cmd.get_names("objects"))
        if first == second or not set(pair) <= objects.intersection(self.rows):
            raise ValueError("Choose two different loaded DRE structures")
        old = self.comparison
        same = old and set(old["pair"]) == set(pair)
        if old and not same:
            self.end_compare()
        if not same:
            enabled = set(cmd.get_names("objects", enabled_only=1))
            affected = objects.intersection(self.rows) | {k for k in enabled if cmd.get_type(k) != "object:group"}
            self.comparison = dict(
                enabled=enabled, affected=affected, camera=cmd.get_view(),
                grid=cmd.get_setting_int("grid_mode"), maximum=cmd.get_setting_int("grid_max"),
                slots={k: cmd.get_setting_int("grid_slot", k) for k in pair})
        state = self.comparison
        state.update(pair=pair, mode=mode)
        try:
            for name in state["affected"].intersection(objects):
                (cmd.enable if name in pair else cmd.disable)(name)
            for index, name in enumerate(pair, 1):
                cmd.set("grid_slot", index, name)
            cmd.set("grid_max", 2)
            cmd.set("grid_mode", int(mode == "grid"))
            if not same:
                cmd.zoom(" or ".join(pair), 3)
            cmd.refresh()
        except Exception:
            self.end_compare()
            raise
        self.record("compare", [first, second, mode])

    def end_compare(self):
        """Restore the previous visibility, grid and camera."""
        state = self.comparison
        if state is None:
            return
        cmd = self.cmd
        existing = set(cmd.get_names("objects"))
        for name, slot in state["slots"].items():
            if name in existing:
                cmd.set("grid_slot", slot, name)
        cmd.set("grid_max", state["maximum"])
        cmd.set("grid_mode", state["grid"])
        for name in existing.intersection(state["affected"]):
            (cmd.enable if name in state["enabled"] else cmd.disable)(name)
        cmd.set_view(state["camera"])
        cmd.refresh()
        self.comparison = None
        self.record("end_compare", list(state["pair"]))

    def focus(self, key):
        self.end_compare()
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
            key = next(reversed(self.rows))
            self.rows[key].update(note=r['note'], view=r['view'])
            for field in ("alias", "collection", "tags", "favorite"):
                if field in r:
                    self.edit(key, field, r[field])
            for kind in ("representation", "color"):
                if r.get(kind):
                    self.style(key, kind, r[kind])
        self.history=data['history']
        self.record('restore',str(path))

    def report(self,folder):
        dest=Path(folder)
        dest.mkdir(parents=True,exist_ok=True)
        table=[['Object','Structure','Note','Alias','Collection','Tags','Favorite','SHA-256']]
        table.extend([k,Path(r['path']).name,r['note'],r['alias'],r['collection'],r['tags'],str(r['favorite']),r['sha256']] for k,r in self.rows.items())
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
        for col,width in zip('ABCDEFGH',[18,35,55,24,24,24,14,70]):
            sheet.column_dimensions[col].width=width
        book.save(dest/'inventory.xlsx')
        return 'CSV, HTML, JSON and XLSX saved.'


    def visible(self, key, state):
        row = self.rows[key]
        if key not in self.cmd.get_names("objects"):
            raise ValueError("Missing PyMOL object: " + key)
        if str(state).lower() not in ("on", "off"):
            raise ValueError("Use on or off")
        (self.cmd.enable if state.lower() == "on" else self.cmd.disable)(key)
        self.record(state.lower(), row["path"])

    def forget(self, key):
        self.end_compare()
        row = self.rows.pop(key)
        self.record("untrack", row["path"])


window = None


def panel():
    global window
    from .ui import build
    if window is None:
        window = build(ws)
    window.refresh()
    window.show()
    window.raise_()


def __init_plugin__(app=None):
    global ws
    from pymol import cmd
    from pymol.plugins import addmenuitemqt
    ws=Workspace(cmd)
    def sync():
        if window is not None:
            from pymol.Qt import QtCore
            QtCore.QMetaObject.invokeMethod(window.dre_sync, "click", QtCore.Qt.QueuedConnection)

    def grid(first="", second=""):
        ws.easy_compare("grid", first, second)
        sync()

    def overlay(first="", second=""):
        ws.easy_compare("overlay", first, second)
        sync()

    def end():
        ws.end_compare()
        sync()

    addmenuitemqt('Docking Results Explorer',panel)
    for name,fn in dict(grid=grid,overlay=overlay,end=end,compare=ws.compare,end_compare=ws.end_compare,edit=ws.edit,style=ws.style,visible=ws.visible,forget=ws.forget,panel=panel,load=ws.add,focus=ws.focus,note=ws.annotate,
        view=ws.bookmark,save=ws.save,open=ws.restore,report=ws.report).items():
        cmd.extend('dre_'+name,fn)
