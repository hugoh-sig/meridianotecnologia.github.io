import fitdecode, sys, collections, json, math, datetime
def hav(a,b):
    R=6371000; p1,p2=math.radians(a[0]),math.radians(b[0]); dl=math.radians(b[1]-a[1])
    h=math.sin((p2-p1)/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(h))
for path in sys.argv[1:]:
    print("=====",path)
    cnt=collections.Counter(); fields=collections.defaultdict(set); recs=[]; once={}
    with fitdecode.FitReader(path) as fr:
        for fm in fr:
            if not isinstance(fm, fitdecode.FitDataMessage): continue
            cnt[fm.name]+=1
            for f in fm.fields: fields[fm.name].add(f.name)
            if fm.name=="record":
                recs.append({f.name:f.value for f in fm.fields})
            elif fm.name in("file_id","device_info","session","sport","activity","lap","event","user_profile","file_creator","device_settings") and cnt[fm.name]<=3:
                print(fm.name,{f.name:(f.value if not isinstance(f.value,(bytes,tuple)) else str(f.value)[:40]) for f in fm.fields if f.value is not None and not f.name.startswith("unknown")})
    print("msgs",dict(cnt))
    print("record fields",sorted(fields["record"]))
    sc=180/2**31
    pts=[(r["timestamp"],r["position_lat"]*sc,r["position_long"]*sc,r) for r in recs if r.get("position_lat") is not None]
    print("records",len(recs),"com posicao",len(pts))
    if pts:
        print("inicio UTC",pts[0][0],"fim UTC",pts[-1][0])
        dts=[(pts[i+1][0]-pts[i][0]).total_seconds() for i in range(len(pts)-1)]
        print("dt",collections.Counter(dts).most_common(6))
        d=sum(hav(pts[i][1:3],pts[i+1][1:3]) for i in range(len(pts)-1))
        la=[p[1] for p in pts]; lo=[p[2] for p in pts]
        print("dist m",round(d),"bbox",min(la),min(lo),max(la),max(lo))
        print("primeiro",pts[0][1],pts[0][2],"ultimo",pts[-1][1],pts[-1][2])
        for k in ["enhanced_altitude","altitude","enhanced_speed","speed","heart_rate","cadence","temperature","power","distance","gps_accuracy"]:
            v=[r[k] for r in recs if r.get(k) is not None]
            if v: print(k,len(v),min(v),max(v),round(sum(v)/len(v),2))
        out=path.split("/")[-1]+".json"
        json.dump([[p[0].isoformat(),p[1],p[2],p[3].get("enhanced_altitude"),p[3].get("enhanced_speed"),p[3].get("distance")] for p in pts],open(out,"w"))
