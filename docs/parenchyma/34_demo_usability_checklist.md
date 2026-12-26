# 34. Usability checklist: the three demonstration pages (to be done by a person)

*2026-12-25. Separate from the segmentation QA (`33`). It tests whether a physician can use the clinical pages, not whether the segmentation is right. **Not done yet.** The automated browser checks (`35` §5) do not replace it: they cannot judge real full screen, readability, or whether the wording is understood.*

**Pages** (v1.15, clinical mode; local; not sent; updated 2026-12-25 for v1.15, `43`):
- DEMO-A `<archive>\runs\PD4_physician_demo_package_v115_20261225\pages\PQ-05_clinical.html`
- DEMO-B `...\PD4_physician_demo_package_v115_20261225\pages\PQ-52_clinical.html`
- DEMO-C `...\PD4_physician_demo_package_v115_20261225\pages\PQ-74_clinical.html`

**How:** test on the kind of laptop a physician would use, with a normal (non-developer) account and no developer tools or terminal. Test each page in Chrome or Edge. Have one person who has not seen the pages before do items 1–12 and 21–24 alone, from the README only. Record `PASS`, `PROBLEM` (with what happened) or `NOT TESTED` in `usability_checklist_demo.csv` in the package folder. Note the laptop model, screen size, Windows scaling, browser and version.

| # | Task (do it, then answer) | PASS if |
|---|---|---|
| 1 | Open the page by double-clicking it | the CT appears within about 10 s with no error message |
| 2 | Read the box at the top of the measurement panel | you can state the whole-lung LAA-950, the measured lung volume and the low-attenuation volume |
| 3 | Find which lung is measured | you can say what "Edge-trimmed lung" means and that smaller vessels and airways remain in every measurement |
| 4 | Switch between the four measurements in the **Measured lung** list | the names make sense without the letters A–D; the numbers change |
| 5 | Find the regional values | you can read LAA-950, Perc15 and median for each of the ten regions, and say which lobes "upper lobes" contains (the right middle lobe is in neither group) |
| 6 | Read the histogram | you can see where −950 HU is and the share below it |
| 7 | Scroll through the CT; change view to coronal and sagittal | the display label at the bottom left says what thickness you see (2.5 mm on opening) |
| 8 | In the **Display** list choose "Native slice" and then "Average 2.5 mm" | the label changes; the numbers in the panel do not |
| 9 | Turn on the "Below −950 HU (measured)" outline | the view switches to native images and a short message says so |
| 10 | Press **Full screen**, then **Exit full screen** (and also try the Esc key) | the CT fills the screen; the exit button is visible; the page returns as before |
| 11 | Zoom in and out with the buttons, drag the image, press **Fit** | the image follows; Fit brings the whole image back |
| 12 | Hide and show the measurements panel | the CT gets larger and returns |
| 13 | **Measure ROI**: draw a circle in the lung, move it, resize it, clear it, press **Exit ROI** | the circle is yellow and follows the mouse; the box shows values; you can tell it is a local value, not the whole-lung one |
| 14 | Draw an ROI, then zoom, go full screen and back | the circle stays on the same anatomy |
| 15 | Orientation letters | the letters are readable and sit on the image edges |
| 16 | Text size | the panel text is readable at normal sitting distance; **A− / A+** change it; the CT image is not made smaller |
| 17 | Wording | nothing suggests a diagnosis, or that all vessels or airways were removed |
| 18 | Close and reopen the page | it opens the same way (2.5 mm, fitted to the window, no outlines); text size and divider position are remembered |
| 19 | Choose **MIP 10 mm**, then **MinIP 10 mm**, in axial and coronal | the label names the mode, the number of images and the mm; vessels stand out on MIP, dark low-attenuation areas on MinIP; the panel numbers do not change |
| 20 | On MinIP, turn on an outline, or press Measure ROI | the view returns to **Native slice** with a short message |
| 21 | Click a region row (for example **Upper lobes**), then **Clear selection** | the region is outlined/filled in blue on the CT; the histogram and "All values" change to that region; Clear removes the highlight |
| 22 | Right-drag on the image (and Shift + drag) | the brightness/contrast change smoothly; L and W update; the image does not move |
| 23 | Click a point in **3 views**; turn **✛ Cross-hair** off and on | the same anatomical point is marked in all three views; the HU readout matches |
| 24 | Read the scale bar, then zoom in and resize the window | the bar length in mm changes with the zoom and matches the anatomy (e.g. compare with the ROI diameter) |
| 25 | Turn on two outlines and a region highlight, then **Clear all overlays** | everything disappears in one click |
| 26 | Drag the divider between image and panel; double-click it | widths change; the image stays fitted and never overflows; double-click restores the default |
| 27 | Draw an ROI across two lobes | the box lists the lobes with their shares and the part outside the segmented lung; no single lobe name is claimed |
| 28 | Open **Scan information** | items not recorded say "not available"; nothing looks guessed |
| 29 | **Download measurements (CSV)** and open it in Excel | the file opens; contains the research code, ten regions, units and definitions; no patient identifier or file name |
| 30 | Watch the page open | a progress bar is shown while loading; the image appears fitted (100 % of fit, not smaller) |
| 31 | Try the page at your usual browser zoom (Ctrl + / Ctrl −) and Windows scaling | nothing is cut off; no sideways scrolling; browser zoom does not shrink the CT inside the viewer |

**Not claimed until a person has done this:** real full-screen behaviour, real mouse and touchpad handling of right-drag and middle-drag, readability, the quality of the image on a real screen, and whether physicians understand the wording.
