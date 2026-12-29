# Two proposed emphysema studies: note for a faculty discussion

*Draft 3, 2026-12-29. For discussion only. No study has been approved, and no patient data has been requested.*

One-page summaries: [Study 1](05_concept_sheet_P01.md) · [Study 2](06_concept_sheet_P02.md)

## 1. The short version

Emphysema is a disease that destroys lung tissue and leaves holes filled with air. On a CT scan these areas look dark. A computer can count how much of the lung is very dark. The result is a percentage called **LAA-950**. We propose two separate studies about that number.

| | Study 1: measurement | Study 2: added value of AI |
|---|---|---|
| **Question** | When airways and vessels are left out, how much does the number change in a single patient? How much of this comes from mistakes in the computer's outlines? | Do the number and an AI model agree better with physicians *together* than the better one *alone*? |
| **Already known** | Airways and vessels are usually left out. Sharp images raise the number. Leaving out dense tissue raises it by simple arithmetic | AI can detect and grade emphysema. Visual reading and the number often disagree |
| **Our early results** | In 33 scans the typical change was very small. In 45 image pairs, leaving out vessels did **not** reduce the effect of sharp images | With labels taken from reports, the combination was **not shown** to be better than the best AI model alone |
| **What could be new** | Outlines checked by people, and their effect on the result of each patient | A fair test in separate patients, judged by blinded physicians |
| **Main weakness** | Outlines not reviewed. Hardly any patients near 5 % | No physician reading. A recent preprint is close to our idea |
| **Our suggestion** | **Go on to a small feasibility stage** | **Plan only, start later or not at all** |

"What could be new" rests on a limited literature search by one AI-assisted screener.

## 2. The medical ideas

### Healthy lungs

Air goes down the windpipe (**trachea**) into branching tubes called **airways** or **bronchi**. The tubes get smaller and smaller, like the branches of a tree. At the ends are hundreds of millions of tiny air sacs, the **alveoli**. Their walls are very thin and full of tiny blood vessels. Oxygen passes through these walls into the blood.

The right lung has three parts and the left lung has two. These five parts are called **lobes**. A thin skin, the **pleura**, covers the lungs.

### What emphysema does

In emphysema (say "em-fi-SEE-ma") the walls between the air sacs break down. Many small sacs become fewer, larger spaces. Think of a sponge with tiny holes that slowly turns into one with big holes.

- There is less wall, so less oxygen reaches the blood.
- The lung loses its spring, so it is harder to push the air out.
- The person can become short of breath.
- The damage is permanent. Treatment can help, but it does not rebuild the walls.

Smoking is the most common cause. A few people have an inherited cause, a lack of the protein alpha-1 antitrypsin. Emphysema is one part of **COPD**, a group of long-term lung diseases that make breathing out difficult.

### Types of emphysema

| Type | Where it is | Easy picture |
|---|---|---|
| **Centrilobular** | Small dark spots in the middle of the lung's tiny building blocks (lobules), often in the upper lungs | Moth holes in a sweater |
| **Paraseptal** | A row of dark spots along the outer edge of the lung | Bubbles along the edge of a glass |
| **Panlobular** | The whole building block is damaged, often in the lower lungs. Linked to the inherited cause | A part of the sweater worn thin all over |

A **bulla** (plural: bullae) is an air space larger than 1 cm with a thin wall.

Radiologists also grade how much they see. For the centrilobular type the steps are absent, **trace**, mild, moderate, confluent (spots have joined together) and advanced destructive. "Trace" means very little: less than 0.5 % of one zone of the lung.

### How CT shows it

A **CT scan** uses X-rays from many directions to build a stack of pictures, like slices of bread. Each point has a number for how dense it is, in **Hounsfield units (HU)**:

| Material | About how many HU | Looks |
|---|---:|---|
| Air | −1000 | Black |
| Healthy lung (mostly air, some tissue) | around −850 | Dark gray |
| Water | 0 | Gray |
| Blood and muscle | about +40 | Lighter gray |
| Bone | several hundred or more | White |

When lung walls are destroyed, more of that spot is air, so its number moves toward −1000. That is why a line was drawn at **−950 HU**: darker than most healthy lung, close to pure air. **LAA** stands for *low-attenuation area*, which means "dark area".

### Why the number can be wrong

Some things change the number without any change in the disease:

