exec(open('q.py').read())
print('Q02'); show(downstream('MI00547')[:4])
for q,n in [('Q01','MI00549'),('Q06','MI00137'),('Q07','MI00392'),('Q08','MI00581'),('Q09','MI00592')]:
    print(q); show(downstream(n)[:2])
for q,n in [('Q10','MI00799'),('Q11','MI00125'),('Q12','MI00238')]:
    print(q,D.loc[n,'name'],D.loc[n,'river']); show(downstream(n,30)); 
for q,n in [('Q13','SC00529'),('Q14','MI00525'),('Q15','MI00532')]:
    print(q,D.loc[n,'name'],D.loc[n,'river']); show(upstream(n,20))
f=pd.read_csv('data/sc2015_failed_regulated.csv').dropna(subset=['state_id'])
ids=['SCD'+s[1:].zfill(5) for s in f.state_id]
F=set(ids)
print('missing in NID',[i for i in ids if i not in D.index]); print('unsnapped',[i for i in ids if i in D.index and i not in Si.index])
pairs=[]
for i in ids:
    if i in Si.index:
        n=nxt(i)
        if n: print(i,D.loc[i,'name'],'->',n, D.loc[n[0],'name'], n[0] in F)
        if n and n[0] in F: pairs.append(f'{i}->{n[0]}')
print(pairs)
for st,cty in [('South Carolina','Lexington'),('Michigan','Midland')]:
    h=D[(D.state==st)&(D.county==cty)&(D.hazard=='High')]
    res=[(i,len(upstream(i))) for i in h.index if i in Si.index]
    res.sort(key=lambda x:-x[1]); print(st,len(h),len(res),res[:6])
mi=D[(D.state=='Michigan')&(D.hazard=='Low')]
cnt=0; cnt2=0
for i in mi.index:
    if i in Si.index:
        n=nxt(i)
        if n and D.loc[n[0],'hazard']=='High':
            cnt+=1
print('Q20',cnt,len(mi),sum(i in Si.index for i in mi.index))
