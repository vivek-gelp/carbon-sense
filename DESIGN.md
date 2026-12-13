# DESIGN.md — Carbon Sense

Status: accepted 2026-12-13 (Vivek chose "C, Copper busbar" from three rendered options)
Applies to: the public page in `apps/web`

## Feel
Plain, exact, checkable, industrial. A measurement sheet from a substation, not a climate campaign. It must never feel like an "eco" brand (leaves, green gradients), a dark trading dashboard, or a premium template (dark with gold, cream or parchment: both rejected by Vivek on 2026-12-13).

## Signature
The range band. Every figure that has a low to high range draws it as a copper band on a thin rule with a dark tick at the figure, all to one shared scale. It appears in the zone table, in the gap register and as the shaded area of the hourly chart. The published gaps are the product, so the uncertainty is drawn, not footnoted.

## Colour tokens (with intended use)
Light theme only. Values live in `apps/web/tokens.json`; `apps/web/tokens.css` is generated from it.

| Token | Light | Use for | Never use for |
|---|---|---|---|
| color.surface.default | #f4f5f5 | page background | |
| color.surface.raised | #ffffff | panels, tables, inputs, chart | |
| color.surface.sunken | #e9ebeb | selected row, hover on navigation | large areas |
| color.text.default | #1a1b1b | body text and every number | |
| color.text.muted | #4a4d4d | secondary text, units, axis labels | text smaller than 12 px |
| color.text.link | #804115 | links | headings |
| color.border.subtle | #d0d3d3 | dividers (decorative) | the only boundary of a control |
| color.border.control | #727777 | input and button boundaries, table header rule | |
| color.border.focus | #1f5fa8 | focus ring | anything else |
| color.action.primary | #a2551f | the one primary action per area | headings, decoration, more than one button per area |
| color.on-action.primary | #ffffff | text on the primary action | |
| color.data.range | #a2551f | range band; footprint line in the chart | impact figures |
| color.data.range-fill | #f6ccb4 | range area in the chart | backgrounds of panels |
| color.data.impact | #1f5fa8 | impact (marginal) line in the chart | footprint figures: the two ledgers never share a colour |
| color.status.warning / warning-surface | #5c4300 on #fff1cc | stale-data banner only | ordinary notes |
| color.status.danger / danger-surface | #9a1c13 on #fde8e6 | error messages | |

Verified pairs (2026-12-13, `tokens_build.py`, WCAG 2.2 AA): all 18 declared and inferred pairs pass, including white on copper 5.45:1, muted text on page 7.9:1 or better, control border on page 4.16:1. Chart pair copper and blue checked with the dataviz palette validator: colour-blind separation 21.0, contrast against white above 3:1 for both.

## Type
| Role | Family | Size / line height | Weight | Notes |
|---|---|---|---|---|
| Body | Fira Sans | 16/24 | 400 | never below 16 px for running text |
| Small (labels, table heads) | Fira Sans | 14/21 | 400 or 600 | |
| Heading 1 | Fira Sans | 28/34 | 700 | |
| Heading 2 | Fira Sans | 22/28 | 700 | |
| Lead figure | Fira Sans | 40/44 | 700 | one per summary panel |
| Numeric data | Fira Sans | as body | 400 | tabular numerals |

Fallback stack: `"Fira Sans", system-ui, sans-serif`. The font files are served from `apps/web/fonts` (SIL Open Font License, text in `fonts/OFL.txt`); nothing is fetched from another host. Latin subset checked with fontTools on 2026-12-13: en dash, ×, ±, …, · and accented Latin are present; subscript two is not, so the page writes "CO2".

## Space and density
Scale 4, 8, 12, 16, 24, 32, 48 px. Comfortable density. Sections are separated by 48 px. Notes are capped at 60 characters a line.

## Shape and elevation
Radius 13 px for panels, tables and controls; 8 px for the chart tooltip. No shadows: raised surfaces are white on the grey page with a 1 px divider.

## Motion
None, apart from the browser's smooth scroll to the chart when a zone row is chosen.

## Components
- Figures sit together in one divided panel, not in separate cards. The first figure of the system summary is the lead figure.
- Tables are plain sheets with a 2 px header rule. On phones the narrow tables turn each row into a labelled block; the zone table scrolls sideways with the zone name fixed.
- One copper button per area. Other controls are white with a grey boundary.
- The status line under the title is neutral; it turns to the warning colours only when the data is stale.

## Accessibility minimums
WCAG 2.2 AA. Controls are 48 px high. Focus ring 3 px blue. The range band is decorative (the numbers beside it carry the values) and is hidden from screen readers. Forced-colours mode draws the band in the text colour. Not tested: a real phone, a screen reader.

## Do / Don't
| Do | Don't | Why |
|---|---|---|
| Draw the range beside any figure that has one | Show a bare figure when a range exists | never fill a gap silently |
| Keep copper for the action and the range | Colour headings or panels copper | one meaning per colour |
| Keep footprint copper and impact blue | Swap or merge them | the two ledgers are never mixed |
| Add a dark theme only after Vivek sees it rendered | Derive one automatically | copper on dark reads as dark with gold, which he rejected |

## Allowed clusters
<!-- design-skills:allowed-clusters -->

## Rejected directions
<!-- design-skills:ledger -->
### Control room (2026-12-13)
- axes: surface=mid; neutral=cool; accent_hue=azure; accent_strategy=two-hue; type_genre=condensed-display-sans; shape=round; layout=card-feed; density=default
- look: cool grey page, substation blue action, green range bands, condensed numerals, rounded cards
- why rejected: Vivek chose Copper busbar; no reason given against this one

### Meter ledger (2026-12-13)
- axes: surface=mid; neutral=true; accent_hue=none; accent_strategy=mono-status; type_genre=serif-text-sans; shape=sharp; layout=task-stepper; density=comfortable
- look: neutral grey page, ink only, serif headings, square corners
- why rejected: Vivek chose Copper busbar; no reason given against this one

## Decision log
| Date | Decision | Reason | Source |
|---|---|---|---|
| 2026-12-13 | No dark with gold, no cream or parchment | Vivek rejects both looks | user instruction |
| 2026-12-13 | Seed A's warm mid surface was moved to a cool grey before showing | a warm mid surface read close to parchment | Claude, deal counter 0 kept |
| 2026-12-13 | Look C, Copper busbar | Vivek: "go with the recommended picks" | user choice |
| 2026-12-13 | Light theme only; the earlier automatic dark theme is removed | copper on a dark page would read as dark with gold; a dark theme needs its own rendered option first (assumption, to confirm) | Claude |
| 2026-12-13 | Fonts served from the repository, not a font host | no visitor data to third parties; works offline | Claude |
