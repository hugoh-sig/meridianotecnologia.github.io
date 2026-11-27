import json,math,datetime,bisect,csv,os,statistics as st
OUT=os.path.expanduser("~/mnt/2026-11-26/_transecto/trilha")
tz=datetime.timezone(datetime.timedelta(hours=-3))
def hav(a,b):
    R=6371000; p1,p2=math.radians(a[0]),math.radians(b[0]); dl=math.radians(b[1]-a[1])
    h=math.sin((p2-p1)/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(h))
def brg(a,b):
    p1,p2=math.radians(a[0]),math.radians(b[0]); dl=math.radians(b[1]-a[1])
    return (math.degrees(math.atan2(math.sin(dl)*math.cos(p2),math.cos(p1)*math.sin(p2)-math.sin(p1)*math.cos(p2)*math.cos(dl)))+360)%360
G=[(datetime.datetime.fromisoformat(r[0]).timestamp(),r[1],r[2],r[3],r[4]) for r in json.load(open("2026-11-26-13-35-44.fit.json"))]
gt=[g[0] for g in G]
LAG=3.0
def garmin(t):
    t=t+LAG
    i=bisect.bisect_left(gt,t)
    if i==0 or i>=len(G) or gt[i]-gt[i-1]>5: return None
    a,b=G[i-1],G[i]; w=(t-a[0])/(b[0]-a[0])
    return [a[k]+w*(b[k]-a[k]) for k in (1,2,3,4)]
rows=[r for r in json.load(open("rows.json")) if r["n"].startswith("GSAB")]
off=st.median(r["gt"]-r["t"] for r in rows if r["gt"])
res=[]
for r in rows:
    if r["gt"] and r["la"] is not None:
        g=garmin(r["gt"]); 
        if g: res.append(hav((r["la"],r["lo"]),g[:2]))
print("relogio camera -> GPS: +%.2fs | residuo GoPro x Garmin em tempo GPS: mediana %.1f m, p90 %.1f m"%(off,st.median(res),sorted(res)[int(.9*len(res))]))
pts=[]
for r in rows:
    t=r["gt"] if r["gt"] else r["t"]+off
    g=garmin(t)
    if r["la"] is not None: la,lo,src=r["la"],r["lo"],"gopro"
    elif g: la,lo,src=g[0],g[1],"garmin"
    else: continue
    pts.append(dict(arquivo=r["n"],t=t,lat=la,lon=lo,fonte_pos=src,alt_m=round(g[2],1) if g else None,vel_kmh=round(g[3]*3.6,1) if g else None))
print("fotos posicionadas",len(pts),"de",len(rows),"| via garmin",sum(1 for p in pts if p["fonte_pos"]=="garmin"))
d=0; 
for i,p in enumerate(pts):
    if i: d+=hav((pts[i-1]["lat"],pts[i-1]["lon"]),(p["lat"],p["lon"]))
    p["dist_m"]=round(d,1)
# rumo: usa vizinhos a >=8 m
for i,p in enumerate(pts):
    a=i; b=i
    while a>0 and p["dist_m"]-pts[a]["dist_m"]<8: a-=1
    while b<len(pts)-1 and pts[b]["dist_m"]-p["dist_m"]<8: b+=1
    p["rumo"]=round(brg((pts[a]["lat"],pts[a]["lon"]),(pts[b]["lat"],pts[b]["lon"])))
    p["seg"]=int(p["dist_m"]//50)
    p["hora"]=datetime.datetime.fromtimestamp(p["t"],tz).strftime("%H:%M:%S")
# foto util: avanco >=3 m desde a ultima mantida
last=-1e9
for p in pts:
    p["manter"]= p["dist_m"]-last>=3
    if p["manter"]: last=p["dist_m"]
keep=[p for p in pts if p["manter"]]
print("percurso %.0f m | fotos uteis (>=3 m de avanco): %d | segmentos de 50 m: %d"%(d,len(keep),pts[-1]["seg"]+1))
cols=["arquivo","hora","lat","lon","alt_m","vel_kmh","rumo","dist_m","seg","fonte_pos","manter"]
with open(OUT+"/fotos.csv","w",newline="") as f:
    w=csv.DictWriter(f,cols,extrasaction="ignore"); w.writeheader(); w.writerows(pts)
fc=lambda feats:{"type":"FeatureCollection","features":feats}
json.dump(fc([{"type":"Feature","geometry":{"type":"Point","coordinates":[round(p["lon"],7),round(p["lat"],7)]},"properties":{k:p[k] for k in cols}} for p in pts]),open(OUT+"/fotos.geojson","w"))
segs={}
for p in pts: segs.setdefault(p["seg"],[]).append(p)
feats=[]; ids=sorted(segs)
for s in ids:
    ps=segs[s][:]
    if s+1 in segs: ps.append(segs[s+1][0])
    if len(ps)<2: continue
    al=[p["alt_m"] for p in segs[s] if p["alt_m"] is not None]; ve=[p["vel_kmh"] for p in segs[s] if p["vel_kmh"] is not None]
    feats.append({"type":"Feature","geometry":{"type":"LineString","coordinates":[[round(p["lon"],7),round(p["lat"],7)] for p in ps]},
      "properties":{"seg":s,"dist_ini_m":s*50,"n_fotos":len(segs[s]),"n_uteis":sum(1 for p in segs[s] if p["manter"]),"alt_m":round(st.mean(al),1) if al else None,"vel_kmh":round(st.mean(ve),1) if ve else None,"foto_ref":[p for p in segs[s] if p["manter"]][0]["arquivo"] if any(p["manter"] for p in segs[s]) else segs[s][0]["arquivo"]}})
json.dump(fc(feats),open(OUT+"/segmentos.geojson","w"))
print("segmentos gravados",len(feats),"| sem foto util:",sum(1 for f in feats if f["properties"]["n_uteis"]==0),"| fotos/seg mediana",st.median(f["properties"]["n_fotos"] for f in feats))
al=[p["alt_m"] for p in pts if p["alt_m"]]; print("altitude",min(al),max(al),"| bbox",min(p["lat"] for p in pts),min(p["lon"] for p in pts),max(p["lat"] for p in pts),max(p["lon"] for p in pts))
