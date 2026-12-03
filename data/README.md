# Data — design and provenance

Everything in `data/` is **fictional or public**. The site "Helvion Injectables AG" is fictional.
No real company's internal data was used or reconstructed.

## How the data was produced
- **SOPs, past deviations and eval cases** were drafted by an LLM (Claude, in Claude Code), batch by batch, following the design in this file. Victor reviewed and edited each batch before it was committed.
- **Regulation files** are summaries written in our own words, with a link to the public source. They contain no verbatim quotes.
- `scripts/check_data.py` validates every corpus (schema, references, fictional markers, banned names, eval leakage). `pytest` runs it.
- The eval cases live in `eval/cases/` (design in [eval/README.md](../eval/README.md)). They are **never indexed**.

## Folders and ID schemes
| Folder | ID | Citation example | Count |
|---|---|---|---|
| `data/sops/` | `SOP-001` … `SOP-013` | `SOP-008 §5.3` | 13 |
| `data/regulations/` | `REG-EUGMP-C1`, `REG-EUGMP-C8`, `REG-ISO13485`, `REG-21CFR820`, `REG-FDA-WL` | `REG-EUGMP-C1 §2` | 5 |
| `data/deviations_history/` | `DEV-2024-001` … `DEV-2025-026` | `DEV-2025-014 §4` | 50 |
| `eval/cases/` (not indexed) | `EVAL-001` … `EVAL-030` | — | 30 |

A citation is `<doc ID> §<section number>`, where the section number is the numbered Markdown heading. Retrieval (M1) chunks by these headings, so every chunk has a stable citation ID.

## File formats

**SOP** (`data/sops/SOP-008.md`)
```markdown
---
id: SOP-008
title: Functional Testing of Autoinjectors
version: "3.0"
effective_date: 2024-01-01
area: functional_testing        # or quality_system for SOP-001..005, 013
fictional: true
---
# SOP-008 Functional Testing of Autoinjectors
*Helvion Injectables AG (fictional) — training data, not a real procedure.*
## 1 Purpose
## 5 Procedure
### 5.3 Activation force
```
Every SOP uses the same top-level sections: 1 Purpose, 2 Scope, 3 Responsibilities, 4 Definitions, 5 Procedure (5.x subsections), 6 Records, 7 References, 8 Revision history.

**Past deviation** (`data/deviations_history/DEV-2025-014.md`)
```markdown
---
id: DEV-2025-014
date: 2025-07-11
area: line_clearance
product: HX-Pen 1.0 mL
batch: HV25G-0231
severity: critical
root_cause_category: Man
related_sops: [SOP-010 §5.3, SOP-002 §5.1]
reporter: Packaging supervisor          # roles only, never names
status: closed
version: 1
fictional: true
---
# DEV-2025-014 <short title>
*Helvion Injectables AG (fictional)*
## 1 Description
## 2 Immediate actions
## 3 Investigation
## 4 Root cause
## 5 CAPA
## 6 Closure
```

**Regulation** (`data/regulations/REG-EUGMP-C1.md`): frontmatter `id, title, version, source_url, fictional: true`. The body uses numbered sections. It opens with the banner *"Helvion Injectables AG (fictional) training project — summary in our own words of a public text. Not the official text."*. For regulation files, `fictional: true` means "own-words summary written for the fictional project". It does **not** mean the regulation itself is fictional.

**Eval case**: see [eval/README.md](../eval/README.md).

