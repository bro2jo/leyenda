"""The tailor's bench: cut a garment from the body's own surface, drape it with Blender's cloth while he stands at ease,
take the drape back to the rest pose, and work out how dark every fold is."""
import os,sys,math
import numpy as np, scipy.sparse as sp
from scipy.spatial import cKDTree
import bpy, bl
from human import *; from people import *; from mesh import *; from rig import *; from paint import ss,value_noise,fbm
def rot(ax,deg):
    a=np.asarray(ax,float); a/=np.linalg.norm(a); t=math.radians(deg); K=np.array([[0,-a[2],a[1]],[a[2],0,-a[0]],[-a[1],a[0],0]]); return np.eye(3)+math.sin(t)*K+(1-math.cos(t))*K@K
def even(V,T,k,r=.026):
    """a surface evened where k says so: each point laid on the plane fitted to its neighbours, wherever the mesh is dense"""
    a=np.zeros(len(V)); fa=np.linalg.norm(np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]),axis=1)
    for q in range(3): np.add.at(a,T[:,q],fa/3)
    near=np.where(k>-1)[0]; t=cKDTree(V[near]); O=V.copy()
    for i in np.where(k>.01)[0]:
        j=near[t.query_ball_point(V[i],r*2.9)]; w=a[j]*np.exp(-((V[j]-V[i])**2).sum(1)/(2*r*r)); w/=w.sum(); c=w@V[j]; q=V[j]-c; U=np.linalg.eigh((q*w[:,None]).T@q)[1][:,0]; O[i]=V[i]-U*((V[i]-c)@U)*k[i]
    return O
def plain_chest(V):
    """the chest as one even surface, the way cloth lies over it"""
    T=tris(F); T=T[(T<NB).all(1)]; k=ss(1.18,1.24,V[:,1])*ss(1.46,1.41,V[:,1])*ss(.03,.07,V[:,2]); return even(V,T,np.where((REG[:NB]==2)&(V[:,2]>.0),k,-2.))
class Body:
    def __init__(s,spec=DARROW,down=27):
        s.V=ground(build(spec)); s.V[:NB]=plain_chest(s.V[:NB]); s.W=weights(); s.J=joints(s.V); s.R=rig(s.V); s.F=F; s.reg=REG
        # at ease: the arms let down from the rest pose
        Q={b:np.eye(3) for b in BONES}; H={b[0]:np.array(b[2]) for b in s.R}; par={b[0]:(BONES[b[1]] if b[1]>=0 else None) for b in s.R}; loc={}
        for sd,o in (('L',1),('R',-1)): loc['upperarm01.'+sd]=rot([0,0,1],-o*down); loc['clavicle.'+sd]=rot([0,0,1],-o*2); loc['lowerarm01.'+sd]=rot([1,0,0],8)
        P={}; 
        for b in BONES:
            p=par[b]; Q[b]=(Q[p] if p else np.eye(3))@loc.get(b,np.eye(3)); P[b]=H[b] if p is None else P[p]+Q[p]@(H[b]-H[p])
        s.M=np.stack([np.c_[Q[b],P[b]-Q[b]@H[b]] for b in BONES])
    def ease(s,V,W): M=np.tensordot(W,s.M,1); return np.einsum('nij,nj->ni',M[:,:,:3],V)+M[:,:,3]
    def rest(s,V,W): M=np.tensordot(W,s.M,1); return np.einsum('nij,nj->ni',np.linalg.inv(M[:,:,:3]),V-M[:,:,3])
