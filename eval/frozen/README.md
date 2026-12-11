# Frozen lists, 11 Dec 2026 (before judging)

`domino_lists_2026-12-11.csv` fixes today's three lists so anyone can check them against a later National Inventory of Dams release:

| List | Dams | Meaning |
|---|---|---|
| `red_list` | 27 | no emergency plan on file, rated Poor or Unsatisfactory, failure chain reaches a High-hazard dam |
| `blind_spot` | 165 | the rest of the 192: no plan on file, chain reaches a High-hazard dam |
| `cant_say` | 577 | no plan on file, upstream of a High-hazard dam, but NID lacks the data to test the chain |

- sha256 of the CSV: `278d4f5153cc2d8be44dda684cf736e417cd713161818ed3f69a1eadc6bef86a`
- built from NID snapshot sha256 `39e62c11cd6163092b1a514aa523f2c2ceb10344582272373503972f36611e1b` (2026-12-08)
- the commit that added this file carries the date; the check script refuses to run if the CSV was edited.

Check later: `python eval/frozen/check_against_nid.py <later_nid.csv>` prints, per list, how many dams gained a plan, changed hazard class or condition, or left the inventory. Today's run on the 2026-12-08 snapshot is the baseline (all zeros).
