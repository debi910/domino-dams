# Multi-storm replication: result (pre-registered in eval/PREREG_storms.md, commit 7f88632)

**Verdict: the pre-registered test did not pass.** H1, H2 and H3 all failed. Reported here with the same prominence a pass would have had.

## Events
| Event | Listed | Matched to NID | Included (>= 5) | Source |
|---|---|---|---|---|
| Hurricane Matthew 2016, NC | 19 | 14 | yes | ASDSO Dam Incident Database |
| Burlington County NJ, July 2004 | 17 | 7 | yes | USGS SIR 2006-5096, Table 2 |
| PA/MD flood, June 2006 | 8 | 3 | no | ASDSO |
| NJ, Irene 2011 | 7 | 2 | no | ASDSO |
| WI, June 2018 / Aug 2018 | 3 / 4 | 2 / 4 | no | ASDSO |
| GA Alberto 1994, MI 1986, TX 1990, NC Florence 2018 | - | - | no | no dam-by-dam list found in reachable sources by the deadline |

## Pooled over included events (25 km)
| | Pairs | Neighbour failed | MH odds ratio vs not connected | permutation p |
|---|---|---|---|---|
| Downstream on the graph | 16 | 3 | 1.80 | 0.19 |
| Upstream | 16 | 3 | 1.35 | 0.33 |
| Not connected | 1,468 | 60 | 1 | |
| Downstream vs upstream | | | 2.0 | 0.46 |
Exact numbers: eval/results/storms_lift.json (radius_25km.pooled, per_event, verdict).
- Matthew NC: 0 of the graph-downstream neighbours of a failed dam failed.
- NJ 2004: 3 of 7 did (OR 3.3), but 10 of the 17 failed NJ dams are not in today's NID, including most of the Ballinger Run chain.
- Secondary (no pass rule), all five storms incl. the three SC events: downstream OR 2.93 (p 0.004), upstream OR 2.26 (p 0.02), 13 of 52 vs 324 of 6,048.

## Deviations from the pre-registration
- The ASDSO table gives no county; ambiguous names were broken by the hazard class the list gives (1 dam), and one NID id was read from the ASDSO incident record (Smith Lake, NC01142). Three NC names stayed ambiguous and were excluded.

## What it means
The South Carolina co-failure signal does not clearly replicate in the two new storms with usable lists, and the data are thin (21 matched failed dams; 16 downstream pairs at 25 km). Downstream and upstream enrichment stay similar wherever there is signal, so the data cannot separate a cascade from a shared catchment. Domino's flags remain screening flags for an engineer to check, not predictions of co-failure.
