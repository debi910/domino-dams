# Ground-truth sources

Every row in this folder was transcribed from a public document on 2026-12-08 (IST). Nothing is inferred.

| File | Source |
|---|---|
| `sc2015_failed_regulated.csv` | SC DHEC, "List of 36 Failed Dams", presented to the SC Senate Special Committee on Flood Relief, 28 Oct 2015: https://scstatehouse.gov/CommitteeInfo/SenateSpecialCommitteeRegardingFloodReliefEffortsInSC/October282015Meeting/DHEC%20-%20List%20of%2036%20Failed%20Dams.pdf . The 4 unregulated dams (no ID, no coordinates) are left out. SC classes: C1 = High, C2 = Significant, C3 = Low. |
| `sc2016_matthew_breached_regulated.csv` | SC DES, "Hurricane Matthew related updates: breached dams": https://des.sc.gov/community/disaster-preparedness-relief/hurricanes-floods/sc-flood-information/hurricane-matthew-related-updates-breached-dams . 5 unregulated dams left out. **Held-out set: not used for tuning.** |
| `known_chains.csv` | Documented dams-in-series and cascades, one source per row (see `source` column). |

Known limits: the 2015 list mixes failure causes (overtopping, piping, sinkholes); only two links are documented as failure-to-failure cascades (Edenville -> Sanford; Upper -> Lower Rockyford). Twelve Mile Creek is a documented *predicted* cascade (2000 DHEC study) where all three dams then failed, with the failure mode not ascertained.
| `sc2018_florence_breached_regulated.csv` | SC DHEC/DES, "Hurricane Florence breached dams": https://scdhec.gov/hurricane-florence-breached-dams . **Held-out set.** |
