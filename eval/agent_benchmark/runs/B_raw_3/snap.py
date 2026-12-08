import pandas as pd, numpy as np, re, difflib
c=pd.read_parquet('cands.parquet')
def norm(s):
    if not isinstance(s,str): return ''
    s=s.lower()
    s=re.sub(r'\b(tr|trib|tributary)\b.*','trib',s)
    s=re.sub(r'\b(river|creek|cr|ck|r|branch|br|run|stream|brook|drain|lake|pond|swamp)\b','',s)
    s=re.sub(r'[^a-z]','',s)
    return s
def nm(a,b):
    a=norm(a); b=norm(b)
    if not a or not b: return np.nan
    if 'trib' in a: return 0.0
    return float(a==b or a in b or b in a or difflib.SequenceMatcher(None,a,b).ratio()>0.8)
c['nm']=[nm(a,b) for a,b in zip(c.river,c.gnis_name)]
c['dar']=np.abs(np.log((c.da_mi*2.59)/c.totda_sqkm.clip(lower=0.01)))
pen=np.where(c.nm==1,0,np.where(c.nm==0,0.3,0.1))
pen=pen+np.where(c.dar.isna(),0,np.clip(c.dar-0.7,0,3)*0.15)
c['score']=c.dist_km+pen
c=c.sort_values('score')
best=c.groupby('nid').head(1).copy()
ok=(best.dist_km<=0.15)|((best.nm==1)&(best.dist_km<=1.0))|((best.dist_km<=0.4)&(best.dar.fillna(9)<0.7))|((best.dist_km<=0.3)&(best.nm!=0))
best=best[ok]
best['pos']=best.pathlength_km+best.length_km*(1-best.frac)
best.to_parquet('snapped.parquet')
print(len(c.nid.unique()),len(best))