class Cut:
    """a piece of cloth cut from the body: vertices in the at-ease pose, quads, weights"""
    def __init__(s,B,keep,levels=1,W=None):
        ids,f=compact(B.F[keep]); s.B=B; s.V=B.V[ids].astype(float); s.W=B.W[ids].astype(float); s.F=f
        for _ in range(levels): Sm,f2=catmull(s.F,len(s.V)); s.V=Sm@s.V; s.W=np.asarray(Sm@s.W); s.F=f2
        s.V0=s.V.copy(); s.V=B.ease(s.V,s.W); s.N=normals(s.V,tris(s.F))
    def trim(s,g,snap=None):
        """cut along the curve g(v)=0, keeping g>0: the vertices nearest the curve are moved onto it first, so the edge is clean"""
        def grad(V):
            v=g(V); h=1e-3; G=np.stack([(g(V+np.eye(3)[k]*h)-v)/h for k in range(3)],1); return v,G,np.maximum((G**2).sum(1),1e-9)
        e=np.linalg.norm(s.V0[s.F[:,0]]-s.V0[s.F[:,1]],axis=1); le=np.full(len(s.V0),9.); np.minimum.at(le,s.F[:,0],e); np.minimum.at(le,s.F[:,1],e); v0=g(s.V0)
        k=(v0[s.F]>0).any(1); ids,f=compact(s.F[k]); 
        for a in ('V0','W'): setattr(s,a,getattr(s,a)[ids])
        s.F=f; le=np.minimum(le[ids],.03)
        hit=np.zeros(len(s.V0),bool)
        for n in range(4): v,G,q=grad(s.V0); d=v/np.sqrt(q); m=(d<0)|((d<le*.35)&(n==0))|(abs(d)<1e-4); hit|=m; s.V0[m]-=(G/q[:,None]*v[:,None])[m]*np.minimum(1,.03/np.maximum(abs(d[m]),1e-9))[:,None]
        # faces squeezed flat on the curve go
        A=s.V0[s.F]; ar=np.linalg.norm(np.cross(A[:,2]-A[:,0],A[:,3]-A[:,1]),axis=1)/2; k=(ar>1.5e-6)|(hit[s.F].sum(1)<3); ids,f=compact(s.F[k])
        for a in ('V0','W'): setattr(s,a,getattr(s,a)[ids])
        s.F=f; s.V=s.B.ease(s.V0,s.W); s.N=normals(s.V,tris(s.F)); return s
    def slit(s,on):
        """part the cloth down the front middle where on(v) holds; the two edges become separate"""
        mid=(abs(s.V0[:,0])<1e-4)&on(s.V0); i=np.where(mid)[0]; n=len(s.V); m=np.arange(n); m[i]=n+np.arange(len(i)); left=s.V0[s.F][:,:,0].mean(1)<0; F2=s.F.copy(); F2[left]=m[s.F[left]]
        for k in ('V','V0','W','N'): setattr(s,k,np.concatenate([getattr(s,k),getattr(s,k)[i]]))
        s.F=F2; s.side=np.where(np.arange(len(s.V))>=n,-1,1); s.edge=np.r_[np.where(mid,1,0),np.ones(len(i))]>0; return i,n+np.arange(len(i))
def soft_body(B):
    """the body as cloth feels it: the hollows of the chest and belly bridged"""
    V=B.V[:NB].copy().astype(float); T=tris(B.F); m=np.zeros(NB); m[(B.reg[:NB]>=2)&(B.reg[:NB]<=3)]=1; S_=smooth(V,T,90,.5,mask=m); N=normals(V,T); d=((S_-V)*N).sum(1); V=V+N*np.maximum(d,-.002)[:,None]; pec=(B.reg[:NB]==2)*ss(1.20,1.27,V[:,1])*ss(1.46,1.40,V[:,1])*ss(0,.04,V[:,2]); V=smooth(V,T,60,.5,mask=pec); return B.ease(V,B.W[:NB]),B.F
def loops(F):
    """the open edges of a mesh, as ordered rings or chains of vertices"""
    e=np.concatenate([np.stack([F[:,k],F[:,(k+1)%F.shape[1]]],1) for k in range(F.shape[1])]); k=np.sort(e,1); u,i,c=np.unique(k,axis=0,return_index=True,return_counts=True); b=e[i[c==1]]; nx={}
    for a,d in b: nx.setdefault(int(a),[]).append(int(d))
    out=[]; seen=set(); starts=[a for a in nx if a not in set(b[:,1].tolist())]+list(nx)
    for a in starts:
        if a in seen: continue
        r=[a]; seen.add(a); 
        while True:
            q=[x for x in nx.get(r[-1],[]) if x not in seen]
            if not q: break
            r.append(q[0]); seen.add(q[0])
        if len(r)>3: out.append(r)
    return sorted(out,key=len,reverse=True)
