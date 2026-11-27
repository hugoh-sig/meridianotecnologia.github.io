import json,math,datetime,bisect,collections,statistics as st
def hav(a,b):
    R=6371000; p1,p2=math.radians(a[0]),math.radians(b[0]); dl=math.radians(b[1]-a[1])
    h=math.sin((p2-p1)/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(h))
ph=json.load(open("photos.json"))
tz=datetime.timezone(datetime.timedelta(hours=-3))
G=[]
for f in ["2026-11-26-13-35-44.fit.json","2026-11-26-16-57-55.fit.json"]:
    for r in json.load(open(f)): G.append((datetime.datetime.fromisoformat(r[0]).timestamp(),r[1],r[2],r[3],r[4]))
G.sort(); gt=[g[0] for g in G]
def garmin(t):
    i=bisect.bisect_left(gt,t)
    if i==0 or i>=len(G) or gt[i]-gt[i-1]>5: return None
    a,b=G[i-1],G[i]; w=(t-a[0])/(b[0]-a[0])
    return (a[1]+w*(b[1]-a[1]),a[2]+w*(b[2]-a[2]),a[3]+w*(b[3]-a[3]) if a[3] is not None else None,a[4])
rows=[]
for r in ph:
    t=datetime.datetime.strptime(r[1],"%Y:%m:%d %H:%M:%S").replace(tzinfo=tz).timestamp()+int(r[2].strip() or 0)/10000
    gps_t=None
    if r[6]!="None":
        h,m,s=[float(eval(x)) for x in r[7].strip("[]").split(",")]
        gps_t=datetime.datetime.strptime(r[6],"%Y:%m:%d").replace(tzinfo=datetime.timezone.utc).timestamp()+h*3600+m*60+s
    rows.append(dict(n=r[0],t=t,la=r[3],lo=r[4],al=r[5],gt=gps_t,g=garmin(t)))
seq=collections.defaultdict(list)
for r in rows: seq[r["n"][:4]].append(r)
print("sem GPS por sequencia:",{k:sum(1 for r in v if r["la"] is None) for k,v in seq.items()})
nog=[r["n"] for r in rows if r["la"] is None]; print("sem gps: de",nog[0],"a",nog[-1], "contiguo" )
print("fotos dentro da janela Garmin:",sum(1 for r in rows if r["g"]),"de",len(rows)," | sem GPS proprio mas com Garmin:",sum(1 for r in rows if r["la"] is None and r["g"]))
for off in [-2,-1,0,1,2,3]:
    d=[]
    for r in rows:
        if r["la"] is None: continue
        g=garmin(r["t"]+off)
        if g: d.append(hav((r["la"],r["lo"]),g[:2]))
    print("offset",off,"s  n",len(d),"mediana",round(st.median(d),1),"p90",round(sorted(d)[int(.9*len(d))],1),"max",round(max(d),1))
dal=[r["al"]-r["g"][2] for r in rows if r["la"] is not None and r["g"] and r["g"][2] is not None]
print("alt GoPro - Garmin: mediana",round(st.median(dal),1),"min",round(min(dal),1),"max",round(max(dal),1))
dt=[r["gt"]-r["t"] for r in rows if r["gt"]]; print("GPS time - relogio camera: mediana",round(st.median(dt),2),min(dt),max(dt))
# spacing
for k,v in seq.items():
    P=[(r["la"],r["lo"]) if r["la"] is not None else (r["g"][:2] if r["g"] else None) for r in v]
    sp=[hav(P[i],P[i+1]) for i in range(len(P)-1) if P[i] and P[i+1]]
    if sp: print(k,"fotos",len(v),"percurso m",round(sum(sp)),"espacamento mediana",round(st.median(sp),1),"p90",round(sorted(sp)[int(.9*len(sp))],1),"max",round(max(sp),1),"parado(<1m)",sum(1 for s in sp if s<1))
    sv=[r["g"][3]*3.6 for r in v if r["g"] and r["g"][3] is not None]
    if sv: print("   vel km/h mediana",round(st.median(sv),1),"max",round(max(sv),1))
json.dump(rows,open("rows.json","w"))
# simplified track for mapping
print("TRACK1",[ (round(g[1],5),round(g[2],5)) for g in G if g[0]<1795720000][::70])
print("TRACK2",[ (round(g[1],5),round(g[2],5)) for g in G if g[0]>1795720000][::100])
