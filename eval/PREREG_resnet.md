# Pre-registration: do our dam-to-dam links agree with an independent, peer-reviewed dam network?

Written and committed before any comparison was run (Dec 9 2026, IST).

## Independent reference
ResNet: Hurst, Foster & Eckland, "The ResNet network of dams impounding storage reservoirs across the
continental United States", Scientific Data 12 (2025), https://www.nature.com/articles/s41597-025-06315-8 .
Dataset: Hurst, A. (2025) ResNet [Dataset], Zenodo, https://doi.org/10.5281/zenodo.15644268 (CC BY 4.0),
file ResNet.csv, md5 8c98fd46d1ecca40cad961f02d31798d (same file as github.com/hurstaa/ResNet).
ResNet routes 57,452 NID/GRanD dams downstream on NHDPlusV2 flowlines with its own code; each dam has a
ToDam (next dam downstream). It was built independently of Domino and does not look at hazard or plans.

## Comparison
- Map ResNet rows to NID ids (column NID). Follow ToDam from each dam to get its ResNet downstream path.
- Comparable link: a Domino FLOWS_TO link u->d where both u and d are in ResNet.
- Agreement: d lies on u's ResNet downstream path (any number of ResNet dams in between, since ResNet
  includes and drops dams Domino does not, and vice versa).
- Also score the chains behind the 192 blind-spot dams (queries/blind_spot.cypher) and the 579 flags
  (queries/consistency.cypher): a chain agrees when every comparable link on it agrees.

## Hypotheses (pass bars fixed now)
- H1: >= 85% of comparable FLOWS_TO links agree.
- H2: >= 85% of blind-spot chains with at least one comparable link agree.
- H3: >= 85% of the 579 flag chains with at least one comparable link agree.
Results go to eval/results/RESNET.md whether they pass or fail.
