import sys,os,glob,json,numpy as np,cv2,torch
sys.path.insert(0,os.path.expanduser("~/work/models"))
import bisenetv2 as B
B.BiSeNetV2.load_pretrain=lambda self: None
W,H=7680,3840
YAW=(-84,72); PIT=(70,-14)
X0=int((YAW[0]+180)/360*W); X1=int((YAW[1]+180)/360*W); Y0=int((90-PIT[0])/180*H); Y1=int((90-PIT[1])/180*H)
ROOT=os.path.expanduser("~/mnt/2026-11-26/DCIM")
_net=None
def net():
    global _net
    if _net is None:
        _net=B.BiSeNetV2(19,aux_mode='eval'); _net.head=B.SegmentHead(128,1024,19,up_factor=8,aux=False); r=_net.load_state_dict(torch.load(os.path.expanduser("~/work/models/bisenetv2_city.pth"),map_location="cpu",weights_only=True),strict=False); assert not r.missing_keys, r.missing_keys; _net.eval()
    return _net
MEAN=np.array([0.3257,0.3690,0.3223],np.float32); STD=np.array([0.2112,0.2148,0.2115],np.float32)
def crop(name):
    p=glob.glob(ROOT+"/*/"+name)[0]
    im=cv2.imread(p,cv2.IMREAD_COLOR)
    return im[Y0:Y1,X0:X1]
def segment(bgr,w=1536):
    h=int(round(bgr.shape[0]*w/bgr.shape[1]/32))*32
    x=cv2.resize(bgr,(w,h),interpolation=cv2.INTER_AREA)[:,:,::-1].astype(np.float32)/255
    x=torch.from_numpy(((x-MEAN)/STD).transpose(2,0,1)[None].copy())
    with torch.no_grad():
        lo=net()(x)[0]; lo=lo+torch.flip(net()(torch.flip(x,[3]))[0],[3])
    return lo.argmax(1)[0].numpy().astype(np.uint8)
_fd=None;_lp=None
def faces(bgr,thr=0.5):
    global _fd
    out=[]; th,tw=896,1280
    if _fd is None: _fd=cv2.FaceDetectorYN.create(os.path.expanduser("~/work/models/yunet.onnx"),"",(tw,th),thr,0.3,500)
    Hh,Ww=bgr.shape[:2]
    for y in range(0,Hh-th//2,th-128):
        for x in range(0,Ww-tw//2,tw-128):
            t=bgr[y:y+th,x:x+tw]
            if t.shape[0]<th or t.shape[1]<tw: t=cv2.copyMakeBorder(t,0,th-t.shape[0],0,tw-t.shape[1],cv2.BORDER_CONSTANT)
            _,f=_fd.detect(t)
            if f is not None:
                for r in f: out.append((int(r[0])+x,int(r[1])+y,int(r[2]),int(r[3]),float(r[14])))
    return out
PAL=np.zeros((19,3),np.uint8); PAL[[0,1]]=(128,64,128),(232,35,244); PAL[2:5]=(70,70,70); PAL[5:8]=(30,170,250); PAL[8]=(35,142,107); PAL[9]=(152,251,152); PAL[10]=(180,130,70); PAL[11:13]=(60,20,220); PAL[13:19]=(142,0,0)
if __name__=="__main__":
    out=os.path.expanduser("~/mnt/2026-11-26/_transecto/teste"); os.makedirs(out,exist_ok=True)
    import time
    for n in sys.argv[1:]:
        t=time.time(); c=crop(n); s=segment(c); f=faces(c)
        print(n,c.shape,"seg",s.shape,"faces",len(f),[x[2:] for x in f][:6],"t %.1fs"%(time.time()-t), {int(k):round(float((s==k).mean()),3) for k in np.unique(s)})
        small=cv2.resize(c,(s.shape[1],s.shape[0])); ov=cv2.addWeighted(small,0.45,PAL[s],0.55,0)
        for (x,y,w,h,sc) in f:
            k=s.shape[1]/c.shape[1]; cv2.rectangle(small,(int(x*k),int(y*k)),(int((x+w)*k),int((y+h)*k)),(0,255,255),2)
        cv2.imwrite(out+"/"+n[:8]+"_teste.jpg",np.vstack([small,ov]),[cv2.IMWRITE_JPEG_QUALITY,78])
