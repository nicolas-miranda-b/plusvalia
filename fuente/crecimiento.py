"""python fuente/crecimiento.py - - <municipios.xlsx> <localidades.json>

Proyección a cinco años de hectáreas urbanas por municipio. Prueba hacia atrás: cada corte entrena solo con lo anterior."""
import numpy as np
from municipios import municipios, buscar, Y
from sklearn.ensemble import HistGradientBoostingRegressor
m=municipios(); X=m[Y].to_numpy(float); n,T=X.shape; an=np.arange(1985,2026)
xy=np.array([(lambda h:(h[2],h[3]) if h else (np.nan,np.nan))(buscar(a,b)) for a,b in zip(m.territory_level_2,m.territory_level_3)])
D=np.hypot((xy[:,None,0]-xy[None,:,0])*111,(xy[:,None,1]-xy[None,:,1])*106); np.fill_diagonal(D,np.inf); D=np.where(np.isfinite(D),D,1e9)
W=np.exp(-D/40)*(D<200); W/=np.maximum(W.sum(1,keepdims=True),1e-9)
dep=m.territory_level_2.to_numpy(); L=np.log(X+5); H=5
def rasgos(t):  # t: índice del último año conocido
    g=lambda k:(L[:,t]-L[:,max(0,t-k)])/k
    nac=lambda k: np.full(n,(np.log(X[:,t].sum())-np.log(X[:,max(0,t-k)].sum()))/k)
    gd=np.array([(np.log(X[dep==d,t].sum())-np.log(X[dep==d,max(0,t-5)].sum()))/5 for d in dep])
    v=np.std(np.diff(L[:,max(0,t-10):t+1],axis=1),axis=1)
    return np.c_[L[:,t],g(1),g(3),g(5),g(10),v,W@g(5),W@g(1),W@L[:,t],gd,nac(5)]
def ajustar(t,semilla=0,q=None):  # solo pares con objetivo <= t
    ts=[s for s in range(10,t-H+1)]
    if not ts: return None
    A=np.vstack([rasgos(s) for s in ts]); b=np.concatenate([(L[:,s+H]-L[:,s])/H for s in ts]); w=np.concatenate([np.sqrt(X[:,s]+5) for s in ts])
    kw=dict(max_iter=150,learning_rate=.05,max_leaf_nodes=8,min_samples_leaf=60,l2_regularization=5,random_state=semilla)
    return HistGradientBoostingRegressor(loss="absolute_error" if q is None else "quantile",quantile=q,**kw).fit(A,b,sample_weight=w)
def reglas(t):
    x=X[:,t]; r={"sin cambio":x.copy()}
    for k in (3,5,10): r[f"igual que últimos {k} años"]=np.maximum(x,x+(x-X[:,t-k])/k*H)
    r["mediana de reglas"]=np.median([r["igual que últimos 3 años"],r["igual que últimos 5 años"],r["igual que últimos 10 años"]],0); return r
def probar(ts):
    tab={}
    for t in ts:
        y=X[:,t+H]; p=reglas(t); f=ajustar(t)
        if f: p["modelo"]=np.maximum(np.exp(L[:,t]+np.maximum(f.predict(rasgos(t)),0)*H)-5,X[:,t]); p["modelo + regla"]=(p["modelo"]+p["igual que últimos 5 años"])/2
        for k,v in p.items(): tab.setdefault(k,{})[an[t]]=(np.abs(v-y).sum()/np.abs(y-X[:,t]).sum(), (v.sum()-y.sum())/(y.sum()-X[:,t].sum()), np.median(np.abs(v-y)/(y+5)))
    return tab
if __name__=="__main__":
    ts=[int(a)-1985 for a in (2003,2005,2008,2010,2012,2014,2015,2016,2018,2020)]
    r=probar(ts); print("error absoluto / crecimiento real (1 = tan malo como decir 'no crece'); sesgo del total")
    print("%-26s"%"",*[an[t] for t in ts]," media"); 
    for k,v in r.items(): print("%-26s"%k,*["%.2f"%v[an[t]][0] for t in ts]," %.3f"%np.mean([x[0] for x in v.values()]),"| sesgo",*["%+.2f"%v[an[t]][1] for t in ts])
