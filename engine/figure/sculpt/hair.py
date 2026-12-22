"""Hair: locks grown out of the scalp a step at a time (combed, clumped, pulled by their own weight, kept off the skull),
each a thin ribbon the renderer draws as a dozen strands. Brows and lashes are single hairs."""
import sys
from scipy.spatial import cKDTree
from human import *; from people import *; from mesh import *; from rig import *; from paint import *
import head as HD
def unitv(a): return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-9)
class Skull:
    def __init__(s,h):
        s.P,s.N,s.T,s.J=h['P'],h['N'],h['T'],h['J']; s.t=cKDTree(s.P); s.h=h; e=(s.J['eye.L'][0]+s.J['eye.R'][0])/2; s.e=e; s.c=np.array([0,e[1]+.012,e[2]-.085])
    def roots(s,n,mask,rng):
        T=s.T; a,b,c=s.P[T[:,0]],s.P[T[:,1]],s.P[T[:,2]]; ar=np.linalg.norm(np.cross(b-a,c-a),axis=1); w=ar*mask((a+b+c)/3); t=rng.choice(len(T),n,p=w/w.sum())
        u=rng.random((n,2)); u=np.where(u.sum(1,keepdims=True)>1,1-u,u); P=a[t]+(b[t]-a[t])*u[:,:1]+(c[t]-a[t])*u[:,1:]; N=unitv(s.N[T[t]].mean(1)); return P,N
    def out(s,p,lift):
        d,i=s.t.query(p,k=3); q=s.P[i].mean(1); n=unitv(s.N[i].mean(1)); k=((p-q)*n).sum(1); return p+n*np.maximum(lift-k,0)[:,None],n,k
def grow(sk,P,N,comb,L,steps=7,lift=.004,up=.6,grav=.0,stiff=.6,noise=.3,curl=0,clump=None,seed=1,lay=None,collar=False):
    """roots -> polylines (n,steps+1,3) and the outward normal at each point. comb(p,n): which way it wants to lie"""
    rng=np.random.default_rng(seed); n=len(P); L=np.broadcast_to(L,(n,)).copy(); up=np.broadcast_to(np.asarray(up,float),(n,))[:,None]; d=unitv(N*up+unitv(comb(P,N))*(1-up)); p=P-N*.0015; line=[p]; nr=[N]; ds=(L/steps)[:,None]; j=rng.normal(0,noise,(n,3)); ph=rng.random(n)*6.28
    lay=np.zeros(n) if lay is None else lay
    for k in range(steps):
        t=(k+1)/steps; c=unitv(comb(p,nr[-1])+j); d=unitv(d*stiff+c*(1-stiff)+np.array([0,-grav*t,0])); 
        if curl: d=unitv(d+curl*np.stack([np.cos(ph+k*1.35),0*ph,np.sin(ph+k*1.35)],1))
        p=p+d*ds; q,nn,_=sk.out(p,lift*(1 if k else .4)+lay*min(1,.35+t)); p=q
        if collar:  # long hair rests on the shoulders and the cloak, not in them
            pass
        d=unitv(p-line[-1]); line.append(p); nr.append(nn)
    X=np.stack(line,1); NR=np.stack(nr,1)
    if clump:  # locks: every ribbon leans toward its guide, more at the tip
        m,amt=clump; g=rng.choice(n,m,replace=False); _,gi=cKDTree(P[g]).query(P); G=X[g][gi]; t=np.linspace(0,1,steps+1)[None,:,None]**1.3; off=(P-P[g][gi])[:,None]*.28; X=X*(1-amt*t)+(G+off)*(amt*t)
        h=np.random.default_rng(seed+9).random(m)[gi]
    else: h=rng.random(n)
    return X,NR,h
