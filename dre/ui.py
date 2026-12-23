"""Qt workspace shared by the dock and standalone fallback."""
from pathlib import Path
from pymol.Qt import QtWidgets as Q, QtCore

Qt = QtCore.Qt


def build(ws):
    host = next((w for w in Q.QApplication.topLevelWidgets()
                 if isinstance(w, Q.QMainWindow) and "pymol" in w.windowTitle().lower()), None)
    if host is not None:
        shell = Q.QDockWidget("DRE  /  Structures", host)
        shell.setObjectName("DREWorkspace")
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

    body = Body()
    body.setAcceptDrops(True)
    body.setMinimumWidth(265)
    body.setObjectName("dreBody")
    body.setStyleSheet("""
    QWidget#dreBody {background:#22262d;color:#e7edf6}
    QLabel {color:#ced8e6}
    QLineEdit,QTreeWidget {background:#191d23;color:#ecf2fa;border:1px solid #414955;
                            border-radius:4px;padding:4px;selection-background-color:#285882}
    QTreeWidget::item {height:27px}
    QHeaderView::section,QPushButton {background:#333b47;color:white;padding:5px;border:0}
    QPushButton:hover {background:#396591}
    QPushButton#primary {background:#23669c}
    """)
    layout = Q.QVBoxLayout(body)
    top = Q.QHBoxLayout()
    layout.addLayout(top)
    search = Q.QLineEdit()
    search.setPlaceholderText("Search files, objects or notes")
    layout.addWidget(search)
    grid = Q.QTreeWidget()
    grid.setRootIsDecorated(False)
    grid.setHeaderLabels(["Structure", "Note"])
    grid.setColumnWidth(0, 160)
    grid.setSortingEnabled(True)
    grid.sortItems(0, Qt.AscendingOrder)
    grid.setSelectionMode(Q.QAbstractItemView.ExtendedSelection)
    grid.setAcceptDrops(False)
    grid.viewport().setAcceptDrops(False)
    layout.addWidget(grid, 1)
    status = Q.QLabel()
    layout.addWidget(status)
    actions = Q.QGridLayout()
    layout.addLayout(actions)

    def key(item):
        return item.data(0, Qt.UserRole)

    def refresh(*unused):
        selected = {key(i) for i in grid.selectedItems()}
        enabled = set(ws.cmd.get_names("objects", enabled_only=1))
        query = search.text().casefold()
        grid.blockSignals(True)
        try:
            grid.clear()
            for k, r in ws.rows.items():
                name = Path(r["path"]).name
                if query not in " ".join([k, name, r["note"]]).casefold():
                    continue
                item = Q.QTreeWidgetItem([name, r["note"]])
                item.setData(0, Qt.UserRole, k)
                item.setToolTip(0, k + "\n" + r["path"] + "\nSHA-256 " + r["sha256"])
                item.setToolTip(1, r["note"])
                item.setCheckState(0, Qt.Checked if k in enabled else Qt.Unchecked)
                grid.addTopLevelItem(item)
                item.setSelected(k in selected)
        finally:
            grid.blockSignals(False)
        status.setText("{} / {} files   •   {} visible".format(
            grid.topLevelItemCount(), len(ws.rows), len(enabled.intersection(ws.rows)))
            if ws.rows else "Drop structure files or import a folder")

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

    def png():
        path = Q.QFileDialog.getSaveFileName(shell, "Export viewport", "view.png", "PNG (*.png)")[0]
        if path:
            ws.cmd.png(path)

    def changed(item, column):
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
        for label, state in [("Show selected", "on"), ("Hide selected", "off"),
                             ("Untrack (keep in PyMOL)", "forget")]:
            popup.addAction(label).triggered.connect(lambda checked=False, s=state: run(lambda: batch(s)))
        popup.exec_(grid.viewport().mapToGlobal(pos))

    grid.setContextMenuPolicy(Qt.CustomContextMenu)
    grid.customContextMenuRequested.connect(menu)
    grid.itemChanged.connect(changed)
    grid.itemActivated.connect(focus)
    search.textChanged.connect(refresh)
    for index, (title, fn) in enumerate([
            ("Import folder", lambda: choose(ws.add)), ("Refresh", refresh),
            ("Focus", lambda: ws.focus(current())), ("Note", note),
            ("Save view", lambda: ws.bookmark(current())), ("Save", lambda: choose(ws.save)),
            ("Open", lambda: choose(ws.restore)), ("Report", lambda: choose(ws.report)),
            ("PNG", png), ("Show", lambda: batch("on")), ("Hide", lambda: batch("off"))]):
        button = Q.QPushButton(title)
        button.setAutoDefault(False)
        button.clicked.connect(lambda checked=False, f=fn: run(f))
        if index < 2:
            top.addWidget(button)
            if not index:
                button.setObjectName("primary")
        else:
            actions.addWidget(button, *divmod(index - 2, 3))
    shell.refresh = refresh
    if host is not None:
        shell.setWidget(body)
        host.addDockWidget(Qt.RightDockWidgetArea, shell)
    else:
        Q.QVBoxLayout(shell).addWidget(body)
    return shell
