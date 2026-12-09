# Result: Domino's links agree with an independent peer-reviewed dam network (pre-registered, PASS)

Pre-registration: eval/PREREG_resnet.md (commit 3d51fe2, written before the comparison).
Reference: ResNet, Hurst, Foster & Eckland, Scientific Data 12 (2025),
https://www.nature.com/articles/s41597-025-06315-8 ; data https://doi.org/10.5281/zenodo.15644268 (CC BY 4.0),
ResNet.csv md5 8c98fd46d1ecca40cad961f02d31798d. ResNet routes US dams downstream with its own code; it was
built independently of Domino and does not look at hazard ratings or emergency plans.

| Test | Comparable | Agree | Share | Bar | Result |
|---|---|---|---|---|---|
| H1 every Domino dam-to-dam link | 25,989 | 23,809 | 91.6% | >= 85% | PASS |
| H2 chains behind the 192 blind-spot dams | 136 | 119 | 87.5% | >= 85% | PASS |
| H3 chains behind the 579 rating-gap flags | 418 | 387 | 92.6% | >= 85% | PASS |

Comparable = both ends of a link are in ResNet (ResNet keeps only dams that impound storage reservoirs,
57,452 dams). A link agrees when the downstream dam lies on ResNet's downstream path from the upstream dam.

Reproduce:
```
curl -sLo /tmp/ResNet.csv https://raw.githubusercontent.com/hurstaa/ResNet/main/ResNet.csv
R="relate --read-only --max-traversal-depth 500 --max-rows 0 -d store/domino.rl --param p=0.5 --param maxKm=150 --json"
$R "MATCH (u:Dam)-[f:FLOWS_TO]->(d:Dam) RETURN u.id AS u, d.id AS d" > /tmp/links.json
$R "$(grep -v '^//' queries/consistency.cypher)" > /tmp/flags.json
python eval/resnet_compare.py /tmp/ResNet.csv /tmp/links.json /tmp/flags.json   # writes eval/results/resnet.json
```