def drape(V,F,colliders,pin,frames=36,grow=.05,mass=.25,bend=.6,tension=12,gravity=1,thick=.003,wind=None,quality=7,springs=None,damp=6):
    """Blender's cloth: V falls on the colliders, held where pin is 1"""
    bl.reset(); sc=bpy.context.scene; sc.frame_start=1; sc.frame_end=frames; sc.gravity=(0,0,-9.81*gravity)
    for CV,CF in colliders:
        o=bl.mesh('c',CV,CF); o.modifiers.new('c','COLLISION'); o.collision.thickness_outer=thick; o.collision.thickness_inner=.02; o.collision.cloth_friction=6; o.collision.damping=.5
    o=bl.mesh('g',V,F); g=o.vertex_groups.new(name='pin')
    for w in np.unique(np.round(pin,2)): g.add(np.where(np.round(pin,2)==w)[0].tolist(),float(w),'REPLACE')
    m=o.modifiers.new('cloth','CLOTH'); s=m.settings; s.quality=quality; s.mass=mass; s.tension_stiffness=s.compression_stiffness=tension; s.shear_stiffness=tension*.5; s.bending_stiffness=bend; s.tension_damping=s.compression_damping=damp; s.air_damping=1.2; s.vertex_group_mass='pin'; s.pin_stiffness=1; s.shrink_min=-grow
    m.collision_settings.distance_min=thick; m.collision_settings.collision_quality=3; m.point_cache.frame_end=frames
    for f in range(1,frames+1): sc.frame_set(f)
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); P=np.zeros(len(V)*3,np.float32); e.vertices.foreach_get('co',P); P=P.reshape(-1,3); return np.stack([P[:,0],P[:,2],-P[:,1]],1).astype(float)
def push_out(V,CV,CF,gap):
    """no vertex may end up inside him"""
    T=tris(CF); N=normals(CV,T); d,i=cKDTree(CV).query(V,k=4); w=1/(d+1e-4); w/=w.sum(1,keepdims=True); q=(CV[i]*w[...,None]).sum(1); n=(N[i]*w[...,None]).sum(1); n/=np.linalg.norm(n,axis=1,keepdims=True); k=((V-q)*n).sum(1); return V+n*np.maximum(gap-k,0)[:,None]*(d[:,0]<.08)[:,None]
def occlusion(target,others,dist=.22,samples=48):
    """how much of the sky each vertex sees: Cycles' ambient occlusion, baked onto the vertices"""
    bl.reset(); V,Fc=target; o=bl.mesh('t',V,Fc); a=o.data.color_attributes.new('ao','FLOAT_COLOR','POINT'); o.data.color_attributes.active_color=a
    for k,(OV,OF) in enumerate(others): bl.mesh(f'o{k}',OV,OF)
    sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=samples; sc.cycles.use_denoising=False; w=bpy.data.worlds.new('W'); sc.world=w; w.light_settings.distance=dist
    o.data.materials.append(bl.mat('m')); bpy.context.view_layer.objects.active=o; o.select_set(True); sc.render.bake.target='VERTEX_COLORS'; bpy.ops.object.bake(type='AO')
    c=np.zeros(len(V)*4,np.float32); o.data.color_attributes['ao'].data.foreach_get('color',c); return c.reshape(-1,4)[:,0]
def ring_strip(P,N,prof,close=True):
    """sweep a profile [(along the normal, along up)] round a ring of points -> verts, quads"""
    n=len(P); up=np.array([0,1,0]); V=np.concatenate([P+N*a+up*b for a,b in prof]); k=len(prof); Fq=[]
    for r in range(k-1):
        for i in range(n if close else n-1): j=(i+1)%n; Fq.append([r*n+i,r*n+j,(r+1)*n+j,(r+1)*n+i])
    return V,np.array(Fq)
def resample(P,n,close=True):
    Q=np.concatenate([P,P[:1]]) if close else P; d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]; t=np.linspace(0,d[-1],n+(1 if close else 0)); R=np.stack([np.interp(t,d,Q[:,c]) for c in range(3)],1); return R[:-1] if close else R
def weight_from(V,B,VB=None,k=5,power=2):
    VB=B.ease(B.V[:NB],B.W[:NB]) if VB is None else VB; d,i=cKDTree(VB).query(V,k=k); w=1/(d+1e-4)**power; w/=w.sum(1,keepdims=True); return (B.W[:NB][i]*w[...,None]).sum(1)
