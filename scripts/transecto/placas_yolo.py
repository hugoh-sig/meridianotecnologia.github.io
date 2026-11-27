import os,numpy as np,cv2
from open_image_models import LicensePlateDetector
_D=None
def det():
    global _D
    if _D is None: _D=LicensePlateDetector(detection_model="yolo-v9-s-608-license-plate-end2end",conf_thresh=0.20)
    return _D
def placas(c):
    H,W=c.shape[:2]; y0=int(H*0.42); out=[]
    for sc in (1.0,0.5):
        b=c[y0:] if sc==1 else cv2.resize(c[y0:],None,fx=sc,fy=sc,interpolation=cv2.INTER_AREA)
        T=608
        for ty in range(0,max(1,b.shape[0]-T//3),T-120):
            for tx in range(0,max(1,b.shape[1]-T//3),T-120):
                t=b[ty:ty+T,tx:tx+T]
                if t.shape[0]<T or t.shape[1]<T: t=cv2.copyMakeBorder(t,0,T-t.shape[0],0,T-t.shape[1],cv2.BORDER_CONSTANT)
                for r in det().predict(np.ascontiguousarray(t)):
                    bb=r.bounding_box; out.append(((bb.x1+tx)/sc,(bb.y1+ty)/sc+y0,(bb.x2+tx)/sc,(bb.y2+ty)/sc+y0,float(r.confidence)))
    return out
if __name__=="__main__":
    import sys,time
    from prep import crop
    O=os.path.expanduser("~/mnt/2026-11-26/_transecto/")
    rows=[]
    for n in sys.argv[1:]:
        t=time.time(); c=crop(n+".36P"); p=placas(c); print(n,len(p),[(int(x[2]-x[0]),round(x[4],2)) for x in p],"%.1fs"%(time.time()-t))
        for (a,b,cc,d,s) in p: cv2.rectangle(c,(int(a),int(b)),(int(cc),int(d)),(255,0,255),4)
        rows.append(cv2.resize(c,(1600,861))[441:861])
    cv2.imwrite(O+"auditoria/yolo_teste.jpg",np.vstack(rows),[cv2.IMWRITE_JPEG_QUALITY,84])
