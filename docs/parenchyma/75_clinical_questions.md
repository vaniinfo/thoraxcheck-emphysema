# 75. Questions for the clinical lead (draft)

*2026-12-26. Draft for discussion. **Not sent.***

We measure how much of the lung looks very dark (low density) on CT. The result is a percentage. Seven choices need a clinical answer before we compare more scans. Short answers are enough; "it depends" is useful if you say on what.

**1. Which lung is the 5 % meant for?**
The percentage changes with what we divide by.
- (a) the whole lung, as in most published studies
- (b) the lung without the larger vessels and airways
- (c) report both, and use (a) for the 5 %

*Our suggestion: (c), because the 5 % comes from studies that measured the lung in the usual way.*

**2. Do these belong to the lung we measure?** Please answer each: include, exclude, or mark for a person to check.

| | Include | Exclude | Mark |
|---|---|---|---|
| Scar or fibrosis | | | |
| Consolidation | | | |
| Collapsed lung (atelectasis) | | | |
| Bullae | | | |

*Why it matters: dense areas make the percentage smaller when they are included. Bullae make it larger.*

**3. Is it right to separate these two things?**
- Removing tissue that is not lung, such as chest wall or mediastinum, which the computer included by mistake.
- Removing lung that is really there but diseased.

We think the first is a correction and the second changes the question. Do you agree?

*What we found: we tested a new way of cleaning the lung edge on artificial images. It removed most of the wrong tissue, but it also removed about two thirds of an artificial scar at the edge. We did not adopt it.*

**4. How far should vessels and airways be removed?**
The program removes only those it can find. Small ones always stay. Is that acceptable if we say so clearly? Or is there a size below which it does not matter to you?

**5. Which scans are good enough for the 5 % comparison?**

| | Our present rule | Do you agree? |
|---|---|---|
| Image type (kernel) | soft only; sharp images make the lung look much darker | |
| Slices | 3 mm or thinner. This is a technical choice, not a medical one | |
| Breathing | full breath in, written in the record | |
| Contrast | none, written in the record | |
| Something not recorded | show the percentage, but do not compare it with 5 % | |

*Note of 2026-12-27: the last line describes viewer v1.17. The proposed version v1.18 shows the comparison and writes beside it "for comparison only; criterion not applied for interpretation". Which do you prefer: hide it, or show it with this warning?*

**6. What difference would matter to you?**
If two ways of measuring the same patient differ, from how many percentage points would you call it important
- when the value is near 5 %?
- when the value is high, for example 20 %?

We must fix this number **before** we see the comparison.

**7. What would you do with a value just above or just below 5 %?**
This helps us decide how to show it.

*These questions are about research measurements. None of the results is a diagnosis.*
