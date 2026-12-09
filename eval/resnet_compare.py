"""Compare Domino FLOWS_TO links with ResNet (Hurst et al. 2025). See eval/PREREG_resnet.md.
Usage: python eval/resnet_compare.py <ResNet.csv> <links.json> <flags.json>
links.json / flags.json: relate --json output of the link query and queries/consistency.cypher."""
import json, sys
import pandas as pd

rn = pd.read_csv(sys.argv[1], low_memory=False)
links = json.load(open(sys.argv[2]))['data']
flags = json.load(open(sys.argv[3]))['data']
blind = json.load(open('app/data/national.json'))['blind_spot']

rn = rn[rn.NID.notna()]
nid_of = dict(zip(rn.ShortID, rn.NID))
to = {}
for nid, t in zip(rn.NID, rn.ToDam):
    if nid not in to:
        to[nid] = nid_of.get(t) if pd.notna(t) else None

def path(u, limit=500):
    out, cur, seen = [], to.get(u), set()
    while cur and cur not in seen and len(out) < limit:
        out.append(cur); seen.add(cur); cur = to.get(cur)
    return out

cache = {}
def agree(u, d):
    if u not in to or d not in to:
        return None
    if u not in cache:
        cache[u] = set(path(u))
    return d in cache[u]

res = [agree(l['u'], l['d']) for l in links]
comp = [r for r in res if r is not None]
h1 = sum(comp) / len(comp)

def chain_score(chains):
    tot = ok = 0
    for c in chains:
        s = [agree(a, b) for a, b in zip(c, c[1:])]
        s = [x for x in s if x is not None]
        if s:
            tot += 1; ok += all(s)
    return ok, tot

b_ok, b_tot = chain_score([r['chain'] for r in blind])
f_ok, f_tot = chain_score([r['chain'] for r in flags])
# disagreements: where does ResNet send u instead?
dis = [(l['u'], l['d'], (path(l['u']) or [None])[0]) for l, r in zip(links, res) if r is False]
out = dict(resnet_dams_with_nid=len(to), links=len(links), comparable=len(comp), agree=sum(comp), h1=round(h1, 4),
           blind_chains_comparable=b_tot, blind_agree=b_ok, h2=round(b_ok / b_tot, 4),
           flag_chains_comparable=f_tot, flag_agree=f_ok, h3=round(f_ok / f_tot, 4),
           pass_h1=h1 >= .85, pass_h2=b_ok / b_tot >= .85, pass_h3=f_ok / f_tot >= .85,
           disagreement_examples=dis[:10])
print(json.dumps(out, indent=1))
json.dump(out, open('eval/results/resnet.json', 'w'), indent=1)
