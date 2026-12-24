# The page's look: Copper busbar (13 Dec 2026)

Vivek asked for his design skills to be applied to every app, with rendered options before any new look, and ruled out dark with gold and cream or parchment. Three options were rendered on the real opening screen (Control room, Meter ledger, Copper busbar). He chose the recommended one, Copper busbar.

What follows from it:
- `DESIGN.md` at the repository root is the record of the look: colours with their one permitted use, type, the range band as the signature, and the two rejected options.
- Colours, sizes and radii are tokens in `apps/web/tokens.json`. `apps/web/tokens.css` is generated from it and checked for contrast; `style.css` uses only those variables.
- Fira Sans is served from `apps/web/fonts` under the SIL Open Font License. `vercel.json` gains two static routes (`tokens.css`, `/fonts/`). No other host is contacted.
- The page is light only. The earlier automatic dark theme is removed, because copper on a dark page is close to the dark with gold look he rejected. A dark theme needs its own rendered option and his choice first.
- Footprint is drawn in copper and impact in blue everywhere, so the two ledgers never share a colour.

Not changed: any number, the method, the API. Reverse by restoring `apps/web/style.css` from before this change and removing the tokens and fonts.
