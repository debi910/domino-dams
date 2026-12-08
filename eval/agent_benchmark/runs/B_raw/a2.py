from q import *
import json
f = pd.read_csv('data/sc2015_failed_regulated.csv')
ids = ['SCD' + s[1:].zfill(5) for s in f.state_id.dropna()]
ids = [i for i in ids]
missing = [i for i in ids if i not in R.index]
print('missing', missing)
pairs = []
for a in ids:
    if a not in R.index: continue
    dn = downstream(a, n=1)
    print(a, dn)
    if dn and dn[0][0] in ids:
        pairs.append(f'{a}->{dn[0][0]}')
print('PAIRS', pairs)
for st, co in [('South Carolina', 'Lexington'), ('Michigan', 'Midland')]:
    h = r[(r.state == st) & (r.county.str.strip().str.lower() == co.lower()) & (r.hazard == 'High')]
    res = sorted([(len(upstream(i)), i, R.loc[i, 'name'].strip()) for i in h.nid], reverse=True)
    print(st, co, len(h), res[:6])
mi = r[(r.state == 'Michigan') & (r.hazard == 'Low')]
cnt = []
for i in mi.nid:
    dn = downstream(i, n=1)
    if dn and dn[0][3] == 'High':
        cnt.append((i, dn[0]))
print('Q20', len(cnt))
for c in cnt: print(c)
