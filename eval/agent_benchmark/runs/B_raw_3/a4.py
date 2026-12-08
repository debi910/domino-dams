exec(open('q.py').read())
import sys
for n in ['MI00238','SC00529','MI00799','MI00125']:
    print(D.loc[n,['name','river','lat','lon','hazard','da_mi']].to_dict(), n in Si.index)
    if n in Si.index: print(Si.loc[n,['comid','gnis_name','dist_km','frac','totda_sqkm','ftype']].to_dict())
d=D[(D.lat.between(34.9,35.2))&(D.lon.between(-83.1,-82.8))]
print(d[['name','river','hazard','lat','lon']].to_string())
