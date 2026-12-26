# Lead inspection checklist: EMR01 and EMR03 (before anything is sent)

Study-team document. Use **copies** of the two pages, not the delivery folder files. The delivery files are hard links to the frozen build, and a test save from them stays in your browser for that file path. Making copies (`inspection_copies/` in the delivery package) avoids leaving test answers in the browser profile that a reader might later use.

Open each copy in **Edge**, then in **Chrome**. About 10 minutes per page.

| # | Check | EMR01 | EMR03 |
|---|---|---|---|
| 1 | Opens from a local folder by double-click; loads within about a minute; no error message | ☐ | ☐ |
| 2 | Only the scan and the form are visible: no report, label, measurement, outline, model result, case number or file name | ☐ | ☐ |
| 3 | Scrolling (wheel, arrows, Page Up/Down) is smooth through the whole volume; image numbers change | ☐ | ☐ |
| 4 | **Lung** and **Emphysema** presets change the display; right-drag adjusts brightness/contrast | ☐ | ☐ |
| 5 | Axial, Coronal, Sagittal and 3-plane views show sensible anatomy; the patient's right is on the image left (heart and aorta position plausible) | ☐ | ☐ |
| 6 | Image quality acceptable for reading emphysema (no banding, no squashed views); thin native slices and MIP available under Details | ☐ | ☐ |
| 7 | Mark tool: draw a circle on the axial view, choose a pattern, **Delete last**; marks are refused on the MIP | ☐ | ☐ |
| 8 | Form: questions and Fleischner definitions are readable; answering "present" shows the extra questions; changing to "absent" hides them | ☐ | ☐ |
| 9 | Enter "absent" with CLE "mild": the **Please check** reminder appears but does not block saving | ☐ | ☐ |
| 10 | **Save answers (CSV)** downloads a file named `EMR0x_emphysema_fleischner_v1_1_<role>_save1_…csv`; the page locks; the CSV contains no scan id | ☐ | ☐ |
| 11 | Reload: answers and marks are still there and still locked; **Change answers** asks for confirmation; the next save is `save2` | ☐ | ☐ |
| 12 | Run the saved test CSV through `scripts/pilot_response_intake.py intake` into a **scratch** archive (not `EM26`): it is ACCEPTED | ☐ | ☐ |
| 13 | Afterwards: delete the scratch archive and the test CSVs; clear this browser's site data for the copies | ☐ | ☐ |
| 14 | Read QUICK_START.txt, READER_INSTRUCTIONS.txt, HOW_TO_SEND_RESPONSES.txt and FEEDBACK_FORM.txt in `B0_usability/` as a reader would; note any unclear wording | ☐ | — |

Record the date, browsers and any problem in `runs/EM26_pilot_responses/authorisations/inspection_<date>.txt` (local). A problem that needs a page or form change goes through the version rule (doc 43 §4) before anything is sent.