## Fixed vocabularies
- **area**: `incoming_inspection, assembly, functional_testing, packaging, line_clearance, environmental_monitoring, calibration, documentation`
- **severity**: `minor | major | critical`
- **root_cause_category (6M)**: `Man | Machine | Method | Material | Measurement | Environment`. "Environment" is the Ishikawa "Milieu" / "Mother Nature".
- **Products**: `HX-Pen 1.0 mL`, `HX-Pen 2.25 mL`. These are fictional autoinjectors that hold a pre-filled glass syringe and are stored at 2–8 °C.
- **Batch**: `HV<yy><month letter A–L>-<4 digits>`, e.g. `HV25G-0231` (2025, July).
- **No batch involved**: when a deviation concerns no product batch (a component lot rejected at receipt, or an instrument withdrawn before use), `batch` is `n/a`. The component lot is named in the description. `product` is the product the component is for, or `n/a` when no product is involved. `n/a` always means "confirmed not applicable", never "unknown". A report where the batch is unknown or missing is incomplete (SOP-001 §5.1).
- **Several batches**: up to 5 batches are listed, separated by commas. For more, `batch` is `multiple (see §3)` and the investigation section gives the count. `product` names both strengths when both are involved.
- **EM deviations**: `batch` lists the batches assembled in the room whose impact was assessed. It is `n/a` when no product impact assessment was needed, e.g. one missed sample at a non-critical location.
- **Dates**: past deviations 2024-01 → 2025-10; eval cases 2025-11 → 2026-01 (they happen "after" the history).
- **History snapshot date: 2025-12-31.** Nothing in a past deviation is dated after it. Closures, extensions and effectiveness checks due later are written as pending, e.g. "the second check is due in February 2026".

## Severity decision table (draft of SOP-002 §5.1–5.2)
The **highest applicable rule wins**. Every severity label in the data must map to one rule below.

| Rule | Severity | Applies when |
|---|---|---|
| C1 | critical | A defect that can harm a patient or cause a dose failure (activation, dose, needle, container integrity) **reached or may have reached released product**. |
| C2 | critical | A mix-up of strength, product or labelling in **released** product. |
| C3 | critical | Deliberate falsification of GMP data. |
| C4 | critical | Loss of batch traceability in released product. |
| M1 | major | An OOS test result, or OOS product, component or labelling, or an in-process defect rate above the action limit — **contained before release**. |
| M2 | major | Measuring equipment was out of tolerance as found, and its results were used for a GMP decision (no released product affected). |
| M3 | major | An EM action limit was exceeded, or EM data is invalid or missing for a critical location or for more than one sampling round. |
| M4 | major | An unvalidated method, process or rework was used, or an automated inspection was bypassed. |
| M5 | major | Non-conforming material was found **after it was used** in production. |
| M6 | major | A GMP record or data item cannot be attributed, is lost, or cannot be reconstructed; or a time-out-of-refrigeration (TOR) or storage temperature limit was exceeded or not monitored. |
| M7 | major | Line clearance failure: previous-batch material was found **after the next batch started**, and was contained. |
| m1 | minor | A GDP or procedural error with no impact on product or data integrity. |
| m2 | minor | An EM alert limit was exceeded, but the action limit was not reached. |
| m3 | minor | Equipment was used past its due date but was within tolerance as found; or a gap in calibration paperwork with no impact on results. |
| m4 | minor | Non-conforming material was detected at incoming inspection and quarantined before use. |
| m5 | minor | A defect or error was caught by an in-process control (vision system, QA verification, retest), with no product impact. |
| m6 | minor | Missed or invalid EM samples at non-critical locations, within a single sampling round. |
| m7 | minor | An environmental excursion where the product stayed within its validated limits and TOR budget. |
| E1 | escalation | **Repeat**: the same failure mode **and** the same root cause as a deviation dated **within the previous 12 months** → one level higher (the earlier CAPA was not effective). A similar event with a different root cause is not a repeat. |
| E2 | escalation | If unsure between two levels, classify the higher one until the investigation confirms. |

## Root-cause categories (draft of SOP-003 §5.3)
| 6M | Covers |
|---|---|
| Man | An individual's performance (attention, slips, deliberate acts) or training/qualification status (SOP-013), **including setting up or calibrating equipment wrongly** (zeroing, levelling, trigger settings, machine settings) **and using equipment past its calibration due date** (the user must check the status label before use). The records show who did it, so the error is traceable to a person. |
| Machine | Production, test and monitoring **equipment**: tooling, automation, sensors, software, data loggers |
| Method | The **written** procedure, work instruction, checklist, template or process design |
| Material | Components, consumables, culture media, supplier quality |
| Measurement | The test instrument or reference standard **itself**: drift, wear, out of tolerance as found, inadequate accuracy ratio or uncertainty |
| Environment | Facility and utilities (HVAC, lighting, building, water leaks), room temperature, humidity and particles, weather |