| What | Why it matters |
|---|---|
| **Airways** | The air inside them is dark, but it is normal air, not emphysema |
| **Blood vessels** | They are bright. Leaving them out makes the lung "smaller", so the percentage goes up |
| **Sharp or soft images** | One scan can be turned into sharp or soft pictures, like two filters on one photo. The setting is called the **kernel**. Sharp pictures show edges better but are more grainy |
| **Slice thickness** | Thin slices show more detail, but also more grain |
| **Breath** | A deeper breath puts more air in the lung, so it looks darker |
| **Contrast** | A dye put into the blood before some scans. It makes blood brighter and can make the lung slightly brighter too |
| **Scars (fibrosis)** | Scar tissue is dense and bright. It can hide the effect of emphysema on the number |

### What a radiologist does

A **radiologist** is a doctor who is trained to read medical images. The radiologist looks at the shape, place and pattern of dark areas and writes a **report**. A computer that only counts dark points does not see patterns. This is one reason why the two can disagree.

## 3. The computer ideas

### The number: LAA-950

A CT scan is made of millions of tiny boxes called **voxels** (pixels in 3D). Each has one HU number. The computer goes through the lung and asks one question about every voxel: is it at −950 HU or darker?

**LAA-950 = very dark lung voxels ÷ all measured lung voxels × 100**

This is counting, not AI. The same scan with the same outlines always gives the same answer. But the computer does not know *why* a voxel is dark. Emphysema, normal air in an airway and grain in the picture ("noise") all count the same.

**The 5 % line.** Some published research uses 5 % as a reference. We use it only to compare results. Being above 5 % does not prove emphysema, and being below does not prove a healthy lung.

### The outline, or "mask"

Before counting, the computer must know which voxels are lung. A program colors them in, as if with a marker pen. This colored area is called a **mask**. There are also masks for airways and vessels.

This step does use AI. The program learned to outline from many examples outlined earlier. It is usually good, but it can go wrong, for example by missing a small vessel or by coloring a bulla as airway. It does not warn us when it is wrong.

### The AI model in Study 2

This model has learned from many CT scans together with their written reports. It was not given a rule such as "look for −950 HU". It found its own patterns that link images with words.

We give it a scan and a phrase such as "emphysema". It returns a **score** for how well they fit. Think of a student who has seen thousands of scans with reports, but never had a teacher explain them. The student may be good at matching, but:

- cannot tell us clearly *why* the score is high;
- may have learned a shortcut, such as the look of one hospital's scanner;
- gives a score, **not a diagnosis, and not the chance that the patient has emphysema**.

### How we grade a method: AUROC

Take one patient with emphysema and one without, at random. How often does the method give the higher score to the patient with emphysema?

- **1.0** = always.
- **0.5** = no better than tossing a coin.
- **0.8** = in 80 of 100 such pairs. It does *not* mean that 80 % of the diagnoses are correct.

### How sure we are: the interval

A result from a limited number of patients is never exact. So we add a range, such as "+0.007 (−0.012 to 0.046)". The range shows which values still fit our data. This one includes zero, so there may be no improvement at all.

### Why the test patients must be separate

If a student sees the exam questions beforehand, a good mark proves nothing. It is the same with AI. If the model learned from a patient, that patient cannot be used to test it. We also choose the method and **lock** it before the test, so that nobody can keep trying until something looks good.

## 4. Study 1: does the outline change the result?

### Why the number can move although the lung does not

**Invented example.** A lung has 1,000,000 voxels, and 48,000 are very dark.

| Step | Calculation | LAA-950 |
|---|---|---:|
| Everything counted | 48,000 ÷ 1,000,000 | **4.8 %** |
| 55,000 vessel voxels left out, none of them dark | 48,000 ÷ 945,000 | **5.1 %** |
| Same, but 3,000 of the voxels left out were dark | 45,000 ÷ 945,000 | **4.8 %** |

In the second row the patient moves above 5 %, but nothing in the lung has changed. We only divided by a smaller number.

The third row is the important one. Were those 3,000 dark voxels normal air in a bronchus? Then leaving them out was right. Were they emphysema, outlined as airway by mistake? Then we removed the disease. **The number cannot tell us. A radiologist looking at the outline can.**

### What we have seen

- **33 scans:** leaving out airways and vessels changed LAA-950 by a median of −0.009 percentage points, which is almost nothing. (The **median** is the middle value when all are put in order.) But no scan was close to 5 %, so we do not know how often a patient near 5 % would cross it.
- **60 image pairs, sharp and soft:** the sharp image gave the higher number in all 60 pairs, by a median of 9.06 points. A likely reason, which we have not tested: sharp images have more noise, and noise can push voxels below −950 HU.
- **45 of these pairs:** leaving out airways and vessels did not make the sharp–soft difference smaller.

