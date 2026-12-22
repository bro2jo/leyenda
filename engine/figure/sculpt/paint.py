"""Painting in 3D: rasterise a mesh into its uv atlas, so every texel knows where on him it is."""
import numpy as np, numba as nb
@nb.njit(cache=True)
def raster(uv,P,T,n):
    out=np.zeros((n,n,P.shape[1]),np.float32); hit=np.zeros((n,n),np.uint8)
    for t in range(T.shape[0]):
        a,b,c=T[t]; x0,y0=uv[a]; x1,y1=uv[b]; x2,y2=uv[c]
        d=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
        if abs(d)<1e-9: continue
        for y in range(max(0,int(min(y0,y1,y2))-1),min(n-1,int(max(y0,y1,y2))+1)+1):
            for x in range(max(0,int(min(x0,x1,x2))-1),min(n-1,int(max(x0,x1,x2))+1)+1):
                u=((y1-y2)*(x-x2)+(x2-x1)*(y-y2))/d; v=((y2-y0)*(x-x2)+(x0-x2)*(y-y2))/d; w=1-u-v
                if u>=-.02 and v>=-.02 and w>=-.02:
                    for k in range(P.shape[1]): out[y,x,k]=u*P[a,k]+v*P[b,k]+w*P[c,k]
                    hit[y,x]=1
    return out,hit
def ss(a,b,x):
    t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def value_noise(P,f,seed=0):
    """smooth noise at 3D points (any leading shape)"""
    Q=P*f; i=np.floor(Q).astype(np.int64); t=Q-i; t=t*t*(3-2*t); r=0
    def h(a,b,c):
        x=(a*73856093)^(b*19349663)^(c*83492791)^(seed*2654435761); x=(x^(x>>13))*1274126177&0xffffffff; return ((x^(x>>16))&0xffff)/65535.
    for dx in (0,1):
        for dy in (0,1):
            for dz in (0,1):
                w=(t[...,0] if dx else 1-t[...,0])*(t[...,1] if dy else 1-t[...,1])*(t[...,2] if dz else 1-t[...,2]); r=r+w*h(i[...,0]+dx,i[...,1]+dy,i[...,2]+dz)
    return r
def fbm(P,f,o=4,seed=0):
    s=0;a=.5
    for k in range(o): s=s+a*value_noise(P,f*2**k,seed+k*17); a*=.5
    return s/(1-.5**o)