Tie-break rules, applied in order (the first one that fits decides):
1. **Instruments and machines:**
   - A person set up or calibrated an instrument or machine wrongly, or used it past its calibration due date → **Man**.
   - The instrument itself was inaccurate (drift, wear, out of tolerance as found, inadequate reference) → **Measurement**.
   - The instrument or machine *stopped working* or wore out (crash, dead battery, worn part) → **Machine**.
2. **Facility vs equipment:** facility and utility systems (HVAC, lighting, building) → Environment, even when the cause is a breakdown. Production and monitoring equipment, including its sensors and software → Machine.
3. **Supplier:** a defect made by the supplier → Material.
4. **Procedure vs person:** if the written procedure was missing, wrong or allowed the error → Method. If the procedure was adequate and the person did not follow it, or was not trained or qualified for the task → Man.

## SOP set and planned outlines
All SOPs have sections 1–8 as above. The planned `§5.x` subsections are:

| ID | Title | Key §5 subsections |
|---|---|---|
| SOP-001 | Deviation Management | 5.1 Detection and reporting (1 working day) · 5.2 Immediate actions and containment · 5.3 Classification (→ SOP-002) · 5.4 Investigation and timelines (minor 15 d, major/critical 30 d) · 5.5 Impact on other batches · 5.6 CAPA (→ SOP-004) · 5.7 Closure and QA approval · 5.8 Trending |
| SOP-002 | Deviation Classification | 5.1 Severity decision table · 5.2 Escalation rules · 5.3 Reclassification · 5.4 Notification of critical deviations and recall assessment |
| SOP-003 | Root Cause Investigation | 5.1 Team · 5.2 Data gathering · 5.3 6M categories and tie-break rules · 5.4 5 Whys · 5.5 Human error · 5.6 Most probable root cause / root cause not identified · 5.7 Report |
| SOP-004 | CAPA Management | 5.1 Correction vs corrective vs preventive action · 5.2 CAPA plan · 5.3 Effectiveness check · 5.4 Extensions · 5.5 Closure |
| SOP-005 | Good Documentation Practice and ALCOA+ | 5.1 ALCOA+ principles · 5.2 Contemporaneous recording and late entries · 5.3 Corrections · 5.4 Electronic records, unique logins, audit trail · 5.5 True copies · 5.6 Thermal-paper printouts · 5.7 Data integrity breaches |
| SOP-006 | Incoming Inspection | 5.1 Receipt and quarantine · 5.2 Sampling and AQL · 5.3 Skip-lot and supplier status · 5.4 Measuring equipment · 5.5 Storage conditions · 5.6 Non-conforming material and supplier corrective action · 5.7 Release |
| SOP-007 | Autoinjector Assembly | 5.1 Line start · 5.2 Component feeding · 5.3 Time out of refrigeration (TOR budget) · 5.4 In-process controls and defect limits (alert 1 %, action 2 %) · 5.5 Rework · 5.6 Stoppages · 5.7 Reconciliation |
| SOP-008 | Functional Testing | 5.1 Sampling · 5.2 Conditioning (18–25 °C, ≥ 4 h) · 5.3 Activation force 8–20 N · 5.4 Injection time ≤ 10 s (1.0 mL) / ≤ 15 s (2.25 mL) · 5.5 Dose accuracy ±5 % gravimetric · 5.6 Needle extension 5.0–7.0 mm · 5.7 Test environment · 5.8 OOS handling · 5.9 Reporting and rounding |
| SOP-009 | Packaging and Labelling | 5.1 Material issue and label reconciliation · 5.2 Changeover and label roll removal · 5.3 Coder set-up and first-off check · 5.4 Camera checks (never disabled without QA) · 5.5 Shipper label templates · 5.6 Cold-chain transfer · 5.7 Release of packed goods |
| SOP-010 | Line Clearance | 5.1 When required · 5.2 Checklist scope (reject bins, accumulation tables, under conveyors) · 5.3 Operator clearance + QA verification · 5.4 Lighting and torch check · 5.5 No start before sign-off · 5.6 Checklist update after line changes |
| SOP-011 | Environmental Monitoring | 5.1 Room classification (ISO 8 assembly) · 5.2 Sampling plan, critical vs non-critical locations · 5.3 Methods (particle counter 28.3 L/min ±5 %, settle plates 4 h, contact plates) · 5.4 Alert and action limits · 5.5 Media growth promotion · 5.6 Excursion handling · 5.7 Trending |
| SOP-012 | Equipment Calibration | 5.1 Inventory and criticality · 5.2 Intervals, labels, maintenance system · 5.3 As-found / as-left and tolerance · 5.4 External labs, uncertainty, accuracy ratio ≥ 4:1 · 5.5 Overdue equipment · 5.6 Out-of-tolerance impact assessment · 5.7 Monitoring devices and data loggers |
| SOP-013 | Personnel Training and Qualification | 5.1 Training matrix · 5.2 Read-and-understand vs practical · 5.3 Qualification for critical tasks · 5.4 Retraining after deviations · 5.5 Records |

