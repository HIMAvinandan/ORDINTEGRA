# 05 — Maintenance, Evidence and Change Control

**Version:** 1.0.0 · **Status:** LOCKED

## 1. Authority and approval

- The user is the approving authority for material changes to this personal chronology.
- No assistant, collaborator or automation may silently change the meaning, attribution, date, duration, evidentiary status or hierarchy of a record.
- Structural changes, branch merges, page deletion, identifier changes, public release or deployment require explicit authorisation.
- A request to create a page does not imply permission to publish or deploy it through a separate publishing mechanism.

## 2. Main/branch separation

- `main` holds the parent chronology, governing specifications, templates and Branch Register.
- Each detailed branch timeline is maintained on its own named branch.
- Branch work must not overwrite unrelated main-branch work.
- Never force-push or rewrite history as a routine maintenance method.
- A branch is not merged merely because it is complete; obtain explicit approval first.
- Main-branch updates are limited to approved parent summaries, links and register changes.

## 3. Evidence and provenance

For each material entry, preserve:
- source identity and exact location;
- source creator/issuer and authority where known;
- event date and document date separately;
- acquisition or access date where relevant;
- original/copy/transcription status;
- integrity or verification notes;
- the specific claim supported and the limits of that support.

Do not invent missing documents, sources, signatures, dates, durations, actors, relationships or mechanisms. Unknown remains unknown.

## 4. Duration maintenance

- Preserve original start/end values and the basis for any calculated duration.
- Recalculate only when a source-supported endpoint changes.
- Record the previous value and reason for correction.
- Use separate intervals for interrupted or recurring activities.
- Allow concurrent periods and cross-cutting activities.
- Keep date precision consistent with the underlying evidence.

## 5. Change log and versioning

Every material update must record:
- date of change;
- page/record IDs affected;
- previous and new state;
- reason and supporting source;
- author/editor attribution;
- approval status;
- commit or revision identifier.

Use semantic versions for the specification set. Content-page versions may use repository commit history plus a visible revision entry where the change is material.

## 6. Review and validation

Before a page is marked complete:
- validate all links and anchors;
- check that all dates and durations are supported and correctly formatted;
- confirm all attribution and description fields are populated;
- confirm evidence categories are not conflated;
- confirm the page conforms to the visual and accessibility specification;
- confirm that the parent, branch, event and register references agree;
- verify the saved file by fetching it from the intended branch after the write.

## 7. Branch register maintenance

The Branch Register on `main` is the sole authoritative index of branch names, focus, status, paths, head revision, parent periods and verified preview/publication links. A branch is not shown as existing until verified. Never use a guessed URL.

## 8. Publication and privacy

- Repository visibility and publication status must be checked before adding sensitive material.
- Do not put passwords, private keys, API secrets, recovery phrases or other credentials in chronology files.
- Avoid unnecessary sensitive personal data, especially information about third parties.
- A private allegation or personal account must be framed accurately and not converted into an established finding.
- Do not claim that a page is deployed, live or publicly viewable unless that state has been verified.

## 9. Lock integrity

This specification set is locked at version 1.0.0. Any amendment must be explicitly authorised and documented. A change that reduces accuracy, traceability, accessibility, evidentiary separation or navigability is not a conforming improvement.
