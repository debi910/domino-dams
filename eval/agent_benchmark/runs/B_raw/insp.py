import pandas as pd
r = pd.read_parquet('work/snap.parquet')
cols = ['nid', 'name', 'river', 'gnis', 'how', 'dist_km', 'da']
x = r[(r.how == 'near') & r.gnis.notna()]
print(x[x.state == 'Michigan'][cols].sample(40, random_state=1).to_string())
print(r[r.nid.isin(['MI02675', 'MI02676', 'MI00146', 'MI00136', 'MI00550'])][cols].to_string())
d = r[r.nid.duplicated(keep=False)].sort_values('nid')
print(d[['nid', 'name', 'comid', 'dist_km', 'da']].head(30).to_string())
