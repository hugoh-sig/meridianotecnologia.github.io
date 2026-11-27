# Corte de privacidade: exclui os primeiros CORTE_M metros do percurso e renumera segmentos e distâncias.
import csv,json,math,os,statistics as st
CORTE_M=500; NS=CORTE_M//50
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"; P=B+"pacote_site/transecto/dados/"; os.makedirs(P,exist_ok=True)
fotos=[r for r in csv.DictReader(open(B+"trilha/fotos.csv")) if r["manter"]=="True" and int(r["seg"])>=NS]
cz=[r for r in csv.DictReader(open(B+"cruzamento/cruzamento_segmentos.csv")) if int(r["seg"])>=NS]
ind={r["arquivo"]:r for r in csv.DictReader(open(B+"rua/indicadores_fotos.csv"))}
n=len(cz); f=lambda r,k:float(r[k])
def rank(a):
    o=sorted(range(len(a)),key=lambda i:a[i]); r=[0]*len(a)
    for k,i in enumerate(o): r[i]=k
    return r
def pear(a,b):
    ma,mb=st.mean(a),st.mean(b); return sum((x-ma)*(y-mb) for x,y in zip(a,b))/math.sqrt(sum((x-ma)**2 for x in a)*sum((y-mb)**2 for y in b))
c=lambda k:[f(r,k) for r in cz]
rv,rn=rank(c("rua_verde")),rank(c("ndvi_atual"))
for i,r in enumerate(cz):
    r["seg"]=int(r["seg"])-NS; r["dist_ini_m"]=r["seg"]*50; r["discordancia"]=round((rv[i]-rn[i])/n,3)
w=csv.DictWriter(open(P+"cruzamento_segmentos.csv","w",newline=""),list(cz[0])); w.writeheader(); w.writerows(cz)
d0=CORTE_M
for r in fotos: r["seg"]=int(r["seg"])-NS; r["dist_m"]=round(float(r["dist_m"])-d0,1)
b=json.load(open(B+"orbital/corredor.json"))
D={"limites":{k:b[k] for k in("oeste","sul","leste","norte")},
 "fotos":[{"f":r["arquivo"][:8],"lat":round(float(r["lat"]),6),"lon":round(float(r["lon"]),6),"d":round(r["dist_m"]),"s":r["seg"],"h":r["hora"],"alt":float(r["alt_m"])} for r in fotos],
 "segs":[{"s":r["seg"],"verde":f(r,"rua_verde"),"ceu":f(r,"rua_ceu"),"edif":f(r,"rua_edificacao"),"ndvi":f(r,"ndvi_atual"),"lst":f(r,"lst_atual"),"copa":f(r,"cob_dossel"),"dparque":f(r,"dist_parque_m"),"disc":f(r,"discordancia")} for r in cz]}
json.dump(D,open(P+"transecto.json","w"),separators=(",",":"))
cols=list(next(iter(ind.values())))
w=csv.DictWriter(open(P+"indicadores_fotos.csv","w",newline=""),cols); w.writeheader(); w.writerows([ind[r["arquivo"]] for r in fotos])
gj=json.load(open(B+"trilha/segmentos.geojson")); cd={r["seg"]:r for r in cz}; feats=[]
for ft in gj["features"]:
    s=ft["properties"]["seg"]-NS
    if s<0: continue
    p=ft["properties"]; p["seg"]=s; p["dist_ini_m"]=s*50; p["discordancia"]=f(cd[s],"discordancia"); feats.append(ft)
gj["features"]=feats; json.dump(gj,open(P+"segmentos.geojson","w"))
json.dump({"fotos":[r["arquivo"] for r in fotos]},open(B+"pacote_site/_lista_fotos.json","w"))
# ---------------- números para os textos
print("fotos",len(fotos),"segs",n,"percurso m",fotos[-1]["dist_m"],"hora",fotos[0]["hora"],fotos[-1]["hora"])
print("verde min/med/max %.3f %.3f %.3f | ndvi %.3f %.3f %.3f | lst %.1f %.1f %.1f"%(min(c("rua_verde")),st.mean(c("rua_verde")),max(c("rua_verde")),min(c("ndvi_atual")),st.mean(c("ndvi_atual")),max(c("ndvi_atual")),min(c("lst_atual")),st.mean(c("lst_atual")),max(c("lst_atual"))))
for a,bb in (("rua_verde","ndvi_atual"),("rua_verde","cob_dossel"),("ndvi_atual","cob_dossel"),("rua_verde","lst_atual"),("ndvi_atual","lst_atual"),("rua_ceu","lst_atual")): print(a,bb,"%.2f"%pear(c(a),c(bb)))
print("spearman verde x ndvi %.2f"%pear(rv,rn))
v=c("rua_verde"); nd=c("ndvi_atual"); print("autocorr lag1 verde %.2f ndvi %.2f"%(pear(v[:-1],v[1:]),pear(nd[:-1],nd[1:])))
pos=[r for r in cz if r["discordancia"]>=0.25]; neg=[r for r in cz if r["discordancia"]<=-0.25]; mid=[r for r in cz if abs(r["discordancia"])<0.25]
for nm,G in (("rua>sat",pos),("sat>rua",neg),("conc",mid)):
    print(nm,len(G),[r["seg"] for r in G],"verde %.2f ndvi %.2f copa %.2f dparque med %.0f"%(st.mean(f(r,"rua_verde") for r in G),st.mean(f(r,"ndvi_atual") for r in G),st.mean(f(r,"cob_dossel") for r in G),st.median(f(r,"dist_parque_m") for r in G)))
for r in pos+neg: print("  seg",r["seg"],"verde %.2f ndvi %.2f copa %.2f dparque %.1f D %+.2f"%(f(r,"rua_verde"),f(r,"ndvi_atual"),f(r,"cob_dossel"),f(r,"dist_parque_m"),r["discordancia"]))
print("parque<50m:",[r["seg"] for r in cz if f(r,"dist_parque_m")<50])
S=sorted(cz,key=lambda r:f(r,"rua_verde")); t=n//3
for nm,G in (("baixo",S[:t]),("medio",S[t:2*t]),("alto",S[2*t:])): print(nm,len(G),"lst %.1f"%st.mean(f(r,"lst_atual") for r in G))
import numpy as np
X=np.c_[np.ones(n),nd,c("cob_dossel")]; y=np.array(v); bb,_,_,_=np.linalg.lstsq(X,y,rcond=None); print("R2 conj %.2f | ndvi %.2f"%(1-((y-X@bb)**2).sum()/((y-y.mean())**2).sum(),pear(v,nd)**2))
for s0 in (24,54,72): print("destaque antigo",s0,"-> novo",s0-NS, "km %.2f"%((s0-NS)*0.05), {k:cd[s0-NS][k] for k in ("rua_verde","ndvi_atual","cob_dossel","lst_atual","dist_parque_m")})
gps=[r for r in fotos if r["fonte_pos"]=="garmin"]; print("fotos via garmin no trecho publicado",len(gps))
