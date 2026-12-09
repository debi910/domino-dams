# Pre-registration: can a map find the emergency-plan blind spot without the river graph?

Written and committed **before any map-baseline number was computed** (Dec 9 2026, ~10:00 PM IST). The commit time of this file is the proof of order. Deviations, if any, are reported as deviations.

## Why
`queries/blind_spot.cypher` finds 192 Low or Significant hazard dams with no Emergency Action Plan in NID ("No" or "Not Required") whose screened failure chain reaches a High-hazard dam. The obvious way to look for such dams without a river graph is a map: list every no-plan dam that has a High-hazard dam nearby. This test measures how well that does.

## Population
NID snapshot 2026-12-08 in `store/domino.rl`, lower 48, dams with coordinates. **No-plan dams**: hazard Low or Significant and `eap` in ('No', 'Not Required'). **High dams**: hazard High.

## Map rules (the baseline; no river graph)
- **M1(R):** a no-plan dam is a candidate if any High dam lies within R km straight line (haversine).
- **M2(R):** M1(R) and the High dam's NID `river` field equals the no-plan dam's (lower case, trimmed, non-empty; "Tr-X" / "Trib to X" / "Tributary to X" normalised to X, as in `domino/snap.py`).
- R in {2, 5, 10, 25} km. **R = 10 km is primary.**

## River truth (not the screen, so the test is not circular)
A candidate pair (no-plan dam U, High dam D within R) is **river-upstream** if the graph has a `FLOWS_TO` path U -> ... -> D of at most 10 hops and at most 150 river km, every hop with `placement >= 1` and `river_km >= 0.1` (same placement rules as the audit; the overwhelm screen is **not** applied). A candidate dam is river-upstream if at least one of its pairs is. The river network itself was checked against 6/6 documented chains and 59,897 re-walked links (README, *How we check the graph*).

## Measures (all R, both rules)
1. Candidates (dams), and candidate pairs.
2. **Precision:** share of candidate dams that are river-upstream of a High dam within R.
3. **Recall of the blind spot:** share of the 192 that the rule lists (with the reached High dam among its within-R High dams, and with any High dam within R).
4. Of the 192, how many are reached only through a chain of 2+ dams.

## Hypotheses and pass rules (R = 10 km)
- **H1 (a map mostly points the wrong way):** M1(10) precision < 50%.
- **H2 (a map misses real cases):** M1(10) lists, with the reached High dam within 10 km, fewer than 80% of the 192.
- **H3 (adding the river name does not fix it):** M2(10) either has precision < 50% or recall (as in H2) < 80%.

## What a result means
A pass says that, for this finding, a straight-line map is a poor substitute for the river graph: it floods a reviewer with dams that cannot reach the High dam, and misses dams that can. A fail is reported in the README with the same prominence as a pass. Neither says anything about whether a dam would actually fail.
