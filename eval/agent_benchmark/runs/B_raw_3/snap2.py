exec(open('snap.py').read().split("c['nm']=")[0])
def parent(s):
    if not isinstance(s,str): return None
    m=re.match(r'\s*(tr|trib|tributary|ut|unnamed trib\w*)\b[\s\.\-]*(to|of)?\s*(.*)',s,re.I)
    return m.group(3) if m else None
def nm2(a,b):
    p=parent(a)
    if p is not None:
        if not isinstance(b,str): return 0.5   # unnamed trib -> fine
        return -1.0 if nm(p,b)==1 else 0.5
    return nm(a,b)
c['nm']=[nm2(a,b) for a,b in zip(c.river,c.gnis_name)]
with np.errstate(divide='ignore'):
    c['dar']=np.abs(np.log((c.da_mi.where(c.da_mi>0)*2.59)/c.totda_sqkm.clip(lower=0.01)))
pen=np.select([c.nm==1,c.nm==0,c.nm==-1,c.nm==0.5],[0,0.3,0.5,0.05],0.1)
pen=pen+np.where(c.dar.isna(),0,np.clip(c.dar-0.7,0,3)*0.15)
c['score']=c.dist_km+pen
c=c[~((c.nm==-1)&(c.dist_km>0.05))]
c=c[~((c.dar>2.3)&(c.dist_km>0.05))]
c=c.sort_values('score')
best=c.groupby('nid').head(1).copy()
ok=(best.dist_km<=0.15)|((best.nm==1)&(best.dist_km<=1.0))|((best.dist_km<=0.4)&(best.dar.fillna(9)<0.7))|((best.dist_km<=0.3)&(best.nm>0))
best=best[ok]
best['pos']=best.pathlength_km+best.length_km*(1-best.frac)
best.to_parquet('snapped.parquet')
print(len(best))
