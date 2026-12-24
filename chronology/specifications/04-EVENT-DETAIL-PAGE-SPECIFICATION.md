# 04 — Event and Detail Page Specification

**Version:** 1.0.0 · **Status:** LOCKED

## 1. Purpose

An event/detail page records one identifiable event, document, activity, technical subject or bounded question in sufficient detail to support the branch timeline. It must remain connected to its parent branch and the main chronology.

## 2. Canonical location and identity

- Event pages: `chronology/branches/<period-slug>/events/<event-id>.html`.
- Technical detail pages: `chronology/branches/<period-slug>/technical/<detail-id>.html`.
- Evidence indexes or source notes: `chronology/branches/<period-slug>/evidence/<record-id>.md`.
- IDs are unique, permanent and never recycled.
- A page is not created for a detail that can be handled clearly in an existing page without loss of traceability.

## 3. Mandatory page fields

Every event/detail page must include:
1. Unique ID and descriptive title.
2. Page attribution and source attribution; no empty attribution fields.
3. Search description, social/share description and internal scope summary.
4. Parent branch ID and parent period ID(s).
5. Event date or date-precision status.
6. Date of record/document creation, publication or discovery where relevant.
7. Duration and its calculation basis, where relevant.
8. Concise event statement and fuller description.
9. Significance and relationship to the parent period.
10. Evidence/source list with provenance.
11. Status and unresolved particulars.
12. Links to the parent branch, main chronology and related child pages.
13. Revision history.

## 4. Evidence and assertion categories

Use explicit labels and keep categories separate:
- **Documented fact:** supported by an identified reliable record.
- **Claimant account:** stated by the claimant, not independently verified by that statement alone.
- **Observed record:** what a supplied or inspected record actually contains.
- **Technical explanation:** a description of a process, method or system, with source and limits.
- **Hypothesis:** a proposed explanation not yet established.
- **Inference:** a reasoned conclusion from identified premises; state the reasoning.
- **Allegation:** a claim of wrongdoing or interference not established by the available evidence.
- **Verified finding:** a conclusion supported by an adequate, identified verification process.

Do not convert one category into another through editing, summary or visual presentation.

## 5. Technical and historical particulars

- Define technical terms precisely and courteously.
- Preserve the claimant's intended meaning when correcting terminology; show the original term and the technically preferred term where useful.
- Distinguish what was theoretically possible, experimentally demonstrated, commercially available, accessible to a particular person and actually used at the relevant time.
- Do not project present-day scientific or technological capability into earlier periods.
- Attribute public historical claims to sources; distinguish an individual's contribution from collaborators, institutions, tools and later interpretation.

## 6. Links and navigation

Every detail page must link back to its branch timeline and the main parent chronology. Related pages must link to the canonical record, not create duplicates. A link is added only after the target path and destination have been verified.
