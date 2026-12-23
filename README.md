# Docking Results Explorer 0.5
Sanchit Kumar Rai · PyMOL companion plugin

Browse structures, organize a local collection and save your workspace alongside a shareable inventory. DRE runs independently of [PyMOLish](https://github.com/adrian-jasinski/pymolish). It does not parse docking scores or rank compounds.

## Install
Extract the outer archive. If building from GitHub, run python build.py from the extracted source directory. Keep the inner dre.zip intact.

Save your PyMOL session and DRE project before upgrading. Uninstall the older dre plugin and restart. In Plugin Manager choose Install New Plugin and select dre.zip. Restart PyMOL and enter dre_panel. The panel docks in a detected PyMOL main window or opens separately.

## Portable reports in 0.5

Tick the files you want, then choose **File > Export checked ZIP** and a destination folder. Only checked rows in the current search results are included. Row highlights do not affect this export. The command **dre_pack C:/example/reports** exports all visible DRE objects, including those excluded by search.

The timestamped ZIP contains copies of original structures, project.json with relative paths, inventory.html, inventory.csv, SHA256SUMS.txt and an Excel workbook if openpyxl is available in PyMOL. The HTML works offline and can be printed to PDF. The export checks each source against its original checksum and stops if the source has changed.

Extract the whole ZIP to a new folder and open project.json in a fresh DRE 0.5 session. Keep the extracted files together. DRE restores saved notes, labels, collections, tags, favorites, camera bookmarks and DRE display choices. It does not capture live coordinate edits, temporary comparisons or manual PyMOL styling. Save a PyMOL session separately for that.

Before sharing, review the original structures and all annotations. The portable project omits previous activity history and original directory paths. **File > Export all reports** still writes the full local inventory and project with absolute paths and history.

## Visual comparison

Tick exactly two files in the current list and click **Grid** or **Overlay**. Two highlighted rows take priority. Toggling a checkbox clears row selection. The panel previews the pair.

Alternatively use these PyMOL commands:

    dre_grid water, oxygen
    dre_overlay water, oxygen
    dre_end

Names accept a filename with or without extension, alias or object ID. With no arguments dre_grid and dre_overlay use exactly two visible DRE objects across the entire workspace, including rows hidden by search.

 PyMOL uses one camera for both slots. Rotate or zoom once to inspect both. **Swap** exchanges their positions. **Overlay** displays the same pair at their original coordinates without alignment or coordinate changes. Use File > Export PNG for the current viewport.

**End** restores the camera, visibility and grid settings captured at the start. Colors and representations you choose during comparison remain in place. Focus, importing or untracking also ends a comparison. Closing the panel alone leaves the scene active. Reopen it or run dre_end_compare to restore it. End before saving a PyMOL session. Comparison state is temporary.

Try water.pdb and oxygen.pdb from the demo folder. Select both and choose View > Representation > Spheres before Grid. Their coordinates differ, so each appears at a different position relative to the shared camera.

Console example using the actual IDs from the filename tooltips:

    dre_compare dre_item01, dre_item02
    dre_compare dre_item01, dre_item02, overlay
    dre_end_compare

## Display controls

Click a filename to select it. Checkboxes control visibility. View > Representation and View > Color apply immediately to selected rows and reveal them. Without a selection, DRE targets the only visible object in the filtered list. If several are visible, select the intended rows first.

Checkmarks show the last setting applied by DRE. Mixed values, unset options and changes made outside DRE may differ from the visible PyMOL settings. Test with water.pdb using Spheres and Blue, then Sticks and Orange. Reopen both menus to verify the checks.

## Try it
1. Import the demo folder in a fresh session. It contains two single atoms and a three-atom water example. Select water.pdb and open Edit > Details.
2. Use F2 to give the entry a display name. Source files and PyMOL object IDs stay unchanged. Ctrl+D toggles a favorite.
3. Ctrl-click rows and use Edit > Collection or Tags. Each structure has one collection and free-text tags. Assigning a new value replaces the previous value.
4. Use Ctrl+F and combine terms such as group:class tag:demo format:pdb fav:yes. Also available are name:, object: and note:. Clear search to see all rows. Search filters the table only.
5. Toggle visibility with checkboxes. Double-click or press Enter to isolate one structure. Use View > Representation > spheres for the demo. Cartoon needs a suitable polymer. View > Color applies to the selected objects.
6. File > Workspace summary counts entries, collections, favorites and camera bookmarks. F5 refreshes visibility. Shortcuts apply inside DRE.

## Files and sessions
Import PDB, CIF, PDBQT, SDF and MOL2 files supported by the viewer. Folder import is nonrecursive. Hover over filenames for paths and checksums. Right-click to untrack an object without deleting it.

Save view bookmarks the camera for one entry. File > Save project records absolute paths, checksums, notes, bookmarks, organization, DRE display changes and activity history. Open trusted projects in a fresh session. Older v0.1 and v0.2 projects use defaults for new fields. Keep original files unchanged. Save a PyMOL session separately for manual styling and visibility.

Export PNG captures the current viewport. Export report writes all tracked entries to HTML, CSV, JSON and optionally XLSX with openpyxl. Use an empty destination and review paths before sharing.

## Development
Use python -m pip install openpyxl and python -m unittest -v. Tests use a simulated viewer. Verify the Qt panel using the demo steps above. Example commands with an imported object ID:

    dre_edit dre_item01, collection, Class
    dre_style dre_item01, color, cyan
    dre_visible dre_item01, on
