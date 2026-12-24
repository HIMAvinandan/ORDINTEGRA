# 02 — Main Parent Chronology Specification

**Version:** 1.0.0 · **Status:** LOCKED

## 1. Role

The parent page is a brief, visually coherent, continuous account of the user's life and activity from the earliest responsibly recordable antecedent to the present. It is the first point of entry and the navigation hub for all deeper chronology work.

## 2. Mandatory content for every period

Each period entry must include:

1. Stable period ID.
2. Title describing the period, not a dramatic or conclusory label.
3. Start date and end date, or an explicit precision/status marker where either is unknown.
4. Duration, or an explicit statement that it is not yet determinable.
5. A concise description of the activity, development or event sequence.
6. The period's significance to the overall chronology.
7. Status of the account and evidence.
8. Link to the relevant branch timeline, or an explicit “planned / not yet created” status.

## 3. Chronological coverage

- Begin with the earliest antecedent relevant to the user's personal chronology, including prospective or pre-birth accounts where the user has identified them.
- Keep prospective conception, biological conception, fertilisation, birth, registration and later identity records distinct.
- Continue through early life, formation, education, research, work, projects, institutional development, publications, engagements and present activity where applicable.
- Include periods of inactivity, interruption, transition or overlapping work when they materially explain the chronology.
- Do not omit a known period merely because its exact date is unresolved; include it with an explicit uncertainty marker.
- Do not manufacture a neat sequence where the evidence indicates concurrent, recurring or discontinuous activity.

## 4. Date and duration representation

- Store full known dates in ISO 8601 format (`YYYY-MM-DD`).
- Where only a year or broader range is known, preserve that precision; do not invent a month or day.
- Use “date not established”, “approximate”, “reported”, “disputed” or “ongoing” where appropriate.
- Calculate a numeric duration only when the start and end basis support it. State whether endpoints are inclusive where that affects the result.
- If an activity recurs, has interruptions or runs concurrently with another, represent those intervals rather than collapsing them into one misleading duration.
- An ongoing period must show the date through which it has been reviewed.
- Never calculate duration from an unverified start date or an assumed end date.

## 5. Summary length and detail placement

- Parent entries are concise summaries, normally one short paragraph.
- Detailed event sequences, technical definitions, source quotations, evidence assessments and extended significance analysis belong in branch timelines or detail pages.
- The parent may include a small number of milestones where needed to make the continuous story intelligible.
- Do not turn the parent into a second copy of the branch timelines.

## 6. Page identity, attribution and descriptions

Every parent page and every major content block must have:
- a unique page or block anchor;
- a non-empty block attribution identifying the responsible author/source;
- a concise page description for search indexing;
- a concise social/share description;
- an internal summary explaining the page's scope and role.

No attribution field may be left empty. If a source or authorship is unresolved, state “attribution unresolved” rather than omitting the field or guessing.

## 7. Parent page design and navigation

- Maintain the ORDINTEGRA visual standard defined in specification 06.
- Display periods in chronological order, with clear dates/duration and readable short summaries.
- Link each period to its branch or show its planned status.
- Provide clear routes to the Branch Register and governing specifications.
- Keep navigation stable and accessible on desktop and mobile.

## 8. Updates

A parent entry is updated only when new information materially changes the overview, period boundaries, duration, significance, evidence status or branch destination. Minor detail additions belong in the appropriate branch/detail page.
