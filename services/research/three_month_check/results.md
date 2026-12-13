# Three-month check, September to November 2026 (run 13 Dec 2026)

Same code, same constants, three separate months (720 hours each; October is its first 30 days). Sources: Energy-Charts and Elexon, fetched 12 and 13 Dec 2026.

| | 2026-09 | 2026-10 | 2026-11 |
|---|---|---|---|
| Zones modelled | 28 | 28 | 27 |
| Conservation residual | 5.6e-16 | 5.0e-16 | 6.0e-16 |
| Average, g/kWh | 176 | 187 | 211 |
| Marginal (reference algorithm), g/kWh | 327 | 317 | 288 |
| Marginal, same hour only, g/kWh | 223 | 201 | 193 |
| Audit: observed 24 h response, g/kWh | 359 ± 22 | 351 ± 21 | 312 ± 23 |
| Grades | B 1, C 16, D 7, E 4 | B 1, C 19, D 5, E 3 | C 20, D 5, E 2 |
| Germany consumed (range) | 298 (255 to 349) | 309 (262 to 356) | 362 (306 to 416) |
| France consumed (range) | 21 (19 to 26) | 26 (23 to 30) | 41 (37 to 47) |
| Poland consumed (range) | 528 (473 to 583) | 576 (517 to 635) | 607 (544 to 670) |
| Spain consumed (range) | 103 (92 to 114) | 108 (97 to 119) | 101 (91 to 112) |
| Italy consumed (range) | 242 (211 to 272) | 243 (212 to 273) | 249 (213 to 286) |
| United Kingdom consumed (range) | 120 (108 to 133) | 121 (108 to 134) | 183 (163 to 202) |
| Germany marginal | 423 | 397 | 336 |
| France marginal | 241 | 240 | 214 |
| Poland marginal | 616 | 629 | 550 |
| Spain marginal | 306 | 313 | 296 |
| Italy marginal | 353 | 335 | 337 |
| United Kingdom marginal | 359 | 367 | 352 |

## What it shows
1. Carbon balances exactly in every month (residual about 5e-16), so the footprint ledger holds outside the month it was built on.
2. The average rises from September to November as solar falls and heating starts. That is the season, not the method.
3. The marginal rate moves the other way (327, 317, 288): with more sun, an extra kWh is more often met by gas and coal that solar had pushed down; in November more of the response is hydro and imports.
4. The reference algorithm sits below the independent 24-hour audit in all three months, by 24 to 34 g/kWh (7 to 10%). Each month alone is within about one and a half standard errors, but the same sign three times is a pattern, not noise. Recorded as an open item: the learned shares probably under-count the delayed fossil response behind storage and reservoir hydro. No constant was changed on this evidence; a fix would be a method change with its own decision note.
5. Denmark is published by the source for September and October but not for November, so the zone count differs. The gap register shows it.
6. Grades do not improve with more months: the bands come from default emission factors, not from missing hours. Plant-level factors are what would move zones to A or B.