## Past deviations — planned matrix (50)
**Targets** (met exactly):
- Severity: 24 minor, 19 major, 7 critical.
- 6M: Man 11, Method 9, Machine 8, Material 8, Measurement 6, Environment 8. Man is larger because set-up errors and overdue-equipment use count as Man.
- Areas: 6 each, except assembly and functional testing with 7 each.

| ID | Date | Area | Sev | 6M | Rule | Gist |
|---|---|---|---|---|---|---|
| DEV-2024-001 | 2024-01-15 | incoming_inspection | minor | Material | m4 | Plunger-rod lot: moulding flash above drawing limit on 2/125 AQL samples; lot rejected at receipt |
| DEV-2024-002 | 2024-01-30 | documentation | minor | Man | m1 | Hourly in-process check written up 2 h late, not marked as a late entry |
| DEV-2024-003 | 2024-02-13 | assembly | minor | Machine | m5 | Repeated rear-housing feeder jams on Line 2; jammed units auto-ejected |
| DEV-2024-004 | 2024-02-28 | functional_testing | minor | Man | m5 | Analyst did not zero the force-test fixture before a series; retest after zeroing within spec |
| DEV-2024-005 | 2024-03-12 | environmental_monitoring | minor | Environment | m2 | Particle alert limit exceeded in ISO 8 assembly room; airlock door closer failed, pressure cascade lost |
| DEV-2024-006 | 2024-03-26 | calibration | minor | Measurement | m5 | Lab thermometer read +0.6 °C against the reference at its pre-use check (tolerance ±0.5 °C); withdrawn before use |
| DEV-2024-007 | 2024-04-09 | line_clearance | minor | Method | m1 | Clearance done with superseded checklist (v3 instead of v4); changes were editorial |
| DEV-2024-008 | 2024-04-23 | packaging | minor | Machine | m5 | Carton coder smeared lot/expiry on 40 cartons; all rejected by camera |
| DEV-2024-009 | 2024-05-07 | functional_testing | major | Material | M1 | Activation force OOS (22.4 N, limit 8–20 N) at IPC; spring lot with high spring rate |
| DEV-2024-010 | 2024-05-22 | assembly | major | Man | M6 | Trays not returned to cold room during long break; TOR budget exceeded by 35 min |
| DEV-2024-011 | 2024-06-05 | calibration | major | Measurement | M2 | Dose-accuracy balance out of tolerance at quarterly calibration; 4 unreleased batches assessed |
| DEV-2024-012 | 2024-06-19 | line_clearance | minor | Man | m5 | Loose plunger rod from previous batch found by QA verification before start |
| DEV-2024-013 | 2024-07-03 | packaging | critical | Method | C2 | Leftover 2.25 mL label roll used on a 1.0 mL batch after changeover; found at distribution centre |
| DEV-2024-014 | 2024-07-17 | environmental_monitoring | major | Man | M3 | Settle plates exposed 2 h instead of 4 h for one week by newly trained technician |
| DEV-2024-015 | 2024-08-01 | incoming_inspection | minor | Method | m1 | Inspection done against superseded drawing revision; inspected dimension unchanged |
| DEV-2024-016 | 2024-08-15 | documentation | major | Method | M6 | Shared login on functional-testing PC; results cannot be attributed to an analyst |
| DEV-2024-017 | 2024-08-29 | assembly | major | Machine | M1 | Cap-crimping station misaligned by a worn guide bearing; 6.8 % loose needle-shield removers (action limit 2 %), all rejected |
| DEV-2024-018 | 2024-09-12 | functional_testing | minor | Environment | m5 | Lab at 26.1 °C, above 18–25 °C test condition; retest consistent |
| DEV-2024-019 | 2024-09-26 | calibration | minor | Measurement | m3 | External calibration certificate of the injection-time tester gave as-found results only as "pass"; lab supplied values, all in tolerance |
| DEV-2024-020 | 2024-10-10 | packaging | minor | Material | m5 | Patient leaflet lot with faint print on one panel; legible; supplier complaint raised |
| DEV-2024-021 | 2024-10-24 | line_clearance | major | Method | M7 | Reject bin of new vision station not on checklist; 6 previous-batch units found during next batch |
| DEV-2024-022 | 2024-11-07 | environmental_monitoring | minor | Method | m6 | One non-critical EM location skipped after a layout change; sampling plan not updated |
| DEV-2024-023 | 2024-11-21 | documentation | critical | Man | C3 | Functional test results recorded without the tests being performed |
| DEV-2024-024 | 2024-12-05 | incoming_inspection | minor | Man | m3 | Inspector used a calliper 5 days past its due date at incoming; as-found in tolerance |
| DEV-2025-001 | 2025-01-09 | assembly | minor | Environment | m7 | Assembly room at 26 °C for 40 min (HVAC fault); TOR budget not exceeded |
| DEV-2025-002 | 2025-01-23 | functional_testing | major | Machine | M6 | Injection-time tester software froze; 12 results lost, not enough reserve samples to retest |
| DEV-2025-003 | 2025-02-06 | packaging | major | Man | M4 | Technician disabled label-presence camera after false rejects; 25 min uninspected |
| DEV-2025-004 | 2025-02-20 | calibration | critical | Measurement | C1 | Force-tester load cell +1.8 N out of tolerance; its results released 6 batches |
| DEV-2025-005 | 2025-03-06 | environmental_monitoring | major | Environment | M3 | Settle-plate action limit exceeded in assembly room after HVAC filter change |
| DEV-2025-006 | 2025-03-20 | line_clearance | minor | Environment | m5 | Failed lamp; operator missed a pen under the conveyor, found by QA with a torch |
| DEV-2025-007 | 2025-04-03 | incoming_inspection | major | Material | M5 | Spring lot accepted on CoA under skip-lot; activation force OOS once used in assembly |
| DEV-2025-008 | 2025-04-17 | documentation | minor | Environment | m1 | Ceiling water leak damaged batch record pages; entries legible, true copies made |
| DEV-2025-009 | 2025-05-02 | assembly | critical | Machine | C1 | Spacer-sorting sensor failure; wrong spacer fitted, short needle extension in released batch |
| DEV-2025-010 | 2025-05-16 | functional_testing | minor | Man | m5 | Analyst did not level the dose-accuracy balance before a series; retest on levelled balance within spec |
| DEV-2025-011 | 2025-05-30 | calibration | minor | Measurement | m3 | External certificate for reference weights lacked stated uncertainty; reissued, within requirement |
| DEV-2025-012 | 2025-06-13 | packaging | major | Method | M1 | Shipper labels printed with old storage text (template not updated after change); found at QA review |
| DEV-2025-013 | 2025-06-27 | environmental_monitoring | minor | Measurement | m6 | Particle-counter flow read 26.6 L/min before a round (worn pump) (limit 26.9–29.7); 2 non-critical locations resampled |
| DEV-2025-014 | 2025-07-11 | line_clearance | critical | Man | C4 | Released cases of the next batch contained units of the previous batch; clearance signed unchecked |
| DEV-2025-015 | 2025-07-25 | assembly | major | Method | M4 | Work instruction allowed unvalidated manual re-seating of rear caps; 120 units sent on |
| DEV-2025-016 | 2025-08-08 | functional_testing | major | Method | M4 | Needle-extension test run on units not equilibrated from cold storage; method gap |
| DEV-2025-017 | 2025-08-22 | incoming_inspection | critical | Material | C1 | Pre-filled syringe lot with hairline shoulder cracks accepted on CoA; leaking units in released batch |
| DEV-2025-018 | 2025-09-05 | documentation | minor | Material | m1 | Thermal-paper balance printouts faded within 6 months; values still in electronic system |
| DEV-2025-019 | 2025-09-12 | calibration | major | Machine | M6 | Cold-room data logger battery failed; 3 days without temperature data |
| DEV-2025-020 | 2025-09-19 | environmental_monitoring | major | Material | M3 | Contact-plate lot failed growth promotion after use; 3 days of EM data invalid |
| DEV-2025-021 | 2025-09-26 | packaging | minor | Environment | m7 | Packed shippers left at ambient 50 min before cold-room transfer; within TOR budget |
| DEV-2025-022 | 2025-10-03 | line_clearance | major | Machine | M7 | Gap in conveyor guard rail trapped a unit out of sight; found during next batch |
| DEV-2025-023 | 2025-10-08 | functional_testing | critical | Material | C1 | Incomplete-dose complaint; retained samples 3/60 below 0.95 mL; stopper siliconisation lot |
| DEV-2025-024 | 2025-10-14 | assembly | minor | Man | m1 | Assembly started 10 min before QA signed line clearance; clearance found acceptable |
| DEV-2025-025 | 2025-10-21 | incoming_inspection | major | Environment | M5 | Cartons stored where humidity exceeded limit for 3 days; warped cartons reached packaging |
| DEV-2025-026 | 2025-10-28 | documentation | major | Machine | M1 | Test-PC printer driver dropped the last results column; an OOS value (20.4 N) was missing from the printed report; found at QC review |

