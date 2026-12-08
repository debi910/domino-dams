exec(open('q.py').read())
for n in ['SC00529','MI00525','MI00532']:
    print(n); show(upstream(n,45))
for n in ['MI00799','MI00125','MI00238']:
    print(n); show(downstream(n,60)[:5])
