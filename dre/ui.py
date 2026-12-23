"""Qt workspace shared by the dock and standalone fallback."""
from pathlib import Path
from pymol.Qt import QtWidgets as Q, QtCore

Qt = QtCore.Qt


OPTIONS = {
    "representation": ("cartoon", "sticks", "spheres", "surface", "lines"),
    "color": ("cyan", "green", "orange", "magenta", "yellow", "white", "blue", "red"),
}


def display_targets(selected, checked):
    if selected:
        return list(selected)
    return list(checked) if len(checked) == 1 else []


def populate_display(menu, ws, kind, ids, run):
    menu.clear()
    if not ids:
        menu.addAction("Select a structure first").setEnabled(False)
        return
    choices = {ws.rows[k][kind] for k in ids}
    for value in OPTIONS[kind]:
        action = menu.addAction(value.title())
        action.setCheckable(True)
        action.setChecked(choices == {value})

        def apply(checked=False, choice=value):
            def update():
                for k in ids:
                    ws.style(k, kind, choice)
                    if k not in ws.cmd.get_names("objects", enabled_only=1):
                        ws.visible(k, "on")
                ws.cmd.refresh()
            run(update)

        action.triggered.connect(apply)


def build(ws):
    host = next((w for w in Q.QApplication.topLevelWidgets()
                 if isinstance(w, Q.QMainWindow) and "pymol" in w.windowTitle().lower()), None)
    if host is not None:
        shell = Q.QDockWidget("DRE  /  Structures    0.5", host)
        shell.setObjectName("DREWorkspace")
        shell.setStyleSheet("QDockWidget#DREWorkspace {color:#eef3fa;background:#22262d} QDockWidget#DREWorkspace::title {background:#323840;padding:5px}")
        shell.setAllowedAreas(Qt.LeftDockWidgetArea | Qt.RightDockWidgetArea)
    else:
        shell = Q.QDialog()
        shell.setWindowTitle("Docking Results Explorer")
        shell.resize(360, 490)

    class Body(Q.QWidget):
        def dragEnterEvent(self, event):
            if event.mimeData().hasUrls():
                event.acceptProposedAction()

        def dropEvent(self, event):
            for url in event.mimeData().urls():
                if url.isLocalFile():
                    run(lambda: ws.add(url.toLocalFile()))
            event.acceptProposedAction()

    if host is not None:
        def theme_tab():
            for bar in host.findChildren(Q.QTabBar):
                if any(bar.tabText(i) == shell.windowTitle() for i in range(bar.count())):
                    bar.setStyleSheet("QTabBar {background:#22262d} QTabBar::tab {background:#303944;color:#eaf3fa;padding:5px} QTabBar::tab:selected {background:#245987}")
        shell.visibilityChanged.connect(lambda *_: QtCore.QTimer.singleShot(0, theme_tab))
    body = Body()
    body.setAcceptDrops(True)
    body.setAttribute(Qt.WA_StyledBackground, True)
    body.setMinimumWidth(228)
    body.setObjectName("dreBody")
    body.setStyleSheet("""
    QWidget#dreBody {background:#22262d;color:#e7edf6}
    QLabel {color:#e2e8f0;background:#22262d}
    QMenu {background:#29313b;color:#eef3fa}
    QMenu::item:selected {background:#285882}
    QLineEdit,QTreeWidget {background:#191d23;color:#ecf2fa;border:1px solid #414955;
                            border-radius:4px;padding:4px;selection-background-color:#285882}
    QTreeWidget::item {height:27px}
    QHeaderView::section,QPushButton,QToolButton {background:#333b47;color:white;padding:5px;border:0}
    QToolButton:hover,QPushButton:hover {background:#396591}
    QToolButton {padding-right:15px}
    QToolButton::menu-indicator {subcontrol-position:center right;right:3px}
    QPushButton#primary {background:#23669c}
    """)
    layout = Q.QVBoxLayout(body)
    layout.setContentsMargins(6, 6, 6, 6)
    layout.setSpacing(5)
    top = Q.QHBoxLayout()
    layout.addLayout(top)
    search = Q.QLineEdit()
    search.setPlaceholderText("Search   ·   tag:demo  format:pdb")
    search.setToolTip("Combine name:, group:, tag:, format:, object:, note: and fav:yes")
    search.setClearButtonEnabled(True)
    layout.addWidget(search)
    grid = Q.QTreeWidget()
    grid.setRootIsDecorated(False)
    grid.setHeaderLabels(["Structure", "Note"])
    grid.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    grid.setTextElideMode(Qt.ElideMiddle)
    grid.setMinimumHeight(55)
    header = grid.header()
    header.setStretchLastSection(False)
    header.setMinimumSectionSize(36)
    header.setSectionResizeMode(Q.QHeaderView.Stretch)
    grid.setSortingEnabled(True)
    grid.sortItems(0, Qt.AscendingOrder)
    header.setSortIndicatorShown(False)

    def sort_labels(column, order):
        labels = ["Structure", "Note"]
        labels[column] += "  " + ("↑" if order == Qt.AscendingOrder else "↓")
        grid.setHeaderLabels(labels)

    header.sortIndicatorChanged.connect(sort_labels)
    sort_labels(0, Qt.AscendingOrder)
    grid.setSelectionMode(Q.QAbstractItemView.ExtendedSelection)
    grid.setAcceptDrops(False)
    grid.viewport().setAcceptDrops(False)
    layout.addWidget(grid, 1)
    empty = Q.QLabel(grid.viewport())
    empty.setAttribute(Qt.WA_TransparentForMouseEvents)
    empty.setAlignment(Qt.AlignCenter)
    empty.setWordWrap(True)
    empty.setStyleSheet("background:transparent;color:#bac8da;padding:6px")
    overlay = Q.QVBoxLayout(grid.viewport())
    overlay.setContentsMargins(0, 0, 0, 0)
    overlay.addWidget(empty)
    status = Q.QLabel()
    layout.addWidget(status)
    pair_info = Q.QLabel()
    pair_info.setWordWrap(True)
    pair_info.setTextFormat(Qt.PlainText)
    layout.addWidget(pair_info)
    compare_bar = Q.QHBoxLayout()
    layout.addLayout(compare_bar)
    actions = Q.QHBoxLayout()
    layout.addLayout(actions)

    def key(item):
        return item.data(0, Qt.UserRole)

    def targets():
        selected = [key(i) for i in grid.selectedItems()]
        if len(selected) == 2:
            return selected
        return [key(grid.topLevelItem(i)) for i in range(grid.topLevelItemCount())
                if grid.topLevelItem(i).checkState(0) == Qt.Checked]

    def hint():
        ids = targets()
        if len(ids) == 2:
            names = [ws.rows[k]["alias"] or Path(ws.rows[k]["path"]).name for k in ids]
            pair_info.setText("Compare: " + " / ".join(names))
        else:
            pair_info.setText("Tick exactly 2 files, then click Grid")
        if ws.comparison:
            pair_info.setText(ws.comparison["mode"].title() + "  ·  " + pair_info.text())

    grid.itemSelectionChanged.connect(hint)

    def refresh(*unused):
        selected = {key(i) for i in grid.selectedItems()}
        enabled = set(ws.cmd.get_names("objects", enabled_only=1))
        query = search.text().casefold()
        grid.blockSignals(True)
        try:
            grid.clear()
            for k, r in ws.rows.items():
                name = Path(r["path"]).name
                if not ws.matches(k, query):
                    continue
                label = ("★ " if r["favorite"] else "") + (r["alias"] or name)
                item = Q.QTreeWidgetItem([label, r["note"]])
                item.setData(0, Qt.UserRole, k)
                item.setToolTip(0, k + "\n" + r["path"] + "\nSHA-256 " + r["sha256"])
                item.setToolTip(1, r["note"] + chr(10) + r["collection"] + chr(10) + r["tags"])
                item.setCheckState(0, Qt.Checked if k in enabled else Qt.Unchecked)
                grid.addTopLevelItem(item)
                item.setSelected(k in selected)
        finally:
            grid.blockSignals(False)
        active = ws.comparison
        hint()
        swap.setEnabled(bool(active and active["mode"] == "grid"))
        restore.setEnabled(bool(active))
        empty.setText("No matches. Try a shorter search." if ws.rows else
                      "Drop files here or choose Import folder")
        empty.setVisible(grid.topLevelItemCount() == 0)
        status.setText("{} / {} files   •   {} visible".format(
            grid.topLevelItemCount(), len(ws.rows), len(enabled.intersection(ws.rows)))
            if ws.rows else "0 files   •   0 visible")

    def run(fn):
        try:
            fn()
        except Exception as exc:
            Q.QMessageBox.warning(shell, "DRE", str(exc))
        refresh()

    def current():
        items = grid.selectedItems()
        if len(items) != 1:
            raise ValueError("Select one structure")
        return key(items[0])

    def batch(state):
        for item in grid.selectedItems():
            k = key(item)
            if state == "forget":
                ws.forget(k)
            else:
                ws.visible(k, state)

    def keys():
        result = [key(i) for i in grid.selectedItems()]
        if not result:
            raise ValueError("Select at least one structure")
        return result

    def edit(field):
        ids = [current()] if field == "alias" else keys()
        if field == "favorite":
            value = not all(ws.rows[k]["favorite"] for k in ids)
        else:
            initial = ws.rows[ids[0]][field] if len(ids) == 1 else ""
            value, ok = Q.QInputDialog.getText(shell, "Edit {} item(s)".format(len(ids)),
                                              field.title(), text=initial)
            if not ok:
                return
        for k in ids:
            ws.edit(k, field, value)

    def display_menu(menu, kind):
        selected = [key(i) for i in grid.selectedItems()]
        enabled = set(ws.cmd.get_names("objects", enabled_only=1))
        listed = [key(grid.topLevelItem(i)) for i in range(grid.topLevelItemCount())]
        ids = display_targets(selected, [k for k in listed if k in enabled])
        populate_display(menu, ws, kind, ids, run)

    def details():
        k = current()
        row = ws.rows[k]
        data = dict(file=row["path"], object=k, **ws.metadata(k))
        data.update({f: row[f] for f in ("alias","collection","tags","favorite","note","representation","color")})
        box = Q.QMessageBox(shell)
        box.setWindowTitle("Structure details")
        box.setTextFormat(Qt.PlainText)
        box.setText(chr(10).join("{}: {}".format(f.title(), v) for f,v in data.items()))
        box.exec_()

    def summary():
        rows = list(ws.rows.values())
        groups = {r["collection"] for r in rows if r["collection"]}
        Q.QMessageBox.information(shell, "Workspace summary", chr(10).join([
            "{} structures".format(len(rows)), "{} collections".format(len(groups)),
            "{} favorites".format(sum(r["favorite"] for r in rows)),
            "{} saved views".format(sum(bool(r["view"]) for r in rows))] + sorted(groups)))

    def note():
        k = current()
        value, ok = Q.QInputDialog.getText(shell, "DRE", "Note", text=ws.rows[k]["note"])
        if ok:
            ws.annotate(k, value)

    def choose(fn):
        d = Q.QFileDialog
        if fn == ws.save:
            path = d.getSaveFileName(shell, "Save project", "project.json", "JSON (*.json)")[0]
        elif fn == ws.restore:
            path = d.getOpenFileName(shell, "Open project", "", "JSON (*.json)")[0]
        else:
            path = d.getExistingDirectory(shell, "Choose folder")
        if path:
            result = fn(path)
            if result:
                Q.QMessageBox.information(shell, "DRE", result)

    def export_checked():
        ids = [key(grid.topLevelItem(i)) for i in range(grid.topLevelItemCount())
               if grid.topLevelItem(i).checkState(0) == Qt.Checked]
        if not ids:
            raise ValueError("Tick at least one listed file")
        folder = Q.QFileDialog.getExistingDirectory(shell,
            "Export {} checked files with original structures and notes".format(len(ids)))
        if folder:
            Q.QMessageBox.information(shell, "Portable report", ws.pack(folder, ids))

    def png():
        path = Q.QFileDialog.getSaveFileName(shell, "Export viewport", "view.png", "PNG (*.png)")[0]
        if path:
            ws.cmd.png(path)

    def changed(item, column):
        grid.clearSelection()
        k = key(item)
        state = "on" if item.checkState(0) == Qt.Checked else "off"
        try:
            ws.visible(k, state)
        except Exception as exc:
            Q.QMessageBox.warning(shell, "DRE", str(exc))
        QtCore.QTimer.singleShot(0, refresh)

    def focus(*unused):
        run(lambda: ws.focus(current()))

    def menu(pos):
        popup = Q.QMenu(grid)
        popup.addAction("Details").triggered.connect(lambda *_: run(details))
        popup.addAction("Rename").triggered.connect(lambda *_: run(lambda: edit("alias")))
        for label, state in [("Show selected", "on"), ("Hide selected", "off"),
                             ("Untrack (keep in PyMOL)", "forget")]:
            popup.addAction(label).triggered.connect(lambda checked=False, s=state: run(lambda: batch(s)))
        popup.exec_(grid.viewport().mapToGlobal(pos))

    grid.setContextMenuPolicy(Qt.CustomContextMenu)
    grid.customContextMenuRequested.connect(menu)
    grid.itemChanged.connect(changed)
    grid.itemActivated.connect(focus)
    search.textChanged.connect(refresh)
    def button(bar, title, tip, fn, icon=None):
        b = Q.QPushButton(title)
        b.setAutoDefault(False)
        b.setToolTip(tip)
        b.setAccessibleName(title or tip)
        if icon is not None:
            b.setIcon(body.style().standardIcon(icon))
        b.clicked.connect(lambda checked=False: run(fn))
        bar.addWidget(b)
        return b

    def dropdown(bar, title, entries):
        b = Q.QToolButton()
        b.setText(title)
        b.setPopupMode(Q.QToolButton.InstantPopup)
        b.setToolTip(" / ".join(label for label, fn in entries))
        popup = Q.QMenu(b)
        for label, fn in entries:
            popup.addAction(label).triggered.connect(lambda checked=False, f=fn: run(f))
        if title == "View":
            popup.addSeparator()
            for kind in OPTIONS:
                submenu = popup.addMenu(kind.title())
                submenu.aboutToShow.connect(lambda m=submenu, k=kind: display_menu(m, k))
        b.setMenu(popup)
        bar.addWidget(b)

    button(top, "Import folder", "Add files from a folder", lambda: choose(ws.add),
           Q.QStyle.SP_DirOpenIcon).setObjectName("primary")
    shell.dre_sync = button(top, "", "Refresh visibility", refresh, Q.QStyle.SP_BrowserReload)
    shell.dre_sync.setFixedWidth(32)
    dropdown(top, "File", [("Save project", lambda: choose(ws.save)),
                           ("Open project", lambda: choose(ws.restore)),
                           ("Export checked ZIP", export_checked),
                           ("Export all reports", lambda: choose(ws.report)),
                           ("Export PNG", png), ("Workspace summary", summary)])
    def compare(mode):
        ids = targets()
        if len(ids) != 2:
            raise ValueError("Tick exactly two listed files, then click Grid or Overlay.")
        if ws.comparison and set(ids) == set(ws.comparison["pair"]):
            ids = ws.comparison["pair"]
        ws.compare(ids[0], ids[1], mode)

    def reverse():
        left, right = ws.comparison["pair"]
        ws.compare(right, left)

    for title, tip, fn in [
            ("Grid", "Show two structures with one camera", lambda: compare("grid")),
            ("Overlay", "Show both in their original coordinates", lambda: compare("overlay")),
            ("Swap", "Exchange the two grid slots", reverse),
            ("End", "Restore previous camera and visibility", ws.end_compare)]:
        control = button(compare_bar, title, tip, fn)
        control.setMinimumWidth(0)
        control.setSizePolicy(Q.QSizePolicy.Ignored, Q.QSizePolicy.Fixed)
        if title == "Swap":
            swap = control
        if title == "End":
            restore = control

    button(actions, "Focus", "Isolate selected structure", lambda: ws.focus(current()))
    dropdown(actions, "Edit", [("Details", details), ("Note", note),
              ("Rename (F2)", lambda: edit("alias")), ("Collection", lambda: edit("collection")),
              ("Tags", lambda: edit("tags")), ("Toggle favorite", lambda: edit("favorite")),
              ("Show favorites", lambda: search.setText("fav:yes"))])
    dropdown(actions, "View", [("Show selected", lambda: batch("on")),
                               ("Hide selected", lambda: batch("off")),
                               ("Save view", lambda: ws.bookmark(current())),
              ])
    from pymol.Qt import QtGui
    shortcut = getattr(Q, "QShortcut", None) or QtGui.QShortcut
    for sequence, fn in [("Ctrl+F", search.setFocus), ("F2", lambda: run(lambda: edit("alias"))),
                         ("Ctrl+D", lambda: run(lambda: edit("favorite"))), ("F5", refresh)]:
        binding = shortcut(QtGui.QKeySequence(sequence), body)
        binding.setContext(Qt.WidgetWithChildrenShortcut)
        binding.activated.connect(fn)
    shell.refresh = refresh
    if host is not None:
        shell.setWidget(body)
        host.addDockWidget(Qt.RightDockWidgetArea, shell)
    else:
        Q.QVBoxLayout(shell).addWidget(body)
    return shell
