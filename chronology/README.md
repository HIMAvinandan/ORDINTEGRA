# ORDINTEGRA — Personal Chronology

**Status:** Governing index  
**Canonical parent:** [Personal Chronology](index.html)  
**Canonical branch:** `main`  
**Specification status:** Locked; amendments require the approval and change-control process defined in the specifications.

## Purpose

The chronology is the continuous parent record of HIM Dr. Avinandan Manjit Roy I's life and activity, beginning at the earliest point that can responsibly be recorded and continuing to the present. It is not a general world-history timeline. External historical, scientific and technological events are included in focused child timelines only where they provide necessary context or significance to the personal chronology.

## Architecture

1. **Main-branch parent page** — `index.html`; concise, continuous, chronological account of the user's periods of life and activity, including dates, durations, short descriptions and links to detailed timelines.
2. **Branch timelines** — one focused timeline per important duration or subject-period, maintained on its own branch. A branch may include relevant antecedents or consequences outside the parent period it principally examines.
3. **Event/detail child pages** — individual event, technical, evidentiary or significance pages linked from the relevant branch timeline. These may have further specialised pages where the detail warrants it.

## Main-branch contents

- `index.html` — parent chronology.
- `README.md` — this structure and navigation guide.
- `BRANCH-REGISTER.md` — authoritative register of branch timelines and their verified locations.
- `specifications/` — locked architecture, content, page, branch, event and maintenance requirements.
- `templates/` — reusable branch and event-page source templates.

## Governing specifications

Read and apply all documents in [specifications/](specifications/README.md). The specifications are normative and apply to every timeline and child page in this system. A page is not conformant merely because it renders successfully.

## Current completion state

The parent page and governing specifications are established on `main`. The period summaries are an initial framework based only on information currently available. Dates, durations and specific milestones that have not yet been established are explicitly marked as pending. No branch timeline is represented as created until its branch and files have been verified and entered in the Branch Register.

## Maintenance rule

The parent page is the stable overview; branches carry depth. Changes to branch detail do not silently rewrite the parent. After review, only a concise and properly attributed summary is integrated into the parent, with the branch destination verified. Do not publish, merge, delete, rename, or materially alter this structure outside the locked change-control procedure.
