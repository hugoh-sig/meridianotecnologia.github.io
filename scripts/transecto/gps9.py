import sys,struct,math,datetime,json,collections,statistics as st; sys.path.insert(0,".")
from gpmf import *
def hav(a,b):
    R=6371000; p1,p2=math.radians(a[0]),math.radians(b[0]); dl=math.radians(b[1]-a[1])
    h=math.sin((p2-p1)/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(h))
E=datetime.datetime(2000,1,1,tzinfo=datetime.timezone.utc)
for n in sys.argv[1:]:
    b=open(n,"rb").read(); P=[]
    for d,k,t,data,m in parse(b):
        if k==b'GPS9' and t!='nest':
            for i in range(m[1]):
                v=struct.unpack(">7i2H",data[i*32:(i+1)*32])
                P.append((E+datetime.timedelta(days=v[5],seconds=v[6]/1000),v[0]/1e7,v[1]/1e7,v[2]/1000,v[3]/1000,v[7]/100,v[8]))
    print("=====",n,"amostras GPS9",len(P))
    fx=collections.Counter(p[6] for p in P); print("fix",dict(fx))
    V=[p for p in P if p[6]>=2]
    if not V: print("sem fix"); continue
    print("UTC",V[0][0],"->",V[-1][0],"| local",(V[0][0]-datetime.timedelta(hours=3)).strftime("%d/%m %H:%M:%S"),"->",(V[-1][0]-datetime.timedelta(hours=3)).strftime("%H:%M:%S"))
    dts=[(V[i+1][0]-V[i][0]).total_seconds() for i in range(len(V)-1)]
    if dts: print("dt mediana",round(st.median(dts),3),"max",max(dts))
    print("DOP mediana",st.median(p[5] for p in V),"max",max(p[5] for p in V))
    d=sum(hav(V[i][1:3],V[i+1][1:3]) for i in range(len(V)-1))
    print("dist m",round(d),"vel max km/h",round(max(p[4] for p in V)*3.6,1),"alt",min(p[3] for p in V),max(p[3] for p in V))
    print("inicio",V[0][1:3],"fim",V[-1][1:3],"bbox",min(p[1] for p in V),min(p[2] for p in V),max(p[1] for p in V),max(p[2] for p in V))
    json.dump([[p[0].timestamp(),p[1],p[2],p[3],p[4]] for p in V],open(n+".json","w"))
    step=max(1,len(V)//18); print("TRACK",[(round(p[1],5),round(p[2],5)) for p in V[::step]])
