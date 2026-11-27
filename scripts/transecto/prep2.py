import sys,os,numpy as np,cv2
from prep import *
sys.path.insert(0,os.path.expanduser("~/work/models"))
from lpd_yunet import LPD_YuNet
_l={}
def plates(bgr,thr=0.6):
    out=[]; Hh,Ww=bgr.shape[:2]; y0=int(Hh*0.60)
    for scale in (1.0,0.5):
        img=bgr[y0:] if scale==1 else cv2.resize(bgr[y0:],None,fx=scale,fy=scale,interpolation=cv2.INTER_AREA)
        tw,th=640,480
        if scale not in _l: _l[scale]=LPD_YuNet(os.path.expanduser("~/work/models/lpd.onnx"),inputSize=[tw,th],confThreshold=thr)
        m=_l[scale]
        for y in range(0,max(1,img.shape[0]-th//3),th-96):
            for x in range(0,max(1,img.shape[1]-tw//3),tw-96):
                t=img[y:y+th,x:x+tw]
                if t.shape[0]<th or t.shape[1]<tw: t=cv2.copyMakeBorder(t,0,th-t.shape[0],0,tw-t.shape[1],cv2.BORDER_CONSTANT)
                r=m.infer(t)
                for d in r:
                    pts=d[:8].reshape(4,2); xs=(pts[:,0]+x)/scale; ys=(pts[:,1]+y)/scale+y0
                    out.append((int(xs.min()),int(ys.min()),int(xs.max()-xs.min()),int(ys.max()-ys.min()),float(d[8])))
    return out
def fix_sky(bgr_small,s):
    hsv=cv2.cvtColor(bgr_small,cv2.COLOR_BGR2HSV); S=hsv[...,1]; V=hsv[...,2]
    b,g,r=[bgr_small[...,i].astype(np.int16) for i in range(3)]
    gray=cv2.cvtColor(bgr_small,cv2.COLOR_BGR2GRAY)
    grad=cv2.GaussianBlur(np.abs(cv2.Laplacian(gray,cv2.CV_32F,ksize=3)),(0,0),6)
    h=s.shape[0]; pitch=70-(np.arange(h)[:,None]+0.5)/h*84
    s=s.copy()
    veg=(s==8)|(s==9)
    notgreen=(g-np.maximum(r,b)<4)&(V>125)&(S<70)
    s[veg&notgreen&(pitch>3)]=10
    other=np.isin(s,[0,1,2,3,4])
    skylike=(S<50)&(V>140)&(grad<3.0)
    s[other&skylike&(pitch>12)]=10
    return s
if __name__=="__main__":
    out=os.path.expanduser("~/mnt/2026-11-26/_transecto/teste")
    for n in sys.argv[1:]:
        c=crop(n); s0=segment(c); small=cv2.resize(c,(s0.shape[1],s0.shape[0]),interpolation=cv2.INTER_AREA); s=fix_sky(small,s0)
        f=faces(c); p=plates(c)
        print(n,"veg %.3f->%.3f ceu %.3f->%.3f"%((s0==8).mean(),(s==8).mean(),(s0==10).mean(),(s==10).mean()),"faces",len(f),"placas",[(x[2],x[3],round(x[4],2)) for x in p])
        ov=cv2.addWeighted(small,0.45,PAL[s],0.55,0); k=s.shape[1]/c.shape[1]
        for (x,y,w,h,sc) in f: cv2.rectangle(small,(int(x*k),int(y*k)),(int((x+w)*k),int((y+h)*k)),(0,255,255),2)
        for (x,y,w,h,sc) in p: cv2.rectangle(small,(int(x*k),int(y*k)),(int((x+w)*k),int((y+h)*k)),(255,0,255),2)
        cv2.imwrite(out+"/"+n[:8]+"_teste2.jpg",np.vstack([small[int(small.shape[0]*.45):],ov]),[cv2.IMWRITE_JPEG_QUALITY,75])
