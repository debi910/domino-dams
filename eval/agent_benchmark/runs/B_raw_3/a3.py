exec(open('q.py').read())
print('Q02'); show(downstream('MI00547')[:4])
for q,n in [('Q01','MI00549'),('Q06','MI00137'),('Q07','MI00392'),('Q08','MI00581'),('Q09','MI00592')]:
    print(q); show(downstream(n)[:2])
for q,n in [('Q10','MI00799'),('Q11','MI00125'),('Q12','MI00238')]:
    print(q,D.loc[n,'name'],D.loc[n,'river']); show(downstream(n,30)); 
for q,n in [('Q13','SC00529'),('Q14','MI00525'),('Q15','MI00532')]:
    print(q,D.loc[n,'name'],D.loc[n,'river']); show(upstream(n,20))
