exec(open('q.py').read())
net=pd.read_parquet('data/04_network.parquet').set_index('comid')
print(net.ftype.value_counts())
dn,ch=G['04']
for c0 in [13048119,13046743]:
    c=c0; path=[]
    for i in range(12):
        path.append((c,net.loc[c,'gnis_name'],net.loc[c,'totda_sqkm'],net.loc[c,'ftype'])); c=dn.get(c)
        if c is None: break
    print(path)
# path from Tau Beta down to lake
r=Si.loc['MI00581']; c=r.comid; prev=None
while c is not None:
    x=net.loc[c]
    if prev is not None and x.gnis_name!=prev: print(c,x.gnis_name,x.ftype,x.pathlength_km,x.totda_sqkm)
    prev=x.gnis_name; c=dn.get(c)
