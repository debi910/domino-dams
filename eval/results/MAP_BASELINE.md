# Map baseline for the emergency-plan blind spot: result

Pre-registration: [`eval/PREREG_mapbaseline.md`](../PREREG_mapbaseline.md) (commit 09bb83f, before any number). Code: [`eval/map_baseline.py`](../map_baseline.py).

Population: 64,682 Low or Significant hazard dams with no EAP in NID; 16,283 High-hazard dams.

| Map rule | Candidate dams | River-upstream of a High dam within R | Precision | Blind-spot dams listed (with the dam they reach) |
|---|---|---|---|---|
| M1(2) | 4,262 | 312 | 7.3% | 67 of 192 (35%) |
| M2(2) | 1,909 | 171 | 9.0% | 40 of 192 (21%) |
| M1(5) | 14,624 | 872 | 6.0% | 112 of 192 (58%) |
| M2(5) | 4,743 | 416 | 8.8% | 60 of 192 (31%) |
| M1(10) | 28,909 | 1,550 | 5.4% | 144 of 192 (75%) |
| M2(10) | 7,421 | 621 | 8.4% | 69 of 192 (36%) |
| M1(25) | 51,213 | 3,114 | 6.1% | 180 of 192 (94%) |
| M2(25) | 10,956 | 817 | 7.5% | 78 of 192 (41%) |

M1(R): any High dam within R km straight line. M2(R): also the same NID river name. Precision counts a candidate as right only if the river graph has a path from it to one of those High dams (<= 150 river km, confident placement; the overwhelm screen is not applied, so this is not circular).

Of the 192: 23 reach the High dam only through a chain of 2+ dams; median straight-line distance to the dam reached 3.49 km, 48 are more than 10 km away (max 63.08 km).

## Hypotheses (R = 10 km)
- H1, map precision < 50%: **pass** (5.4%).
- H2, map lists < 80% of the 192 with the dam they reach: **pass** (75%).
- H3, adding the river name does not fix it: **pass** (precision 8.4%, recall 36%).

Sensitivity: counting only dams placed on the river network, M1(10) precision is 5.7%.
