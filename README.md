# Docking Results Explorer 0.2.1
Sanchit Kumar Rai | PyMOL companion plugin

This preview organizes local structures for visual review. It uses the native PyMOL command API independently of [PyMOLish](https://github.com/adrian-jasinski/pymolish). No upstream code is bundled.

## Try it
1. Download the repository ZIP and extract it. Run python build.py in the extracted folder to create dre.zip. If you already have the plugin ZIP, leave it intact. For upgrades, save your session and project, uninstall the old dre plugin and restart PyMOL first.
2. In a Qt build of PyMOL with Python 3.8+, open Plugin > Plugin Manager > Install New Plugin and select dre.zip. Restart PyMOL.
3. Choose Plugin > Docking Results Explorer or enter dre_panel.
4. Import the demo folder. Double-click a row or press Enter to isolate that structure among DRE objects. Rotate in PyMOL, then click Save view. Add a note, select the other row and return to restore the camera.
5. Save a JSON project. Open it in a fresh session on the same computer. Keep originals in place. The project references absolute paths and checks SHA-256 before loading. Only open trusted projects.
6. Report writes inventory.csv, inventory.html, project.json and optionally inventory.xlsx (requires openpyxl in PyMOL Python). Choose an empty folder as existing report names are overwritten. Review paths and notes before sharing.

## Workspace controls

In 0.2.1 use **File** for Save project, Open project, Export report and Export PNG. **View** contains Show selected, Hide selected and Save view. The circular arrow refreshes visibility. Click column headings to sort.

The new demo separates the two atoms. Keep the original demo folder if you have saved projects pointing to it. After importing the new folder, enter `zoom dre_item*, 4` to frame both demo objects together.


The panel docks on the right when a PyMOL main window is detected. Drag the title bar to move it or float it. Other hosts get a compact floating window.

- Drop files or folders into the panel. Check individual rows to toggle visibility.
- Select several rows with Ctrl or Shift and choose Show or Hide. Focus isolates one tracked object.
- Hover over a filename for the PyMOL ID, full path and checksum. Right-click to untrack without deleting the object.
- PNG captures the current viewport. Refresh synchronizes visibility after external changes.
- Use dre_visible dre_item01, off or dre_forget dre_item01 with your actual object name.

The [v0.1 branch](https://github.com/SanchitKRai/Docking-Result-Explorer/tree/v0.1) preserves the original floating interface. Version 0.2.1 reads its JSON projects.

## Console example
Replace paths with your own. Use the printed object ID in place of dre_item if different. Click Refresh after console edits.

    dre_load C:/example/demo
    dre_focus dre_item
    dre_note dre_item, Example view
    dre_view dre_item
    dre_save C:/example/review.json
    dre_report C:/example/report

In a fresh session use dre_open C:/example/review.json. For complete display styling use PyMOL's own Save Session. JSON stores one camera per file, notes, source hashes and workspace history, excluding manual PyMOL edits.

## Scope
Imports one object per supported file in a single directory (PDB, CIF, MOL2, SDF and PDBQT subject to viewer support). Multi-state files stay together. No log parsing, scoring, interaction analysis, ranking or redocking. Demo files contain illustrative coordinates only.

## Development
From the extracted folder run python -m pip install openpyxl then python -m unittest -v. Tests use a simulated PyMOL API. The steps above are the live viewer smoke test.
