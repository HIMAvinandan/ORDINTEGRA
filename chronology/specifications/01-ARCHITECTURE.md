# 01 — Architecture and Hierarchy

**Version:** 1.0.0 · **Status:** LOCKED

## 1. Governing purpose

The Personal Chronology is a continuous account of the user's own life and activity. It begins with the earliest antecedent that can responsibly be represented, continues through successive periods of life, study, work and development, and reaches the present engagement. It must not be replaced by a general history of the world, a catalogue of unrelated biographies or a list of projects detached from their chronology.

## 2. Three-level hierarchy

### Level 1 — Main parent chronology

- Canonical page: `chronology/index.html`.
- Canonical branch: `main`.
- Function: brief, coherent, continuous overview of the full personal chronology.
- Each period has a stable identifier, chronological position, date/duration status, concise description, significance and a link or explicit planned status for its detailed branch.
- The parent is the authoritative overview; it is not the repository for every supporting detail.

### Level 2 — Branch timelines

- Each significant duration, phase or connected subject-period receives a separate branch.
- Branches focus on a defined period or question, but are **not restricted to the exact start and end boundaries of the main parent period**. They may extend backwards to antecedents or forwards to consequences where that is necessary to explain the period's significance.
- A branch is a focused, detailed chronology, not merely a long essay.
- Each branch identifies the parent period(s) it elaborates and explains any wider temporal scope.
- Branches may overlap where activities were concurrent or where different dimensions of the same period require separate examination.

### Level 3 — Event and specialised detail pages

- Each branch links to individual event pages and, where needed, technical, evidentiary, documentary, contextual or significance pages.
- A detail page addresses one identifiable event, work, record, technical subject or bounded question.
- A detail page may link to a further specialised page only where the additional level materially improves clarity, traceability or navigability.
- Do not create duplicate pages for the same event or subject. Extend the canonical page and cross-link it.

## 3. Canonical path model

Main branch:

```text
chronology/
  index.html
  README.md
  BRANCH-REGISTER.md
  specifications/
  templates/
```

Each branch:

```text
chronology/branches/<period-slug>/
  index.html
  events/<event-id>.html
  technical/<detail-id>.html
  evidence/<record-id>.md
  README.md
```

The branch path is a stable content path. The branch itself is named `chronology/<period-slug>`. If a period requires more than one independent branch, use a distinct, meaningful suffix and register the relationship; do not reuse a branch name.

## 4. Relationship and authority

- The main parent is the canonical overview.
- A branch is authoritative for its own detailed timeline, source links and event relationships.
- A detail page is authoritative for the bounded subject it documents.
- The Branch Register on `main` is the canonical index of branch identity, purpose, status, paths and verified destinations.
- Branch content does not become part of the main branch merely because it exists on a branch. Integration requires review and an authorised main-branch update.
- The main chronology must never link to a guessed, unverified or non-existent page.

## 5. Scope boundaries

The parent chronology concerns the user's own life and activity. Historical persons, scientific discoveries, public events, institutions and technologies are contextual unless a direct and evidenced relationship to a personal period is established. Their own detailed chronology belongs in an appropriate branch or detail page.

## 6. Stable identity

Every period, branch, event and detail page receives a unique permanent identifier. Identifiers are not recycled. Titles, dates and URLs may be refined through controlled maintenance, but the identifier and history of the record remain stable.

## 7. Completeness

The system is considered structurally complete only when:
- the parent spans the whole known chronology through the current anchor;
- each known period is represented or explicitly recorded as awaiting particulars;
- each significant duration selected for elaboration has a registered branch;
- each event requiring individual treatment has a linked detail page;
- all unresolved dates, durations, source gaps and status questions remain visible in the record.