def ribbons(X,NR,w,h,rng,roll=.5,taper=.55,cols=8,root=0.0):
    """polylines -> strips. uv.x picks one of the texture's columns, uv.y runs root to tip; col: (tone, depth, lock)"""
    n,s,_=X.shape; T=unitv(np.gradient(X,axis=1)); B=unitv(np.cross(T,NR)); a=rng.normal(0,roll,(n,1,1)); S=B*np.cos(a)+np.cross(T,B)*np.sin(a); t=np.linspace(0,1,s)[None,:,None]
    W=np.broadcast_to(np.asarray(w,float).reshape(-1,1,1),(n,1,1))*(1-(t**2.2)*taper)*(.72+.28*np.minimum(1,t*5)); a0,a1=X-S*W/2,X+S*W/2; V=np.stack([a0,a1],2).reshape(-1,3); fn=unitv(np.cross(S,T)); fn=np.where((fn*NR).sum(-1,keepdims=True)<0,-fn,fn); N=unitv(NR*.75+fn*.45+S*0)
    N2=np.stack([unitv(N-S*.45),unitv(N+S*.45)],2).reshape(-1,3); c=rng.integers(0,cols,n)[:,None]; fl=rng.random((n,1))<.5; u0=(c+.02)/cols; u1=(c+.98)/cols; u0,u1=np.where(fl,u1,u0),np.where(fl,u0,u1); ts=np.broadcast_to(t[...,0],(n,s)); UVv=np.stack([np.stack([np.broadcast_to(u0,(n,s)),ts],-1),np.stack([np.broadcast_to(u1,(n,s)),ts],-1)],2).reshape(-1,2)
    b=np.arange(n)[:,None]*s*2+np.arange(s-1)[None]*2; F=np.stack([b,b+1,b+3,b+2],-1).reshape(-1,4); tone=rng.random(n); C=np.stack([np.repeat(tone,s*2),np.repeat(np.clip(root+ts,0,1).ravel(),2),np.repeat(h,s*2)],1); TT=np.repeat(T.reshape(-1,3),2,0)
    return V,N2,tris(F),UVv,C,TT
def out(name,sk,parts,W=None):
    V=np.concatenate([p[0] for p in parts]); N=np.concatenate([p[1] for p in parts]); o=np.cumsum([0]+[len(p[0]) for p in parts]); T=np.concatenate([p[2]+k for p,k in zip(parts,o)]); U=np.concatenate([p[3] for p in parts]); C=np.concatenate([p[4] for p in parts]); TT=np.concatenate([p[5] for p in parts])
    si=np.zeros((len(V),4),np.uint8); si[:,0]=BONES.index('head'); sw=np.zeros((len(V),4),np.uint8); sw[:,0]=255
    m,a=pack_mesh(V,T,N,U,si,sw,col=C,extra={'t':oct8(TT)}); save(name,m,a)
def az(sk,p):
    d=p-sk.c; return np.arctan2(d[:,0],d[:,2]),np.arctan2(d[:,1],np.hypot(d[:,0],d[:,2]))
def tangent(v,n): return unitv(v-n*(v*n).sum(1,keepdims=True))
def comb_short(sk,seed=2,mess=.55):
    """short and won't lie flat: up and across off the brow, back over the ears, down at the nape, and never quite obeying"""
    def f(p,n):
        a,e=az(sk,p); top=ss(.45,1.0,e)[:,None]; front=np.clip(np.cos(a),0,1)[:,None]; side=np.sign(p[:,:1]+1e-6); ns=np.stack([value_noise(p,38,seed+k)-.5 for k in range(3)],1)*2
        t=np.array([.62,.16,.10])*front+np.array([.25,.0,-.75])*(1-front)+n*.30; s=np.concatenate([0*side,-.80+0*side,-.62+0*side],1)+n*.10
        return tangent(t,n*0)*top+tangent(s,n)*(1-top)+ns*mess
    return f
