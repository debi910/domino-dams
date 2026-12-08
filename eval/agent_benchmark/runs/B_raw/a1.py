from q import *
for i in ['MI00547', 'MI00549', 'SCD01717', 'SCD00959', 'SCD00028', 'MI00137', 'MI00392', 'MI00581', 'MI00592']:
    print(i, R.loc[i, 'name'].strip(), downstream(i, n=4))
for i in ['MI00799', 'MI00125', 'MI00238']:
    print(i, 'DN30', downstream(i, maxkm=30))
for i in ['SC00529', 'MI00525', 'MI00532']:
    print(i, 'UP20', upstream(i, maxkm=20))
