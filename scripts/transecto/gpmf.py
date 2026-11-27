import struct
TY={b'b':'b',b'B':'B',b's':'h',b'S':'H',b'l':'i',b'L':'I',b'f':'f',b'd':'d',b'j':'q',b'J':'Q'}
def parse(buf,off=0,end=None,depth=0):
    end=len(buf) if end is None else end
    while off+8<=end:
        key=buf[off:off+4]; t=buf[off+4:off+5]; ss=buf[off+5]; n=struct.unpack(">H",buf[off+6:off+8])[0]
        if key==b'\0\0\0\0': break
        size=ss*n; data=buf[off+8:off+8+size]
        if t==b'\0':
            yield (depth,key,'nest',None,n)
            yield from parse(buf,off+8,off+8+size,depth+1)
        else:
            yield (depth,key,t,data,(ss,n))
        off+=8+((size+3)&~3)
def val(t,data,ss,n):
    if t in(b'c',b'U'): return data.rstrip(b'\0').decode('latin1')
    if t==b'F': return data.decode('latin1')
    if t in TY:
        c=TY[t]; k=ss//struct.calcsize(c)
        v=struct.unpack(">"+c*(k*n),data[:ss*n])
        return [v[i*k:(i+1)*k] for i in range(n)] if k>1 else list(v)
    return data[:24]
