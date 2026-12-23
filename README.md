# Docking Results Explorer 0.1
Sanchit Kumar Rai | PyMOL companion plugin

This preview organizes local structures for visual review. It uses the native PyMOL command API independently of [PyMOLish](https://github.com/adrian-jasinski/pymolish). No upstream code is bundled.

## Try it
1. Extract the outer distribution archive. Leave the inner dre.zip intact.
2. In a Qt build of PyMOL with Python 3.8+, open Plugin > Plugin Manager > Install New Plugin and select dre.zip. Restart PyMOL.
3. Choose Plugin > Docking Results Explorer or enter dre_panel.
4. Import the demo folder. Click a row to isolate that structure among DRE objects. Rotate in PyMOL, then click Save view. Add a note, select the other row and return to restore the camera.
5. Save a JSON project. Open it in a fresh session on the same computer. Keep originals in place. The project references absolute paths and checks SHA-256 before loading. Only open trusted projects.
6. Report writes inventory.csv, inventory.html, project.json and optionally inventory.xlsx (requires openpyxl in PyMOL Python). Choose an empty folder as existing report names are overwritten. Review paths and notes before sharing.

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
