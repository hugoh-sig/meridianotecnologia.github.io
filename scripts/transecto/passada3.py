# Terceira passada, determinística: em todo veículo próximo (largura >= 150 px na imagem publicada),
# borra a faixa inferior da carroceria (onde fica a placa), limitada à máscara do veículo.
import os,glob,csv,numpy as np,cv2
O=os.path.expanduser("~/mnt/2026-11-26/_transecto/"); n_img=n_v=0
for p in sorted(glob.glob(O+"web/GSAB*.jpg")):
    b=os.path.basename(p)[:8]; mp=O+"mascaras/"+b+".png"
    if not os.path.exists(mp): continue
    im=cv2.imread(p); H,W=im.shape[:2]; m=cv2.imread(mp,0); k=W/m.shape[1]
    veic=np.isin(m,[13,14,15,16,17,18]).astype(np.uint8)
    n,lab,st,_=cv2.connectedComponentsWithStats(veic,connectivity=8); alvo=np.zeros(m.shape,np.uint8); c=0
    for i in range(1,n):
        x,y,w,h,a=st[i]
        if w<72 or h<24: continue
        y0=int(y+0.42*h); y1=int(y+0.97*h)+1
        alvo[y0:y1,x:x+w]|=(lab[y0:y1,x:x+w]==i).astype(np.uint8); c+=1
    if not c: continue
    alvo=cv2.dilate(alvo,np.ones((5,5),np.uint8))
    A=cv2.resize(alvo,(W,H),interpolation=cv2.INTER_NEAREST).astype(bool)
    borr=cv2.GaussianBlur(im,(0,0),16)
    A3=cv2.GaussianBlur(A.astype(np.float32),(0,0),4)[...,None]
    im=(im*(1-A3)+borr*A3).astype(np.uint8)
    cv2.imwrite(p,im,[cv2.IMWRITE_JPEG_QUALITY,88]); n_img+=1; n_v+=c
print("imagens alteradas",n_img,"veiculos",n_v)
