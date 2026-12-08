import pandas as pd, numpy as np, collections
S=pd.read_csv('snapped.csv')
S=S.sort_values('assoc').drop_duplicates('nid')
NET={}; LEN={}; DN={}; UP=collections.defaultdict(list)
for v in ['03N','04']:
    n=pd.read_parquet(f'data/{v}_network.parquet')
    for c,dn,l in zip(n.comid,n.dn_comid,n.length_km):
        c=int(c); LEN[c]=l
        if pd.notna(dn) and int(dn)!=0: DN[c]=int(dn); UP[int(dn)].append(c)
import re
DA={}
for v in ['03N','04']:
    n=pd.read_parquet(f'data/{v}_network.parquet',columns=['comid','totda_sqkm'])
    DA.update(zip(n.comid.astype(int),n.totda_sqkm))
# manual override: Edenville dam sits at the Wixom Lake outlet (wb change 13046439->13203913)
S.loc[S.nid=='MI00549',['comid','frac']]=[13048127,1.0]
def onnet(r):
    if r.snapkm>1.0: return False
    rn=str(r.river).lower() if isinstance(r.river,str) else ''
    g=str(r.gnis) if isinstance(r.gnis,str) else ''
    if re.match(r'^\s*(tr\b|tr-|trib|tributary|unnamed trib)',rn) or 'offstream' in rn or 'off-stream' in rn or 'off stream' in rn:
        core=re.sub(r'^\s*(tr\b|tr-|tributary to|tributary of|tributary|trib\.? to|trib\.?)\s*','',rn).replace('offstream','').replace('off-stream','').strip()
        core=re.sub(r'[^a-z ]',' ',core).split()
        import difflib
        if g and core and difflib.SequenceMatcher(None,core[0],g.split()[0]).ratio()>0.75: return False
    da=r.da
    if pd.notna(da) and da>0:
        t=DA.get(int(r.comid),0)
        if t>0 and r.snapkm>0.1 and (t/(da*2.59)>10 or t/(da*2.59)<0.1): return False
    return True
S['ok']=S.apply(onnet,axis=1)
ON=collections.defaultdict(list)
for r in S[S.ok].itertuples(): ON[r.comid].append((r.frac,r.nid))
for k in ON: ON[k].sort()
S=S.sort_values('assoc').drop_duplicates('nid')
info=S.set_index('nid')
def down(nid,maxkm=1e9,first=False):
    r=info.loc[nid]; c=int(r.comid); f=r.frac
    res=[]
    for ff,o in ON[c]:
        if ff>f and o!=nid: res.append((o,(ff-f)*LEN[c]))
    acc=(1-f)*LEN[c]; seen={c}
    while (not (first and res)) and c in DN and acc<maxkm:
        c=DN[c]
        if c in seen: break
        seen.add(c)
        for ff,o in ON.get(c,[]): res.append((o,acc+ff*LEN.get(c,0)))
        acc+=LEN.get(c,0)
    res=[x for x in res if x[1]<=maxkm]
    return res[:1] if first else res
def up(nid,maxkm=1e9):
    r=info.loc[nid]; c=int(r.comid); f=r.frac
    res=[(o,(f-ff)*LEN[c]) for ff,o in ON[c] if ff<f and o!=nid]
    st=[(u,f*LEN[c]) for u in UP[c]]
    while st:
        c,acc=st.pop()
        if acc>maxkm: continue
        for ff,o in ON.get(c,[]): res.append((o,acc+(1-ff)*LEN[c]))
        for u in UP[c]: st.append((u,acc+LEN[c]))
    return [x for x in res if x[1]<=maxkm]
