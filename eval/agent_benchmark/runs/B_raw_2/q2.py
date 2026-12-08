import pandas as pd
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 20); pd.set_option('display.max_colwidth', 30)
from net import *
print(info(['MI00136', 'MI00588', 'MI00064', 'MI00451', 'MI00146', 'MI00122', 'MI01597', 'MI00545']).drop(columns='nid'))
for q in ['SC00529', 'MI00525', 'MI00532']:
    u = upstream(q, 20)
    print('UP', q, S.loc[q, 'name'])
    if u:
        df = info([d for d, k in u]).drop(columns='nid'); df['km'] = [k for d, k in u if d in S.index]
        print(df.sort_values('km'))
# Q16/17
f = pd.read_csv('data/sc2015_failed_regulated.csv')
ids = ["SCD0" + s[1:] for s in f.state_id.dropna()]
print('failed not snapped:', [i for i in ids if i not in S.index])
pairs = []
for a in ids:
    if a in S.index:
        nd = next_down(a)
        print(a, S.loc[a, 'name'], '->', nd, S.loc[nd[0], 'name'] if nd else None)
        if nd and nd[0] in ids: pairs.append(f'{a}->{nd[0]}')
print('PAIRS', pairs)
# Q18/19
for st, cty in [('South Carolina', 'Lexington'), ('Michigan', 'Midland')]:
    h = S[(S.State == st) & (S.County == cty) & (S.haz == 'High')]
    res = sorted([(len(upstream(d)), d, S.loc[d, 'name']) for d in h.nid], reverse=True)[:6]
    print(st, cty, len(h), res)
# Q20
mi = S[(S.State == 'Michigan') & (S.haz == 'Low')]
cnt = 0; ex = []
for d in mi.nid:
    nd = next_down(d)
    if nd and S.loc[nd[0], 'haz'] == 'High':
        cnt += 1; ex.append((d, nd))
print('Q20', cnt, len(mi), ex[:10])