Nobody has checked the outlines in these scans yet.

### What we would do

1. Ask people to check and correct the outlines.
2. Calculate again and see how much each patient's result changes.
3. Include enough patients near 5 %, where a small change could matter.
4. Compare sharp and soft images made from the same scan.

## 5. Study 2: does AI add anything?

### The idea

The number and the AI model may notice different things. The number is easy to explain, but it reacts strongly to scanner settings and can miss small visible disease. The AI model may notice patterns, but it cannot explain them well.

It is like asking two colleagues. A second opinion helps only if that colleague sees something the first one missed. So the fair question is not "are both together better than the weaker one?" That is easy. It is "**are both together better than the better one alone?**"

### What we have seen

In 278 patients, 32 of them with emphysema according to the report:

| Method | AUROC |
|---|---:|
| Best AI model (COLIPRI) | 0.827 |
| Second AI model (CT-CLIP) | 0.751 |
| LAA-950 | 0.704 |
| Change when LAA-950 is added to the best AI model | +0.007 (−0.012 to 0.046) |

**This does not show a benefit.** There are three more reasons for caution:

- **The "correct answer" came from reports.** Another program read the reports and noted whether they mentioned emphysema. A report can leave out mild emphysema. No physician read the scans for this purpose.
- **The range has a known fault.** Copies of the same patient could be in both the learning part and the test part. This is the exam problem from section 3.
- **The scans came from the same hospital source as the AI's training scans.** In a recent **preprint** (a paper that other scientists have not yet checked), with other patients and radiologist labels, the same two models reached only 0.711 and 0.545. The second value is close to tossing a coin.

### What we would do

1. Two radiologists read each scan without seeing the number, the AI score or the report. This is called **blinded** reading. It stops them from being influenced. Their answer is the **reference**, like the answer key of an exam.
2. We choose the methods in one group of patients and lock them.
3. We test them once, in a different group.

Special AI networks trained only for emphysema also exist. Unless we test one on the same patients, we cannot say that our combination beats them.

## 6. What has been checked, and what has not

| Check | Everyday comparison | State |
|---|---|---|
| **Is the calculation right?** | Does the calculator add correctly? | Tested on small sets. Other software gave the same counts |
| **Are the outlines right?** | Did we type in the right numbers? | **Not tested** |
| **Does the number agree with physicians?** | Did we ask the right question? | **Not tested** |

A calculator can be perfect and still give a wrong answer if the wrong numbers are typed in. That is our situation today.

Neither study would show that a measurement or an AI model diagnoses emphysema. 5 % is a research reference, not a diagnostic limit. A low number does not prove a healthy lung.

## 7. Ten decisions we need

These are medical or practical questions. The computer cannot answer them, so we need experienced physicians.

1. **Lung region: what belongs to the measured lung?** Scars and bullae often sit at the edge. If we cut the edge off, we may lose real disease. If we keep it, we may count things that are not emphysema.
2. **Reference outlines: who draws or corrects the airways and vessels, and in how many scans?** We can only find the computer's mistakes by comparing it with careful human work. This may take 240–480 hours for 60 scans.
3. **Scan quality: which scans are good enough?** Sharp or soft images, slice thickness, breath and contrast can each change the number without any change in the disease.
4. **Important difference: how many percentage points matter?** From 4.8 % to 5.1 % is 0.3 points. A computer can measure that. Only a physician can say whether it matters for a patient.
5. **Main result of Study 1: the average change, or the share of patients with an important change?** Invented example: half the patients go up by 1 point and half go down by 1 point. The average is zero, but every patient has changed.
6. **"Trace" emphysema: does it count as present?** The test needs a clear yes or no for each patient. Very mild cases are the hardest, so this choice changes the main results. We will report it both ways.
7. **Institutional cases: could we use about 15 scans from the hospital, and what permission is needed?** This would show whether all the steps work. It is too small to show accuracy. Patient data is private, so nothing starts without permission.
8. **Readers: who could read independently, and who decides disagreements?** Even experts sometimes disagree, so two read alone and a third helps when they differ. Their readings are the answer key.
9. **Larger source: who could sponsor access to more patients?** We need patients near 5 %, and sharp and soft images that surely come from the same scan. Such patients are rare: if they are 1 % of a group, 2,500 must be measured to find 25.
10. **Study 2: go on, reduce, or stop?** It needs many readings, and our early results show no benefit so far. A statistician should advise on both studies.

