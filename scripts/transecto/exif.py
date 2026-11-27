import exifread, glob, os, json, struct, sys, collections
root=os.path.expanduser("~/mnt/2026-11-26/DCIM")
fs=sorted(glob.glob(root+"/*/*.36P"), key=lambda p:int(os.path.basename(p)[4:8]))
def segs(p):
    out=[]
    with open(p,"rb") as f:
        assert f.read(2)==b"\xff\xd8"
        while True:
            m=f.read(4)
            if len(m)<4 or m[0]!=0xff: break
            L=struct.unpack(">H",m[2:])[0]
            head=f.read(min(L-2,40)); f.seek(L-2-len(head),1)
            out.append((hex(m[1]),L,head[:32]))
            if m[1]==0xda: break
    return out
print(len(fs))
for s in segs(fs[20]): print(s)
with open(fs[20],"rb") as f: t=exifread.process_file(f,details=True)
for k,v in t.items():
    if k!="JPEGThumbnail": print(k,"=",str(v)[:120])
def dms(v): 
    a=[x.num/x.den for x in v.values]; return a[0]+a[1]/60+a[2]/3600
rows=[]; miss=0
for p in fs:
    with open(p,"rb") as f: t=exifread.process_file(f,details=False)
    try:
        la=-dms(t["GPS GPSLatitude"]) if str(t["GPS GPSLatitudeRef"])=="S" else dms(t["GPS GPSLatitude"])
        lo=-dms(t["GPS GPSLongitude"]) if str(t["GPS GPSLongitudeRef"])=="W" else dms(t["GPS GPSLongitude"])
        al=t.get("GPS GPSAltitude"); al=al.values[0].num/al.values[0].den if al else None
    except Exception as e: la=lo=al=None; miss+=1
    rows.append([os.path.basename(p),str(t.get("EXIF DateTimeOriginal")),str(t.get("EXIF SubSecTimeOriginal")),la,lo,al,str(t.get("GPS GPSDate")),str(t.get("GPS GPSTimeStamp")),str(t.get("EXIF ExposureTime")),str(t.get("EXIF ISOSpeedRatings")),os.path.getsize(p)])
json.dump(rows,open(os.path.expanduser("~/work/photos.json"),"w"))
print("sem gps",miss,"de",len(rows))
for r in rows[:3]+rows[10:13]+rows[-2:]: print(r)
