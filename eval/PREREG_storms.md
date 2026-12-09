# Pre-registration: do dam failures follow the river graph? (multi-storm replication)

Written and committed **before any failure list for the events below was collected or read** (Dec 9 2026, ~8:45 PM IST). The commit time of this file is the proof of order. Nothing below may change after the first list is opened; any deviation is reported as a deviation.

## Why
`eval/graph_lift.py` found, in three South Carolina storms, that a dam downstream on the FLOWS_TO graph of a failed dam failed more often than a dam at the same straight-line distance that is not connected (Mantel-Haenszel OR 3.6, permutation p 0.006). Upstream-connected dams were also enriched (OR 2.8), so that result may reflect a shared catchment rather than a cascade. ASDSO calls failures on one watercourse "Domino Dam failures" and lists multi-dam storm events (damfailures.org, "Swarming failures"). This test asks whether the South Carolina result replicates in other storms and states, and whether downstream enrichment exceeds upstream enrichment.

## Events (out of sample: none used to build or tune Domino)
Candidates, from the ASDSO list: Hurricane Matthew 2016 in North Carolina; Hurricane Florence 2018 in North Carolina; Burlington County, New Jersey, July 2004; Tropical Storm Alberto, Georgia, July 1994; Michigan rain event, Sept 1986; Pennsylvania and Maryland flood, June 2006; Wisconsin storms, 2018; Texas, 1990; New Jersey, Irene/Lee 2011.
- An event is **included** if a list of failed or breached dams naming each dam, from a state agency, federal agency, ASDSO/NPDP or a peer-reviewed/engineering report, is obtained by **Thu Dec 10 2026, 10:00 AM IST**, and at least **5** listed dams match the NID snapshot.
- Every event attempted is reported, with why it was or was not included.

## Matching to NID (data/nid/nid_2026-12-08.csv.gz)
- Use an NID id or state id if the list gives one. Otherwise state + county + dam name: normalised names (lower case, punctuation and the words dam/lake/pond/reservoir/no. removed) equal, or SequenceMatcher ratio >= 0.85 within the same county. More than one candidate = excluded as ambiguous.
- Listed dams not found in the 2026 NID are excluded (many failed dams were removed; this biases toward rebuilt dams and is reported).
- Match counts per event are reported.

## Analysis (identical to eval/graph_lift.py; code reused, only the event list and states change)
- Pairs: each matched failed dam u and every other NID dam v in the event's state(s) within 25 km straight line (10 and 50 km as sensitivity). Label: v failed in the same event.
- Relationship from the committed graph (store links, any hops, <= 150 river km): downstream / upstream / none.
- Strata: event x straight-line band (0-2, 2-5, 5-10, 10-25, 25-50 km).

## Hypotheses and pass rules (pooled over included events, 25 km)
- **H1 (graph beats distance):** Mantel-Haenszel OR, downstream vs not connected, >= 2.0 with permutation p < 0.05 (10,000 within-stratum shuffles).
- **H2 (cascade, not just catchment):** among connected pairs, downstream vs upstream MH OR > 1 with permutation p < 0.05.
- **H3 (replication):** downstream-vs-none OR > 1 in at least two thirds of included events that have >= 5 matched failed dams.
- Also reported, no pass rule: the same numbers with the three SC events added; leave-one-event-out AUC (distance-only vs distance + graph), as in graph_lift.py.

## What a result means
Co-failure in one storm is observational. A pass says river connectivity carries information beyond proximity across storms; it does not prove one dam broke another. A fail is reported in the README with the same prominence as a pass.
