"""Mesh tools: Catmull-Clark as a matrix (so weights and expression shapes subdivide with the surface), seams, normals, export."""
import json,gzip,struct,os
import numpy as np, scipy.sparse as sp
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','parts')
def compact(F):
    u,i=np.unique(F,return_inverse=True); return u,i.reshape(F.shape)
def catmull(F,n):
    """quads F over n vertices -> (S, F2, corner map): newV = S@V"""
    m=len(F); fp=sp.csr_matrix((np.full(4*m,.25),(np.repeat(np.arange(m),4),F.ravel())),(m,n))
    a=F; b=np.roll(F,-1,1); E=np.stack([a,b],-1).reshape(-1,2); Es=np.sort(E,1)
    key=Es[:,0]*n+Es[:,1]; uk,ei,cnt=np.unique(key,return_inverse=True,return_counts=True); ne=len(uk); ea=uk//n; eb=uk%n
    fi=np.repeat(np.arange(m),4); bnd=cnt<2
    mid=sp.csr_matrix((np.full(2*ne,.5),(np.tile(np.arange(ne),2),np.r_[ea,eb])),(ne,n))
    ef=sp.csr_matrix((1/cnt[ei],(ei,fi)),(ne,m))
    k=sp.diags((~bnd)*1.); ep=k@(mid*.5+ef@fp*.5)+sp.diags(bnd*1.)@mid
    val=np.bincount(F.ravel(),minlength=n).astype(float); vf=sp.csr_matrix((1/val[F.ravel()],(F.ravel(),fi)),(n,m))
    ecnt=np.bincount(np.r_[ea,eb],minlength=n).astype(float); ve=sp.csr_matrix((1/ecnt[np.r_[ea,eb]],(np.r_[ea,eb],np.tile(np.arange(ne),2))),(n,ne))
    N=np.maximum(val,1); inner=sp.diags(1/N)@(vf@fp)+sp.diags(2/N)@(ve@mid)+sp.diags((N-3)/N)
    isb=np.zeros(n,bool); isb[ea[bnd]]=isb[eb[bnd]]=True
    bi=np.where(bnd)[0]; bv=np.r_[ea[bi],eb[bi]]; bc=np.bincount(bv,minlength=n).astype(float)
    vb=sp.csr_matrix((1/np.maximum(bc[bv],1),(bv,np.tile(bi,2))),(n,ne))@mid
    outer=sp.identity(n)*.5+vb*.5
    vp=sp.diags((~isb)*1.)@inner+sp.diags(isb*1.)@outer
    S=sp.vstack([vp,ep,fp]).tocsr()
    e=ei.reshape(m,4)+n; c=np.arange(m)+n+ne
    F2=np.stack([np.stack([F[:,j],e[:,j],c,e[:,(j-1)%4]],1) for j in range(4)],1).reshape(-1,4)
    return S,F2
def sub_uv(U):  # corner uvs (m,4,2)
    c=U.mean(1); e=(U+np.roll(U,-1,1))/2
    return np.stack([np.stack([U[:,j],e[:,j],c,e[:,(j-1)%4]],1) for j in range(4)],1).reshape(-1,4,2)
def tris(F):
    F=np.asarray(F); 
    if F.shape[1]==3: return F
    t=np.concatenate([F[:,[0,1,2]],F[:,[0,2,3]]]); return t[(t[:,0]!=t[:,1])&(t[:,1]!=t[:,2])&(t[:,0]!=t[:,2])]
def normals(V,T):
    n=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); N=np.zeros_like(V)
    for k in range(3): np.add.at(N,T[:,k],n)
    return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)
def weld_uv(F,U):
    """split vertices where the uv has a seam -> (vertex ids, uv per new vertex, new F)"""
    q=np.round(U.reshape(-1,2)*65535).astype(np.int64); key=np.c_[F.ravel(),q]
    u,i=np.unique(key,axis=0,return_inverse=True); return u[:,0],u[:,1:]/65535.,i.reshape(F.shape)
def smooth(V,T,it=1,lam=.5,mask=None):
    n=len(V); e=np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]); A=sp.csr_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(n,n)); A.data[:]=1
    D=sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1)); L=D@A
    for _ in range(it):
        d=(L@V-V)*lam; V=V+(d if mask is None else d*mask[:,None])
    return V
def top4(W):
    """rows of bone weights -> 4 indices and 8-bit weights that add to 255"""
    i=np.argsort(-W,1)[:,:4]; w=np.take_along_axis(W,i,1); w=w/np.maximum(w.sum(1,keepdims=True),1e-9)
    q=np.floor(w*255+.5).astype(int); q[:,0]+=255-q.sum(1); i=np.where(q>0,i,0); return i.astype(np.uint8),q.astype(np.uint8)
def oct8(N):
    N=N/np.maximum(np.abs(N).sum(1,keepdims=True),1e-9); x,y=N[:,0].copy(),N[:,1].copy(); m=N[:,2]<0
    X=np.where(m,(1-abs(N[:,1]))*np.where(x>=0,1,-1),x); Y=np.where(m,(1-abs(N[:,0]))*np.where(y>=0,1,-1),y)
    return np.round(np.stack([X,Y],1)*127).astype(np.int8)
def save(name,meta,arrays):
    """one gzipped file: 'DFG1', the header's length, the header, the arrays (each 4-byte aligned)"""
    body=b''; idx={}
    for k,v in arrays.items():
        v=np.ascontiguousarray(v); body+=b'\0'*(-len(body)%4); idx[k]=[v.dtype.str[1:],len(body),v.size]; body+=v.tobytes()
    h=json.dumps({'meta':meta,'arrays':idx},separators=(',',':')).encode(); h+=b' '*(-(len(h)+8)%4)
    raw=b'DFG1'+struct.pack('<I',len(h))+h+body; os.makedirs(OUT,exist_ok=True)
    with open(f'{OUT}/{name}.bin','wb') as f: f.write(gzip.compress(raw,9,mtime=0))
    print(f'{name}: {len(raw)//1024} KB -> {os.path.getsize(f"{OUT}/{name}.bin")//1024} KB')
def pack_mesh(V,T,N=None,uv=None,si=None,sw=None,ao=None,col=None,mid=None,extra=None):
    """a mesh as quantised arrays; col: rgb per vertex (0..1); mid: material slot per vertex"""
    lo,hi=V.min(0),V.max(0); s=np.maximum(hi-lo,1e-6); N=normals(V,T) if N is None else N
    a={'p':np.round((V-lo)/s*65535).astype(np.uint16),'n':oct8(N),'i':T.astype(np.uint32 if len(V)>65535 else np.uint16)}
    if uv is not None: a['uv']=np.round(np.clip(uv,0,1)*65535).astype(np.uint16)
    if si is not None: a['si']=si; a['sw']=sw
    if ao is not None: a['ao']=np.round(np.clip(ao,0,1)*255).astype(np.uint8)
    if col is not None: a['col']=np.round(np.clip(col,0,1)*255).astype(np.uint8)
    if mid is not None: a['mid']=np.asarray(mid,np.uint8)
    if extra: a.update(extra)
    return {'lo':lo.tolist(),'size':s.tolist(),'nv':len(V),'nt':len(T)},a
