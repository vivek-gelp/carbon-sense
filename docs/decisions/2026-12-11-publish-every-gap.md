# Publish every data gap (11 Dec 2026)

Vivek: "If there are gaps in sources how do we address it? Should we not be telling the world about the gaps? This is critical right?"

Decision: yes. Rules:
1. Ladder for a missing value: measured, then reported, then modelled, then shaped from statistics, then an assumed default. Each step down widens the published range. Nothing is filled silently.
2. Every zone carries a status (modelled or not, with the reason), a data tier, a low-high range from bounding runs and a confidence grade A to E from the width of that range.
3. Every assumed number is listed with its basis; known gaps are listed with what they affect and what would close them.
4. Anyone can send a better source; it replaces the default and is credited.
5. A zone with too little data is shown as not modelled, never guessed.

Built in `features/gaps`, written as `gaps.json`, shown on the page under "What we do not know". Today no zone earns A or B because default fuel factors alone carry plus or minus 10%.
