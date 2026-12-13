# Carbon Sense methodology, version 1.1 (`carbon-method/1.1.0`)

Version 1.0 frozen 11 Dec 2026 after four critique passes. Version 1.1 (13 Dec 2026) adds the with/without run for large actions; no number produced by 1.0 changes. This file is the master; the code in `shared/method`, `layers/` and `features/` implements it and the tests check it. A change here needs a new version and a note in `docs/decisions/`.

## 1. What is calculated

Two numbers for every zone and hour, kept in two ledgers that are never added together.

| | Footprint | Impact |
|---|---|---|
| Question | What did the kWh used here carry? | What changes if one more (or one less) kWh is needed here? |
| Kind | Attributional: shares out what was actually emitted | Consequential: compares with what would have happened |
| Test | Adds up exactly to chimney emissions | Agrees with an independent statistical measurement |
| Used for | Reporting, ratings, hourly matching | Savings of a plant, battery or shifted load |

One physical calculation, many rulebooks: reporting rules (GHG Protocol Scope 2, BRSR, CBAM, EU hourly rules for hydrogen, India REC/CCTS, I-REC) are dated layers that read these numbers; they do not change them.

## 2. Symbols

Zones z, hours t (one-hour steps, UTC). Energy in MWh per hour, carbon in kg, intensity in g/kWh (= kg/MWh).

- G(z,k,t): generation of fuel group k. U(z,t): unobserved generation. D(z,t): storage discharge. H(z,t): storage charging.
- F(z,m,t): physical import into z from modelled zone m. X(z,b,t): import from boundary zone b (outside the model). Y(z,t): export to boundary zones.
- C(z,t): consumption, including network losses. In(z,t): everything entering the zone's pool.
- f(k): emission factor. c(z,t): footprint intensity. MER(z,t): marginal emission rate.

## 3. Footprint ledger

**M1 Energy balance.** In = ΣG + U + D + ΣF + ΣX. Out = C + H + exports. Where reported supply is short of reported load, the shortfall is U (never dropped, never hidden): U = max(0, load − reported net supply), and C = In − H − exports. A zone is modelled only if generation is reported in at least 90% of hours, load is reported, and reported supply covers at least 60% of load; otherwise it becomes a boundary zone and the register says why.

**M2 Emissions.** E(z,t) = Σ G(z,k,t) · f(k). Default f(k) = 3.6 × fuel carbon (kg CO2/GJ, IPCC 2006) ÷ assumed efficiency: lignite 1039, hard coal 873, gas 404, oil 753 g/kWh. Plant-specific factors replace defaults when available. Not yet modelled: part-load efficiency and start-up fuel (known gap; ±10% band).

**M3 Tracing across zones (C1 proportional mixing).** Each hour, for all zones together:

  In(z)·c(z) − Σm F(z,m)·c(m) = E(z) + U(z)·fU(z) + D(z)·k(z) + Σb X(z,b)·cb

a linear system (diag(In) − F)·c = b with exactly one solution. Every kWh leaving a zone (consumed, charged or exported) carries c(z). Loop and transit flows need no special treatment: power passing through a zone mixes in and carries the mix out. cb is the assumed intensity of boundary zone b.

**M4 Storage (C4 one blended account).** Each zone's storage holds deliverable energy S and carbon K. Per hour: discharge at k = K/S; then K ← K − k·D + c·H and S ← S − D + η·H (η = 0.75 round trip, applied on charging, so losses raise the intensity of what comes out: 100 kWh charged at 300 g with 85% efficiency comes out as 85 kWh at 353 g). Discharge beyond the tracked stock is natural inflow (river water) at zero carbon. The window is run twice; the first pass only sets the opening stock.

**M5 To the meter.** C already contains network losses, so c is per kWh at grid level. For a meter reading: c_meter = c ÷ (1 − technical loss share between grid and meter).

