import pandas as pd, sys
c=pd.read_parquet('cands.parquet')
pd.set_option('display.width',250); pd.set_option('display.max_columns',30); pd.set_option('display.max_rows',500)
for n in sys.argv[1:]:
    x=c[c.nid==n].sort_values('dist_km').head(6)
    print(x[['nid','name','river','da_mi','comid','dist_km','frac','gnis_name','totda_sqkm','ftype','stream_order','hydroseq']].to_string())
