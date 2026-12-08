exec(open('q.py').read())
for n in ['MI00549','MI00547','SCD01717','SCD00959','SCD00028','MI00137','MI00392','MI00581','MI00592']:
    print(n, D.loc[n,'name'], n in Si.index)
    if n in Si.index: show(downstream(n)[:4])
