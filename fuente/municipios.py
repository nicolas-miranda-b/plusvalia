"""Une MapBiomas (hectáreas urbanas por municipio y año) con coordenadas de Wikidata (CC0) y GeoNames (CC BY)."""
import json, re, sys, unicodedata

import geonamescache as g
import pandas as pd

XLSX, LUGARES = sys.argv[3], sys.argv[4]  # los pasa preparar.py
N=lambda s: re.sub(r"\s+"," ",re.sub(r"[^a-z ]"," ",unicodedata.normalize("NFD",s.lower().replace("gral.","general")).encode("ascii","ignore").decode())).strip()
W=json.load(open(LUGARES, encoding="utf-8"))
R={r["id"]:N(r["name"].replace("Department","").replace("El Beni","Beni")) for r in W["regions"]}
P=[]
for c in W["cities"]:
    la=c.get("latitude"); lo=c.get("longitude")
    if la is None: continue
    rid=c.get("regionId") or (c.get("region") or {}).get("id")
    P.append((R.get(rid,""),{N(c["name"])}|{N(v) for k,v in (c.get("translations") or {}).items() if k in("es","en")},la,lo,c.get("population") or 0,"wd"))
A={"01":"chuquisaca","02":"cochabamba","03":"beni","04":"la paz","05":"oruro","06":"pando","07":"potosi","08":"santa cruz","09":"tarija"}
Q=[(A[c["admin1code"]],{N(c["name"])}|{N(z) for z in c["alternatenames"]},c["latitude"],c["longitude"],c["population"],"gn") for c in g.GeonamesCache(min_city_population=500).get_cities().values() if c["countrycode"]=="BO" and c["admin1code"] in A]
ALIAS={"nuestra senora de la paz":"la paz","porongo":"porongo","san juan de yapacani":"san juan","carmen rivero torrez":"carmen rivero torres","entre rios":"entre rios"}
def buscar(d,nm):
    d=N(d); al=[N(re.sub(r"\(.*?\)","",nm))]+[N(x) for x in re.findall(r"\((.*?)\)",nm)]; al+= [ALIAS[a] for a in al if a in ALIAS]
    al+=[re.sub(r"^(villa|puerto|san|santiago de|general) ","",a) for a in al if len(a.split())>1 and False]
    for F in (Q,P):
        for a in al:
            h=[p for p in F if p[0]==d and (a in p[1])]
            if h: return max(h,key=lambda p:p[4])
    for a in al:
        h=[p for p in P if p[0]==d and any(x in (a+" municipality","municipio de "+a,"municipio "+a,a+" municipio","villa "+a,"puerto "+a) or (len(a)>5 and x.startswith(a+" ")) for x in p[1])]
        if h: return max(h,key=lambda p:p[4])
Y=[f"y{a}" for a in range(1985,2026)]
def municipios():
    m=pd.read_excel(XLSX,sheet_name="pivot_ha"); m=m[m["class"]==24]
    return m.groupby(["territory_level_2","territory_level_3"],as_index=False)[Y].sum()