def brows(sk,rng,female=False):
    e=sk.J['eye.L'][0]; X=[];NR=[];n=560 if not female else 230
    for sd in (1,-1):
        t=rng.random(n)**.9; w=(.0050 if not female else .0034)*(1-t**2.6*.75)*np.minimum(1,.55+t*3); ex=abs(e[0]); x=ex-.0190+t*(.0475 if not female else .039); y=e[1]+(.0143+.0047*np.sin(np.minimum(t*1.15,1.3)*1.75)-.0050*np.maximum(t-.66,0)/.34 if not female else .0205+.0052*np.sin(np.minimum(t*1.25,1.3)*1.9)-.0062*np.maximum(t-.62,0)/.38)+(rng.random(n)-.5)*w*2
        P=np.stack([x*sd,y,np.full(n,e[2]+.03)],1); d,i=sk.t.query(P*[1,1,0]+np.array([0,0,e[2]+.012]),k=1); 
        # onto the skin: cast along z by the nearest vertex in the xy plane, on the front of the face
        fr=np.where(sk.P[:,2]>e[2]-.05)[0]; k2=cKDTree(sk.P[fr][:,:2]); dd,jj=k2.query(P[:,:2],k=4); ww=1/(dd+1e-5); ww/=ww.sum(1,keepdims=True); P[:,2]=(sk.P[fr][jj][:,:,2]*ww).sum(1); N=unitv((sk.N[fr][jj]*ww[...,None]).sum(1))
        up=np.clip(1.15-t*2.1,-.25,1.1); dr=np.stack([sd*np.ones(n),up+rng.normal(0,.22,n)-(y-e[1]-.0195)*70,0*t],1); L=rng.uniform(.0055,.0095,n)*(1-.35*t); s=4; line=[P-N*.0003]; dc=tangent(dr,N)
        for k in range(s): dc=tangent(dc+np.array([sd*.18,-.10,0]),N); line.append(line[-1]+dc*(L/s)[:,None]+N*.00028*(1.3-k*.7))
        X.append(np.stack(line,1)); NR.append(np.repeat(N[:,None],s+1,1))
    X=np.concatenate(X);NR=np.concatenate(NR); return ribbons(X,NR,rng.uniform(.00045,.0007,len(X)),rng.random(len(X)),rng,roll=.3,taper=.9)
def lashes(h,rng,female=False):
    """a row along each lid's edge: the lid's rim is where the skin turns in to the eye"""
    P,N,J=h['P'],h['N'],h['J']; X=[];NR=[]
    for s in 'LR':
        e=J['eye.'+s][0]; r=P-e; d=np.linalg.norm(r,axis=1)
        for up in (1,0):
            a=np.linspace(-1.22,1.22,58 if up else 34); a=a+rng.normal(0,.02,len(a)); 
            # the rim: of the skin points in this direction from the pupil, the one nearest the opening
            for t in a:
                dirx=np.sin(t)*.0155; near=(abs(r[:,0]-dirx)<.0022)&(r[:,2]>.004)&(d<.021)&((r[:,1]>-.0012) if up else (r[:,1]<.0008)); 
                if near.sum()<2: continue
                i=np.where(near)[0]; c=i[np.argmin(r[i,1] if up else -r[i,1])]; p=P[c]; L=(.0072 if female else .0050)*(1-.35*abs(t)/1.2) if up else (.0036 if female else .0022); fan=np.array([np.sin(t)*.55+rng.normal(0,.08),.18 if up else -.25,1.0]); 
                line=[p]; v=unitv(fan)
                for k in range(4): v=unitv(v+np.array([0,.36 if up else -.13,0])); line.append(line[-1]+v*L/4)
                X.append(line); NR.append([np.array([0,.3,1.])]*5)
    X=np.array(X,float); NR=unitv(np.array(NR,float)); return ribbons(X,NR,np.full(len(X),.00042),rng.random(len(X)),rng,roll=.1,taper=.9)
