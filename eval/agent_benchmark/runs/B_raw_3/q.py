import pandas as pd, numpy as np, json, sys
from collections import defaultdict
S=pd.read_parquet('snapped.parquet')
D=pd.concat([pd.read_parquet('dams_03N.parquet'),pd.read_parquet('dams_04.parquet')]).drop_duplicates('nid').set_index('nid')
G={}; FT={}
for v in ['03N','04']:
    net=pd.read_parquet(f'data/{v}_network.parquet')
    hs2c=dict(zip(net.hydroseq,net.comid))
    dn=dict(zip(net.comid,[hs2c.get(h) for h in net.dn_hydroseq]))
    ch=defaultdict(list)
    for a,b in dn.items():
        if b is not None: ch[b].append(a)
    G[v]=(dn,ch); FT[v]=dict(zip(net.comid,net.ftype))
bycomid=defaultdict(list)
for r in S.itertuples(): bycomid[(r.vpu,r.comid)].append(r)
Si=S.set_index('nid')
def info(n): 
    r=Si.loc[n]; return r
def downstream(n,maxkm=1e9):
    r=Si.loc[n]; dn,ch=G[r.vpu]; res=[]
    c=r.comid; first=True
    while c is not None:
        for o in bycomid[(r.vpu,c)]:
            if o.nid==n: continue
            if first and o.frac<r.frac: continue
            if first and o.frac==r.frac: pass
            d=r.pos-o.pos
            if d<=maxkm: res.append((o.nid,round(d,3)))
        if r.pos-(G and 0)>0: pass
        first=False; c=dn.get(c)
        if c is not None and FT[r.vpu].get(c)=="Coastline": break
    return sorted(res,key=lambda x:x[1])
def upstream(n,maxkm=1e9):
    r=Si.loc[n]; dn,ch=G[r.vpu]; res=[]
    st=[(r.comid,True)]
    while st:
        c,first=st.pop()
        for o in bycomid[(r.vpu,c)]:
            if o.nid==n: continue
            if first and o.frac>r.frac: continue
            d=o.pos-r.pos
            if d<=maxkm: res.append((o.nid,round(d,3)))
        for k in ch.get(c,[]):
            st.append((k,False))
    return sorted(res,key=lambda x:x[1])
def nxt(n):
    d=downstream(n)
    return d[0] if d else None
def show(ids):
    for i,d in ids:
        x=D.loc[i]; s=Si.loc[i]
        print(f'  {i} {d} | {x["name"]} | {x.river} | {x.hazard} | {x.county},{x.state} | snap {s.gnis_name} dist={s.dist_km:.3f} frac={s.frac:.2f}')
