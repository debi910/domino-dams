from g import *
pd.set_option("display.width",250); pd.set_option("display.max_columns",20)
def nm(o): return f"{o}[{info.loc[o,'name'].strip()}|{str(info.loc[o,'river']).strip()}|{info.loc[o,'haz']}|da={info.loc[o,'da']}|snap={info.loc[o,'snapkm']:.2f}|{info.loc[o,'gnis']}]"
for i in ["MI00549","MI00547","SCD01717","SCD00959","SCD00028","MI00137","MI00392","MI00581","MI00592"]:
    print(nm(i)); print("   ->",[(nm(o),round(k,2)) for o,k in down(i)[:3]])
for i in ["MI00799","MI00125","MI00238"]:
    print(nm(i)); print("   30km:",[(nm(o),round(k,2)) for o,k in down(i,30)]); print("   next:",[(o,round(k,2)) for o,k in down(i)[:2]])
for i in ["SC00529","MI00525","MI00532"]:
    print(nm(i)); print("   up20:",[(nm(o),round(k,2)) for o,k in up(i,20)])
    print("   up30 all:",[(o,round(k,2)) for o,k in up(i,30)])
