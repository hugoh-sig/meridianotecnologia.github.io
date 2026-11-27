# Borrão refeito a partir das fotos originais, com critério restrito às máscaras:
# rostos só sobre pessoa ou veículo; placas procuradas veículo a veículo; faixa de reserva estreita.
import sys,os,csv,json,time,numpy as np,cv2
sys.path.insert(0,os.path.expanduser("~/work/models"))
from prep import crop,faces
from placas_yolo import placas
O=os.path.expanduser("~/mnt/2026-11-26/_transecto/"); OUT=O+"web2/"; os.makedirs(OUT,exist_ok=True); LOG=os.path.expanduser("~/work/limpo.csv")
def blur(img,x0,y0,x1,y1,pad=0.3,mask=None,ret=False):
    H,W=img.shape[:2]; w=x1-x0; h=y1-y0; a=max(0,int(x0-w*pad)); b=max(0,int(y0-h*pad)); c=min(W,int(x1+w*pad)); d=min(H,int(y1+h*pad))
    if c-a<3 or d-b<3: return
    s=max(4,max(c-a,d-b)*0.22); reg=img[b:d,a:c]; br=cv2.GaussianBlur(reg,(0,0),s)
    s=max(s,6) if ret else s
    al=np.zeros(reg.shape[:2],np.float32)
    if ret: al[:]=1
    elif mask is None: cv2.ellipse(al,((c-a)//2,(d-b)//2),(max(1,int((c-a)*0.5)),max(1,int((d-b)*0.5))),0,0,360,1,-1)
    if mask is not None: al=mask[b:d,a:c].astype(np.float32)
    al=(al if ret else cv2.GaussianBlur(al,(0,0),max(1.5,s*0.25)))[...,None]; img[b:d,a:c]=(reg*(1-al)+br*al).astype(np.uint8)
def processa(n):
    c=crop(n+".36P"); H,W=c.shape[:2]; m=cv2.imread(O+"mascaras/"+n+".png",0); k=W/m.shape[1]
    pes=cv2.dilate(np.isin(m,[11,12]).astype(np.uint8),np.ones((9,9),np.uint8)); vei=np.isin(m,[13,14,15,16,17,18]).astype(np.uint8)
    st={"rostos":0,"cabecas":0,"placas":0,"reserva":0}
    for (x,y,w,h,sc) in faces(c):
        cx,cy=int((x+w/2)/k),int((y+h/2)/k)
        if 0<=cy<m.shape[0] and 0<=cx<m.shape[1] and (pes[cy,cx] or vei[cy,cx]) and w<=260: blur(c,x,y,x+w,y+h,0.35); st["rostos"]+=1
    nn,lab,S,_=cv2.connectedComponentsWithStats(np.isin(m,[11,12]).astype(np.uint8),connectivity=8)
    for i in range(1,nn):
        x,y,w,h,a=S[i]
        if h<12 or a<40: continue
        sw=max(10,int(0.35*h)); mm=lab[y:y+h,x:x+w]==i
        for xs in range(0,w,sw):
            rows=np.where(mm[:,xs:xs+sw].any(1))[0]
            if len(rows)<8: continue
            yt,yb=rows[0],rows[-1]; ws=min(sw,w-xs); blur(c,(x+xs)*k,(y+yt)*k,(x+xs+ws)*k,(y+yt+(yb-yt)*0.28)*k,0.15); st["cabecas"]+=1
    for (a0,b0,a1,b1,cf) in placas(c):
        pw=a1-a0; ph=b1-b0
        if 8<=pw<=340 and 4<=ph<=170 and 1.2<=pw/max(1.0,ph)<=7: blur(c,a0,b0,a1,b1,0.35,ret=True); st["placas"]+=1
    cv2.imwrite(OUT+n+".jpg",cv2.resize(c,(2400,int(round(H*2400/W))),interpolation=cv2.INTER_AREA),[cv2.IMWRITE_JPEG_QUALITY,88])
    return st
if __name__=="__main__":
    nomes=sys.argv[1:] or [a[:8] for a in json.load(open(O+"_lista_fotos_publicadas.json"))["fotos"]]
    feitos=set(l.split(",")[0] for l in open(LOG)) if os.path.exists(LOG) and len(sys.argv)==1 else set()
    t0=time.time(); f=open(LOG,"a")
    for n in nomes:
        if n in feitos: continue
        if time.time()-t0>150: break
        s=processa(n); f.write("%s,%d,%d,%d\n"%(n,s["rostos"],s["cabecas"],s["placas"])); f.flush()
        if len(sys.argv)>1: print(n,s)
    print("total no log:",sum(1 for _ in open(LOG)))