def make(which,h):
    sk=Skull(h); rng=np.random.default_rng(11); m=lambda p:HD.scalp(p,h); J=sk.J
    if which=='tousled':
        P,N=sk.roots(3300,m,rng); a,e=az(sk,P); top=ss(.35,.95,e); fr=np.clip(np.cos(a),0,1); L=.022+.036*top+.016*top*fr+rng.normal(0,.007,len(P)); L*=np.where(e<-.25,.8,1); lay=.001+rng.random(len(P))*(.003+.012*top)
        X,NR,q=grow(sk,P,N,comb_short(sk),L.clip(.012),7,.003,.14+.42*top,.10,.60,.20,clump=(300,.62),lay=lay,seed=4); A=ribbons(X,NR,rng.uniform(.0055,.0095,len(X)),q,rng)
        P,N=sk.roots(420,lambda p:m(p)*ss(.5,.9,az(sk,p)[1]),rng); L=rng.uniform(.042,.072,len(P)); X,NR,q=grow(sk,P,N,comb_short(sk,8,1.0),L,8,.004,.60,.16,.60,.45,curl=.10,clump=(70,.5),lay=rng.random(len(P))*.02,seed=6); B=ribbons(X,NR,rng.uniform(.003,.006,len(X)),q,rng)
        P,N=sk.roots(1500,lambda p:m(p)*(m(p)<.98)+m(p)*(az(sk,p)[1]<.35)*.5,rng); X,NR,q=grow(sk,P,N,comb_short(sk,3,.35),rng.uniform(.010,.020,len(P)),4,.0012,.25,.05,.6,.18,seed=7); D=ribbons(X,NR,rng.uniform(.003,.005,len(X)),q,rng)
        out('hair-tousled',sk,[A,B,D])
    if which=='cropped':
        P,N=sk.roots(5200,m,rng); a,e=az(sk,P); top=ss(.4,1,e); X,NR,q=grow(sk,P,N,comb_short(sk,5,.35),.009+.010*top+rng.normal(0,.002,len(P)),4,.0012,.55,.0,.7,.2,lay=rng.random(len(P))*.004,seed=5); out('hair-cropped',sk,[ribbons(X,NR,rng.uniform(.0035,.0055,len(X)),q,rng)])
    if which in('tied','long'):
        kn=sk.c+np.array([0,.012,-.108]) if which=='tied' else None
        def back(p,n):
            if which=='tied': d=kn-p; return tangent(unitv(d),n)*1.0+n*.02
            a,e=az(sk,p); s=np.sign(p[:,:1]+.012); top=ss(.7,1.2,e)[:,None]; return tangent(np.concatenate([s*.75,-.55+0*s,-.55+0*s],1),n)*(1-0*top)
        P,N=sk.roots(3000,m,rng)
        if which=='tied':
            L=np.linalg.norm(kn-P,axis=1)*1.22; X,NR,q=grow(sk,P,N,back,L,9,.003,.12,.0,.35,.05,clump=(260,.3),lay=rng.random(len(P))*.009,seed=4); A=ribbons(X,NR,rng.uniform(.006,.010,len(X)),q,rng,taper=.35)
            n=420; r=rng.random(n)**.5*.0125; t=rng.random(n)*6.28; P2=kn+np.stack([np.cos(t)*r,np.sin(t)*r,-.004*np.ones(n)],1); s=9; X=[P2]; v=unitv(np.stack([np.cos(t)*.25,-.2+0*t+np.sin(t)*.2,-1+0*t],1))
            for k in range(s): v=unitv(v*.72+np.array([0,-.55,.03])+rng.normal(0,.05,(n,3))); X.append(X[-1]+v*(rng.uniform(.07,.125,n)/s)[:,None])
            X=np.stack(X,1); q=X.mean(0,keepdims=True); w=np.linspace(0,1,s+1)[None,:,None]; X=X*(1-.35*w)+q*(.35*w); NR=unitv(X-q+np.array([0,.01,-.02])); B=ribbons(X,NR,rng.uniform(.004,.008,n),rng.random(n),rng)
            P,N=sk.roots(160,lambda p:m(p)*(m(p)<.97),rng); X,NR,q=grow(sk,P,N,lambda p,n:np.array([0,-1,.15])+n*.4,rng.uniform(.03,.07,len(P)),7,.004,.5,.5,.7,.35,curl=.15,seed=9); D=ribbons(X,NR,rng.uniform(.0015,.003,len(X)),q,rng)
            out('hair-tied',sk,[A,B,D])
        else:
            L=rng.uniform(.20,.27,len(P)); X,NR,q=grow(sk,P,N,back,L,13,.004,.30,.55,.72,.12,curl=.07,clump=(230,.45),lay=rng.random(len(P))*.018,seed=4); out('hair-long',sk,[ribbons(X,NR,rng.uniform(.007,.012,len(X)),q,rng)])
    if which=='rae':
        def wave(p,n):
            s=np.sign(p[:,:1]-.010); a,e=az(sk,p); low=ss(.25,-.5,e)[:,None]; return tangent(np.concatenate([s*.75,-.62+0*s,-.55+.10*low],1),n)
        P,N=sk.roots(3400,m,rng); L=rng.uniform(.34,.46,len(P)); X,NR,q=grow(sk,P,N,wave,L,18,.004,.32,.62,.74,.10,curl=.13,clump=(170,.60),lay=rng.random(len(P))*.026,seed=4)
        # off the neck and over the shoulders: behind for most, a fall in front of each shoulder
        sh=J['upperarm01.L'][0]; y0=J['neck01'][0][1]+.02; k=ss(y0+.05,y0-.03,X[...,1]); fwd=np.where((X[:,4,2]>sk.c[2]+.01)&(abs(X[:,4,0])>.05),1,-1)[:,None]; X[...,2]+=k*(np.where(fwd>0,.055,-.050)); X[...,0]+=k*np.sign(X[...,0])*np.where(fwd>0,.012,.02)
        t=np.linspace(0,1,X.shape[1])[None]; a=t*15+q[:,None]*40; X[...,0]+=np.sin(a)*.006*t; X[...,2]+=np.cos(a)*.005*t
        out('hair-rae',sk,[ribbons(X,NR,rng.uniform(.007,.012,len(X)),q,rng)])
    if which in('short','full'):
        B=h['mask_at'] ; P,N=sk.roots(5200 if which=='full' else 5200,B,rng); L=(rng.uniform(.020,.034,len(P)) if which=='full' else rng.uniform(.007,.012,len(P))); chin=h['chin']; L*=np.where(P[:,1]>h['mouth'][1]+.004,.55,1)*(.75+.5*np.exp(-((P[:,0])/.028)**2)*(which=='full')); X,NR,q=grow(sk,P,N,lambda p,n:np.concatenate([np.sign(p[:,:1])*.18*(abs(p[:,:1])>.012)-p[:,:1]*6*(p[:,1:2]<chin[1]),-1+0*p[:,:1],.12+0*p[:,:1]],1)+n*.22,L,5,.001,.45,.2,.6,.18,clump=(420,.35),lay=rng.random(len(P))*(.006 if which=='full' else .002),seed=3); out('beard-'+which,sk,[ribbons(X,NR,rng.uniform(.0028,.0045,len(X)),q,rng)])
    if which.startswith('brows'):
        f=which.endswith('rae'); out(which,sk,[brows(sk,rng,f),lashes(h,rng,f)])
def beard_mask(h):
    """the painted beard, read back at any point on him"""
    X=h['X'][h['hit']]; d=h['mask']['beard'][h['hit']]; t=cKDTree(X[::3]); v=d[::3]
    def f(p): dd,i=t.query(p); return v[i]*(dd<.004)
    return f
if __name__=='__main__':
    w=sys.argv[1:]
    if any(x.endswith('rae') for x in w):
        h=HD.make('rae',RAE,'skin_young_caucasian_female_bare.jpg',True,256); [make(x,h) for x in w if x.endswith('rae')]
    w=[x for x in w if not x.endswith('rae')]
    if w:
        h=HD.make('darrow',DARROW,'skin_middleage_caucasian_male_bare.jpg',False,512)
        if 'short' in w or 'full' in w: HD.paint(h); h['mask_at']=beard_mask(h)
        else: e=h['J']; h['mouth']=(e['oris05'][0]+e['oris01'][0])/2
        [make(x,h) for x in w]
