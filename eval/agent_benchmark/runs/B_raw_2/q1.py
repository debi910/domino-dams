import pandas as pd
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 20); pd.set_option('display.max_colwidth', 30)
from net import *
qs = ['MI00547', 'MI00548', 'MI00549', 'MI00550', 'SCD01717', 'SCD00959', 'SCD00958', 'SCD00029', 'SCD00028',
      'MI00137', 'MI00392', 'MI00581', 'MI00592', 'MI00799', 'MI00125', 'MI00238', 'SC00529', 'MI00525', 'MI00532']
print(info(qs))
missing = [q for q in qs if q not in S.index]
print('missing', missing)
for q in qs:
    if q in S.index:
        p = down_path(q)[:6]
        print(q, S.loc[q, 'name'], '->', [(d, S.loc[d, 'name'], km) for d, km in p])
