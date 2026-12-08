from g import *
import json
A={}
def first(i):
    d=down(i,first=True); return d[0] if d else (None,None)
A['Q01']=first('MI00549')[0]
# Q02 chain from Secord to Sanford
ch=['MI00547']
while ch[-1]!='MI00550' and len(ch)<10: ch.append(first(ch[-1])[0])
A['Q02']=ch
A['Q03']=first('SCD01717')[0]
A['Q04']=first('SCD00959')[0]
A['Q05']=first('SCD00028')[0]
for q,i in [('Q06','MI00137'),('Q07','MI00392'),('Q08','MI00581'),('Q09','MI00592')]:
    o,k=first(i); A[q]={'id':o,'km':round(float(k),2)}
for q,i in [('Q10','MI00799'),('Q11','MI00125'),('Q12','MI00238')]:
    A[q]=sorted(set(o for o,k in down(i,30)))
for q,i in [('Q13','SC00529'),('Q14','MI00525'),('Q15','MI00532')]:
    A[q]=sorted(set(o for o,k in up(i,20) if info.loc[o,'haz'] in ('Low','Significant')))
    print(q,[(o,info.loc[o,'haz'],info.loc[o,'rstate'],round(k,2)) for o,k in up(i,25)])
f=pd.read_csv('data/sc2015_failed_regulated.csv')
F=set('SCD0'+s[1:] for s in f.state_id.dropna())
print('failed not found',[x for x in F if x not in info.index],'not ok',[x for x in F if x in info.index and not info.loc[x,'ok']])
pairs=[]
for a in sorted(F):
    if a in info.index:
        b,k=first(a)
        print(a,info.loc[a,'name'],'->',b, info.loc[b,'name'] if b else '',k)
        if b in F: pairs.append(f'{a}->{b}')
A['Q16']=len(pairs); A['Q17']=pairs
for q,st,co in [('Q18','South Carolina','Lexington'),('Q19','Michigan','Midland')]:
    c=S[S.ok&(S.rstate==st)&(S.county.str.strip()==co)&(S.haz=='High')]
    res=sorted([(len(set(o for o,k in up(i))),i,info.loc[i,'name'],info.loc[i,'ok']) for i in c.nid],reverse=True)
    print(q,res[:6])
    A[q]={'id':res[0][1],'count':res[0][0]}
cnt=0
for r in S[(S.rstate=='Michigan')&(S.haz=='Low')&S.ok].itertuples():
    b,k=first(r.nid)
    if b and info.loc[b,'haz']=='High': cnt+=1
A['Q20']=cnt
print(json.dumps(A,indent=1))
json.dump(A,open('answers.json','w'),indent=1)
