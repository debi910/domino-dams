import pandas as pd
S=pd.read_parquet('snapped.parquet')
net=pd.read_parquet('data/04_network.parquet').set_index('comid')
c=13048127; x=net.loc[c]
i=S.index[S.nid=='MI00549'][0]
S.loc[i,['comid','frac','length_km','pathlength_km','gnis_name']]=[c,0.0,x.length_km,x.pathlength_km,x.gnis_name]
S.loc[i,'pos']=x.pathlength_km+x.length_km
S=S[S.ftype!='Coastline']
S.to_parquet('snapped.parquet')