**Pinned root causes.** Some eval labels depend on these deviations through the E1 repeat rule, so their causes are fixed now and must not drift when they are written:

| Deviation | Pinned root cause | Eval case that depends on it |
|---|---|---|
| DEV-2025-021 | No staging space in the cold room, so packed shippers wait at ambient | EVAL-021: same cause within 12 months → E1 escalation applies |
| DEV-2024-009 | Wire mix-up at the spring supplier: a coil of thicker wire was used for part of the lot. This is a one-off error, not a process change. | DEV-2025-007, 11 months later: same failure mode, but a different cause (process change), so not a repeat |
| DEV-2025-007 | Supplier spring lot out of spec (supplier process change). Skip-lot was correctly applied: the supplier status was valid. | EVAL-016: there the cause is a supplier status not updated → different cause, not a repeat |
| DEV-2025-022 | A gap in a fixed conveyor guard rail, left by the original installation | EVAL-019: a reject-chute flap stuck by a broken hinge spring → different cause, not a repeat |
| DEV-2025-001 | An HVAC compressor fault; the TOR budget was respected | EVAL-010: chiller capacity insufficient at full production heat load; the TOR budget was exceeded |
| DEV-2025-014 | The operator signed the clearance without checking the accumulation table (the checklist did include it) | EVAL-022: the accumulation buffer is missing from the checklist → Method |

Two deliberate clusters let `search_past_deviations` find related history:
- Spring / activation force: DEV-2024-009 and DEV-2025-007.
- Line clearance gaps: DEV-2024-012, DEV-2024-021, DEV-2025-006, DEV-2025-014 and DEV-2025-022.