**M6 Consumer footprint**, three rulebooks side by side from the same hourly meter data q(t):
- annual: (Σq − annual certificates) × one yearly factor (today's practice);
- hourly location: Σ q(t)·c_meter(t) (the physical answer);
- hourly market: matched kWh at the contracted plant's intensity, the rest at the residual mix. Matched kWh in an hour = min(consumed, plant generated, and, where the plant is in another zone, what physically arrived from that zone per M8). Residual mix = (c·energy − claimed carbon) ÷ (energy − claimed energy).

**M7 Conservation test.** Every hour: carbon entering = carbon assigned to consumption + charging + exports. Over the window: carbon in = carbon assigned + change in storage carbon. The run stops if the hourly relative error exceeds 1e-9. A result that does not conserve is never published.

**M8 Origin.** T = (diag(In) − F)⁻¹ · [diag(G+U+D), X] gives, for each consuming zone, the MWh that originated in each zone. Used for "where did my power come from" and for the physical-delivery limit on cross-border claims.

**"Excess" electricity.** The grid stores nothing: generation equals consumption plus losses every instant. What looks like excess is one of four things, each handled: exports (traced, M3), storage charging (M4), losses (inside C, M5), or curtailment (energy never generated: it has no footprint, but the hours when clean power is being curtailed are hours when the marginal rate should be zero; curtailment data is a known gap).

## 4. Impact ledger

**M9 Marginal emission rate. Reference algorithm: constrained marginal tracing.**
1. *Learn response shares.* Zone need N = C − wind − solar. For each supply component y of zone z (each fuel group, unobserved generation, net storage discharge, net import from each neighbour), share s(y) = Σ ΔN·Δy ÷ Σ ΔN², from hourly changes over the window. Wind and solar are set to zero (they do not respond), negatives are clipped, shares are normalised to 1. Because the energy balance closes, the raw shares sum to exactly 1 (checked).
2. *Constrain by hour.* A component cannot respond upward when it is within 2% of its observed maximum, or when it is a slow fuel (nuclear, lignite, hard coal) that is offline; a border cannot when the net flow is at its observed limit; storage cannot when empty. Downward likewise at the minimum. Remaining shares are renormalised.
3. *Solve all zones together.* MER(z) = Σk s(z,k)·f(k) + s(z,U)·fU + Σb s(z,b)·cb + Σm s(z,m)·MER(m) + s(z,storage)·Λ(z,t+1) + s(z,reservoir)·V(z). A zone that leans on imports inherits its neighbours' marginal rates.
4. *Storage and reservoirs, backward in time.* Energy taken from storage now is energy not available later, so it is valued at what it would have displaced when released: Λ(z,t) = r·MER(z,t) + (1 − r)·Λ(z,t+1), with r the share of the stock released that hour, solved from the last hour backward. Reservoir hydro is valued at the zone's window-mean marginal rate V(z) (C6), found by iteration.

Outputs: MER-up (one more kWh needed, or a plant absent), MER-down (one less kWh needed), and the same-hour rate that values storage at zero (shown so the effect of storage is visible).

*Audit (independent of steps 2 to 4).* Pooled regression over all zones: change in total emissions on change in total wind+solar and total load, at 1, 6 and 24 hours. The 24-hour figure captures storage and hydro shifting within the day and is compared with the reference rate; the 1-hour figure with the same-hour rate.

**M10 Savings (impact statements).**
- Plant: Σ generation(t)·MER-up(t) − own emissions. A clean kWh made in a surplus hour saves little; the same kWh in a coal-marginal hour saves a lot. Savings fall as the grid gets cleaner, and the hourly rate shows it.
- Storage: Σ discharge·MER − Σ charging·MER. Can be negative (charging on coal, discharging onto gas).
- Shifted load: kWh × (MER-down in the hour left − MER-up in the hour entered).
- Large actions (above 1% of zone demand, C8) use the with/without run, not rate × quantity: the change in need is placed step by step on the components that respond in the zone. Plant groups and borders take their share only up to their remaining headroom (their observed range in the window, with the same thresholds as M9 step 2), and storage only up to the largest net discharge or charge seen in the window; what a component cannot take is offered to the others. Two components have no observed range and are not capped: unreported generation and flows from outside the model. The share of the action placed on them is reported with every result (`share_on_uncapped_components`); the part met by imports becomes extra need in the neighbour, and so on until everything is placed. Stored energy is valued at Λ, reservoir water at V. For a small action no limit binds and the result equals rate × quantity (tested; the exception is the single hour in which a zone's storage is at its window maximum). The share that ran into limits, and the share that could not be placed within any observed headroom, are reported with the result.

**M11 Long-run (build margin).** A new plant also changes what gets built or retired. Not in v1.0. Planned: combined margin on the CDM pattern (operating margin from M9, build margin from the most recent capacity additions), reported separately and labelled as scenario-dependent.

## 5. Uncertainty and gaps

**M12 Range.** Every footprint is computed three times: low (factors −10%, unobserved generation at zero, boundary intensities −50%), central, and high (factors +10%, unobserved generation at the zone's fossil mix, boundary +50%). The published range is low to high; confidence grade from its relative width: A under 10%, B under 20%, C under 35%, D under 60%, else E.

**Gap policy.** A missing value is filled by the best available step of this ladder: measured → reported → modelled → shaped from statistics → assumed default; each step down widens the range; nothing is filled silently. The public gap register lists every zone's status, tier, range and grade, every assumed number with its basis, and every known gap with what it affects and what would close it. Anyone can send a better source.

Data tiers: A metered per unit, hourly or finer; B measured per zone and fuel, hourly; C modelled; D annual statistics or assumed default.

**M13 Record.** Each published result carries method version, window, sources with file hashes, state (preliminary → final; corrections are restatements, a final record never changes) and its own SHA-256, appended to a hash-chained log. Same inputs and method version give the same output bit for bit.

## 6. Fixed conventions

C1 proportional mixing at each zone. C2 one-hour steps. C3 headline is direct combustion CO2; lifecycle shown beside it. C4 storage keeps one blended carbon account. C5 unobserved generation takes the zone's observed generation intensity that hour; band from zero to the fossil mix. C6 energy left in storage or reservoirs at the end of the window is valued at the zone's mean marginal rate. C7 one reference algorithm sets impact; the pooled estimate only audits it. C8 actions above 1% of zone demand need a with/without run. C9 preliminary, then final; corrections are restatements. C10 impact is never netted against footprint.

## 7. Critique pass 4 (what changed from v2)

| Critic | Objection | Outcome |
|---|---|---|
| Grid operator | A merit-order model needs plant costs and outages nobody publishes; you would be guessing dispatch | Reference algorithm now learns response from observed behaviour; cost model dropped for v1.0 (decision note) |
| Auditor | Two candidate algorithms means the answer depends on who picks | One reference algorithm (C7); the other only audits |
| Coal plant owner | Filling unreported generation with a fossil factor blames us for someone's missing data | C5 is now neutral (zone's observed mix); fossil mix is only the upper bound |
| Regulator | Per-country regressions swing wildly for small countries | Rejected as an output; pooled audit only |
| Buyer | How good is the number for my country? | Range and grade per zone, published |
| Statistician | A range from ±10% factors is not a confidence interval | Stated as a bounding range, not a probability; closes with plant-level data |
| Hydro operator | Reservoir water is storage, you treat it as generation | Valued at the window-mean marginal rate for now; listed as a gap |
| Everyone | What do you not know? | Gap register built into every run |

## 8. Test on real data (27 zones, 1 to 30 November 2026)

Sources: Energy-Charts for 26 continental zones; Elexon for Great Britain (added 12 Dec 2026, which closed the "United Kingdom not modelled" gap).

- Conservation: worst hourly error 6.0e-16. Carbon in 58,608 kt = assigned 58,598 kt + storage change 10 kt.
- System average 211 g/kWh generated. Germany produced at 374, consumed at 362 (range 306 to 416); France 36/41; Poland 628/607; United Kingdom 194/183; Switzerland 30/61.
- Marginal: 288 g/kWh (up), 193 same-hour. Audit: 172 ± 4 at 1 hour, 236 ± 11 at 6 hours, 312 ± 23 at 24 hours. The reference rate is 1.0 standard errors from the 24-hour audit.
- Gaps: 2.7% of supply is not reported by the sources (Ireland 25%); Denmark could not be modelled; grades C 20 D 5 E 2, none A or B.
- With 26 zones and one source (v1.0's first run) the figures were: average 213, marginal 274, audit 285 ± 22.

### Three-month check (September to November 2026)

The same code was run on three separate months (`services/research/three_month_check/results.md`). Carbon balanced exactly in each. The marginal rate from the reference algorithm was 327, 317 and 288 g/kWh against an observed 24-hour response of 359 ± 22, 351 ± 21 and 312 ± 23: within the audit's error each month, but below it every time (7 to 10%). This bias is stated wherever the marginal rate is quoted until a method change closes it.

## 9. Limits to state whenever a number is quoted

One node per country (no congestion inside a zone). Default factors per fuel, not per plant. One month of history for learned shares. Boundary zones at assumed intensities. Curtailment not observed. In the EU, the emissions cap means a tonne avoided in power may be emitted elsewhere under the same cap over time (the "waterbed"); the impact number is the physical short-run effect, not a statement about the cap. Preliminary data.