## 8. People and time

| Role | Main tasks | Study 1 | Study 2 |
|---|---|---|---|
| Faculty lead | Clinical questions, sponsorship, ethics | | |
| Two radiologists and a third | Blinded readings, about 12 minutes each (assumption) | about 111 hours | about 250 hours |
| Two outline reviewers | Reference outlines | 240–480 hours | – |
| Student | Image checks, literature, supervised methods work | | |
| Statistician | Size, frozen plan, joining of the data | | |
| Project lead | Program, documentation, data protection | | |

The hours are totals for all readers together. The third radiologist reads mainly the cases where the first two disagree.

**Study 1, only after approval and data access, which may take months:**

| Step | Weeks | Continue only if |
|---|---|---|
| Decisions, reader training | 1–2 | Decisions 1–6 made |
| Feasibility: a small trial of the whole process | 3–6 | Outlines acceptable; enough patients near 5 % |
| Freeze (the plan is fixed in writing), patient selection | 7–9 | Statistician agrees |
| Measurement, readings, reference outlines | 10–20 | Two readers finished |
| Analysis, first draft | 21–24 | All data locked |

## 9. When to stop

- **Study 1:** the change is small in nearly all patients and mistakes in the outlines do not matter. Then a short technical note is enough.
- **Study 2:** no separate test patients, fewer than two readers, or another group publishes the answer.

Stopping early would be a good use of the plan, not a failure.

## 10. Still open on our side

- Review of one example case, then **38 anatomical checks**: not done.
- **31 usability checks** of the viewer, the page that shows the scan with its outlines: not done.
- A demonstration page is ready for a supervised look, on the project computer only. The viewer is a proposal and has not been accepted. Only one safety rule is settled: it hides the 5 % comparison when a technical check has failed.

## 11. Likely questions and short answers

**Is LAA-950 a diagnosis of emphysema?** No. It is a count of very dark points. A diagnosis needs a physician who looks at the images and the patient.

**Why −950 and not another number?** It is a common choice in research. It lies between most healthy lung and pure air. Other values have been used too.

**Is the 5 % line the same as the 5 % in the visual grades?** No, and they are easy to mix up. In the visual grades, a radiologist estimates how much of *one zone* of the lung is affected, and more than 5 % is called moderate. Our 5 % is a computer count for the *whole* lung.

**If the usual change is so small, why do Study 1?** Because the average can hide large changes in single patients, nobody has checked the outlines, and we had no patients close to 5 %. If the change is still small after that, we will say so and stop.

**Why not use only soft images?** That may be the best advice. But hospitals do not all store the same images, so it helps to know how large the difference is.

**Would the AI replace the radiologist?** No. In these studies the radiologists give the answer key, and the computer is what gets tested.

**Can the number or the AI score be used for a patient now?** No. This is research only.

**Why not ask the AI why it gave a score?** It has no reliable way to tell us. Some AI programs write an explanation, but well-written text is not proof. In a small test of ours, one such program gave the same answer for black images as for real scans.

**Would more scans solve the problem?** Not alone. More scans make the range narrower. They do not correct wrong outlines or wrong labels.

**What is the most important thing still missing?** People checking the outlines, and physicians reading the scans.

## 12. Word list

| Word | Meaning |
|---|---|
| **Airway, bronchus** | Tube that carries air into the lung |
| **Alveoli** | Tiny air sacs where oxygen enters the blood |
| **AUROC** | Score from 0 to 1 for how well a method ranks patients with emphysema above patients without; 0.5 is a coin toss |
| **Blinded** | The reader does not see the other results |
| **Bulla** | Air space larger than 1 cm with a thin wall |
| **COPD** | Long-term lung diseases that make breathing out difficult |
| **Emphysema** | Permanent damage to the walls of the air sacs |
| **HU** | Hounsfield units, the density scale of CT |
| **Kernel** | Setting that makes CT images sharp or soft |
| **LAA-950** | Percentage of the measured lung at −950 HU or darker |
| **Mask** | Area colored in by the computer, such as lung or airway |
| **Median** | Middle value when all values are put in order |
| **Noise** | Grain in the image |
| **Percentage point** | Plain difference between two percentages: 4 % to 5 % is 1 point |
| **Preprint** | Paper that has not yet been checked by other scientists |
| **Reference** | The answer key that methods are compared with |
| **Voxel** | Tiny 3D box, the smallest part of a CT scan |