class Piece:
    """meshes gathered into one part, each with its material slot"""
    def __init__(s): s.L=[]
    def add(s,V,F,W,mid=0,tone=None): 
        t=np.full((len(V),3),[.5,.5,0.]) if tone is None else tone; s.L.append((np.asarray(V,float),np.asarray(F),np.asarray(W),np.full(len(V),mid),t)); return s
    def join(s):
        o=np.cumsum([0]+[len(l[0]) for l in s.L]); return np.concatenate([l[0] for l in s.L]),np.concatenate([tris(l[1])+k for l,k in zip(s.L,o)]),np.concatenate([l[2] for l in s.L]),np.concatenate([l[3] for l in s.L]),np.concatenate([l[4] for l in s.L])
    def save(s,name,B,others=(),extra=None,meta=None,eased=True,dist=.22):
        V,T,W,mid,tone=s.join(); ao=occlusion((V,T),others,dist); R=B.rest(V,W) if eased else V; si,sw=top4(W); m,a=pack_mesh(R,T,None,None,si,sw,ao=ao,col=tone,mid=mid,extra=extra); m.update(meta or {}); save(name,m,a); return V,T
def button(c,n,r=.007,h=.0032,seg=14):
    n=np.asarray(n,float)/np.linalg.norm(n); t=np.cross(n,[0,1,0]); t/=np.linalg.norm(t); b=np.cross(n,t); prof=[(0,h*.6),(r*.42,h*.55),(r*.62,h*1.0),(r*.92,h*.9),(r,h*.35),(r*.96,-h*.6)]; V=[];Fq=[]; a=np.linspace(0,2*np.pi,seg,endpoint=False)
    for rr,hh in prof: V+= [np.asarray(c)+t*np.cos(x)*rr+b*np.sin(x)*rr+n*hh for x in a]
    for k in range(len(prof)-1):
        for i in range(seg): j=(i+1)%seg; Fq.append([k*seg+i,k*seg+j,(k+1)*seg+j,(k+1)*seg+i])
    Fq=np.array(Fq); V=np.array(V); return V,Fq[:,::-1] if (normals(V,tris(Fq))[seg*4]@ (V[seg*4]-np.asarray(c)))<0 else Fq
def tube(P,r,seg=10,cap=True,flat=1.0,up=None):
    """a tube along a line; r may change along it; flat squashes it"""
    P=np.asarray(P,float); n=len(P); T=np.gradient(P,axis=0); T/=np.maximum(np.linalg.norm(T,axis=1,keepdims=True),1e-9); u=np.array([0,1,0.]) if up is None else np.asarray(up,float); r=np.broadcast_to(r,(n,)); a=np.linspace(0,2*np.pi,seg,endpoint=False); V=[]
    A=np.cross(T,u); bad=np.linalg.norm(A,axis=1)<.05; A[bad]=np.cross(T[bad],[1,0,0.]); A/=np.linalg.norm(A,axis=1,keepdims=True); 
    for i in range(1,n): 
        if A[i]@A[i-1]<0: A[i]*=-1
    Bn=np.cross(T,A); V=(P[:,None]+A[:,None]*np.cos(a)[None,:,None]*r[:,None,None]+Bn[:,None]*np.sin(a)[None,:,None]*r[:,None,None]*flat).reshape(-1,3); Fq=[[i*seg+j,i*seg+(j+1)%seg,(i+1)*seg+(j+1)%seg,(i+1)*seg+j] for i in range(n-1) for j in range(seg)]
    if cap: V=np.concatenate([V,P[:1],P[-1:]]); k=len(V)-2; Fq+=[[k,(j+1)%seg,j,j] for j in range(seg)]+[[k+1,(n-1)*seg+j,(n-1)*seg+(j+1)%seg,(n-1)*seg+(j+1)%seg] for j in range(seg)]
    Fq=np.array(Fq); T0=tris(Fq); 
    c=V.mean(0); 
    if (np.einsum('ij,ij->i',normals(V,T0),V-P[np.argmin(((V[:,None]-P[None])**2).sum(-1),1)])).mean()<0: Fq=Fq[:,::-1]
    return V,Fq
def grid_lengths(D,nr,nt,closed):
    """how long each thread of a grid is, in hundredths of a millimetre: along the row, down the column"""
    G=D.reshape(nr,nt,3); h=np.linalg.norm(np.roll(G,-1,1)-G,axis=2); v=np.zeros((nr,nt)); v[:-1]=np.linalg.norm(G[1:]-G[:-1],axis=2); return {'lh':np.round(h*1e5).clip(0,65535).astype(np.uint16).ravel(),'lv':np.round(v*1e5).clip(0,65535).astype(np.uint16).ravel()}
