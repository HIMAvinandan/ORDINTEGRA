# 03 — Branch Timeline Specification

**Version:** 1.0.0 · **Status:** LOCKED

## 1. Branch purpose

A branch timeline provides detailed chronological treatment of an important duration, phase, activity or connected subject. It expands one or more parent periods without being confined to the exact temporal limits of those periods.

## 2. Branch creation

- Branch naming: `chronology/<period-slug>`.
- Create from the current approved `main` head unless a documented exception is authorised.
- Do not create a branch from an unrelated or stale branch.
- Branch directory: `chronology/branches/<period-slug>/`.
- The branch must have a `README.md` stating its scope, parent period IDs, temporal boundaries, owner/attribution, status and current revision.
- Its `index.html` is the branch's detailed timeline.
- Register the branch on `main` as planned, active, review, integrated, superseded or archived. Do not call it active until its files and branch head are verified.

## 3. Temporal scope

Each branch must state:
- its principal focus period;
- the earliest and latest dates it covers, with precision;
- whether it includes antecedents before the parent period or consequences after it;
- why that extended scope is necessary;
- any overlap with other branch timelines.

A branch may be thematic and chronological at the same time. It must still show the sequence and dates of events rather than becoming an undated subject essay.

## 4. Required branch structure

1. Page title, stable branch ID and attribution.
2. Three descriptions: search description, social/share description and internal scope summary.
3. Purpose and scope.
4. Parent period references.
5. Temporal coverage and date-precision statement.
6. Detailed timeline in chronological order.
7. Event significance and relationship to the principal focus.
8. Linked event/detail pages.
9. Evidence and source register.
10. Unresolved questions, gaps and next particulars required.
11. Revision and maintenance record.

## 5. Event treatment

Each event must carry a stable event ID and record the event date separately from:
- the date a document was created;
- the date a document was published;
- the date the claimant learned of or reported the event;
- the date a later investigator reviewed or verified it.

Where the branch includes a public historical event, explain its relevance to the user's period; do not imply a personal connection without evidence.

## 6. Branch-to-parent integration

- A branch may develop independently within its approved scope.
- The parent page is not automatically rewritten by branch commits.
- Once a branch has been reviewed, its parent summary may be proposed for integration on `main`.
- Integration requires an explicit change to the parent page and Branch Register, with source branch and revision recorded.
- A branch remains independently identifiable after integration; do not delete it merely because a summary was integrated.
- Do not merge a branch into `main` without explicit authorisation.

## 7. Cross-branch relationships

Where events or durations overlap:
- preserve the same canonical event ID if the same event is discussed in more than one branch;
- identify the canonical event page;
- use cross-links rather than duplicating the event record;
- explain distinct interpretations or technical perspectives without creating contradictory dates or duplicate identities.
