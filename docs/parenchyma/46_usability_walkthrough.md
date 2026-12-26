# 46. Usability walkthrough of viewer v1.15

*2026-12-26. One pass through the 31 items of `34`, in the order a person would meet them. **All items are NOT TESTED.***

- **Pages:** `runs\PD4_physician_demo_package_v115_20261225\pages\`. Start with PQ-05, then PQ-52 and PQ-74.
- **Record in** `local\human_review\usability_checklist_demo.csv`: `PASS`, `PROBLEM` with a note, or `NOT TESTED`. Do not edit the copy in the package: it is part of the freeze record.
- **Use** a laptop like the physician's. Note its model, screen size, Windows scaling and browser version.
- **If possible,** let someone who has never seen the page do items 1–12 and 21–24 from the README alone.
- v1.15 stays frozen. Report a problem; do not repair it. An actual defect needs a new version and the lead's approval.

**Bold numbers** are the 12 items proposed as the minimum before a first demonstration (`44`).

| Item | Do | Expected |
|---|---|---|
| | **Opening and size** | |
| **1** | Double-click the file | CT within about 10 s; no error |
| **30** | Watch it load | progress bar; the image opens fitted (100 % of fit) |
| 12 | Hide and show the measurements | the CT grows and returns, not stretched |
| 26 | Drag the divider; double-click it | widths change; image stays fitted; double-click restores the default |
| 31 | Try your usual browser zoom | nothing cut off; no sideways scrolling |
| 16 | Press A− and A+ | panel text changes, the CT does not shrink |
| | **Full screen** | |
| **10** | Full screen, Exit full screen, then again with Esc | CT fills the screen; exit button visible; the page returns as before |
| | **Zoom, pan, fit** | |
| **11** | + and −, drag the image, Fit | the image follows; Fit shows the whole image |
| 24 | Read the scale bar, zoom, resize the window | its length in mm stays correct for the anatomy |
| | **Three planes** | |
| **7** | Scroll; switch Axial, Coronal, Sagittal | image number changes; the label at the bottom left gives the thickness |
| **15** | Read the edge letters | readable; heart on the side marked L |
| 23 | 3 views: click a point; cross-hair off and on | same anatomical point and HU in all views |
| | **Window and level** | |
| 22 | Right-drag, then Shift + drag | right is wider, down is darker; L and W update; the image does not move. Lung is L −600 / W 1500, Mediastinum L 50 / W 350 |
| | **Slabs, MIP, MinIP** | |
| **8** | Native slice, then Average 2.5 mm (also 3 and 5 mm) | the label changes; the panel numbers do not |
| 19 | MIP 10 mm, MinIP 10 mm, axial and coronal | vessels stand out on MIP, dark lung and airways on MinIP; numbers unchanged |
| 20 | On MinIP, tick an outline or press Measure ROI | returns to Native slice with a message |
| | **Yellow ROI** | |
| **13** | Draw, move, resize, clear, exit | yellow circle follows the mouse; mean, SD, area, share below −950 HU; clearly a local value |
| 14 | Draw, then zoom and use full screen | the circle stays on the same anatomy |
| 27 | Draw across two lobes | both lobes listed with their shares, plus any part outside the lung |
| | **Methods A–D** | |
| **2** | Read the box at the top | LAA-950, measured volume, low-attenuation volume |
| **3** | Find which lung is measured | "Edge-trimmed lung" is understood; smaller vessels and airways remain in every method |
| 4 | Switch the four methods | numbers change; C and D remove only *segmented* vessels and airways |
| **17** | Read all wording | nothing suggests a diagnosis, or that all vessels are removed |
| | **Outlines** | |
| **9** | Tick Below −950 HU (measured) | switches to native images with a message; amber lies in the lung |
| 25 | Tick two outlines (use Vessels and Airways) and a region, then Clear all overlays | outlines sit on vessels and airways; all disappear in one click |
| | **Regions and histogram** | |
| 5 | Read the ten regions | right middle lobe is in neither upper nor lower lobes |
| 21 | Click Upper lobes, then Clear selection | blue highlight; histogram and values follow; clear removes it |
| 6 | Read the histogram | −950 HU line and the share below it are visible |
| | **Export and information** | |
| 28 | Open Scan information | missing items say "not available" |
| 29 | Download the CSV, open it in Excel | file `ThoraxCheck_PQ-05_measurements_v1.15.csv`; four methods, ten regions, units; no scan id or name |
| 18 | Close and reopen | opens the same way; text size and divider are remembered |

**Already covered by automated tests** (`43` §7): calculations, control logic, outline positions and layout at 13 window sizes. Those tests cannot judge real full screen, a touchpad, readability, or whether a physician understands the wording. This walkthrough does.
