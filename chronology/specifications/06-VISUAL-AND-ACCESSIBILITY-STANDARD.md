# 06 — Visual and Accessibility Standard

**Version:** 1.0.0 · **Status:** LOCKED

## 1. Design reference

The chronology must match the established ORDINTEGRA site language observed in the repository's `Usualty` branch `index.html`, without copying or replacing that branch's complete site or altering its deployment configuration.

The visual reference includes:
- deep navy and blue-grey background;
- gold and warm ivory highlights;
- muted blue-grey secondary text;
- restrained dark panels and thin borders;
- serif editorial body and display typography;
- system sans-serif for compact labels, metadata and controls;
- generous spacing, fine separators and understated gold accents;
- responsive, single-column behaviour on narrow screens.

## 2. Colour and typography

Use the established design tokens unless a documented, approved refinement is made:
- ink: `#101923`;
- panel: `#172431`;
- secondary panel: `#1d2d3b`;
- gold: `#d8b66a`;
- light gold: `#f1d99a`;
- ivory: `#f5efdf`;
- muted: `#b8c2c8`;
- blue: `#8bbbd1`;
- line: `#53616b`.

Use Georgia/Times-style serif typography for editorial content. Use a system sans-serif for labels, dates, status and technical metadata. Do not introduce unrelated visual systems or decorative clutter.

## 3. Timeline presentation

- The parent uses a clear vertical chronological line with distinct period nodes.
- Each period displays its sequence number, title, date precision, concise account, significance/status tags and duration state.
- Unknown dates or durations must be legible and explicit, not hidden in footnotes.
- Branch timelines may use a denser event sequence but must retain the same design language.
- Event/detail pages may use tables, diagrams or evidence panels where they improve comprehension; retain the shared palette, typography and spacing.

## 4. Responsive layout

- Pages must work on narrow mobile screens and wide desktop displays.
- Avoid fixed widths that cause horizontal scrolling.
- Grid layouts collapse to one column on small screens.
- Timeline lines, nodes, metadata and links remain readable and operable on touch devices.
- Test at narrow mobile, tablet and desktop widths before declaring a page conformant.

## 5. Accessibility

- Use semantic HTML landmarks and a logical heading hierarchy.
- Every page has one primary `h1`; section headings descend in order.
- Provide descriptive link text; do not rely on colour alone to convey status.
- Maintain readable contrast and visible keyboard focus.
- Use meaningful accessible labels for navigation and non-text elements.
- Respect `prefers-reduced-motion`; avoid motion that is required to understand content.
- Keep dates and status readable by assistive technology.
- Do not encode essential content solely in images, icons or colour.

## 6. Technical constraints

- Prefer self-contained HTML/CSS for standalone timeline pages.
- Do not introduce third-party scripts, trackers, fonts or dependencies unless specifically approved and documented.
- No external JavaScript is required for the core chronology.
- Keep HTML valid, escaped and well-formed; use stable IDs for anchors and data IDs for records.
- Links must be checked before release.
