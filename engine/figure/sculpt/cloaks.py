"""The cloaks: a wide sheet hung from the shoulders and saved as a grid the page simulates, and what sits still at the
throat: the hood let down, the fur, the clasp."""
from coats import *
from hair import ribbons,unitv
def neck_ring(B,a,r=.084,front=-.030,back=.012):
    ny=B.J['neck01'][0][1]; zc=B.J['neck01'][0][2]+.004; o=np.stack([np.sin(a),0*a,np.cos(a)],1); y=ny+back+(front-back)*ss(-.2,1,np.cos(a)); return np.array([0,0,zc])+o*np.array([1.12,1,1.])*r+np.array([0,1,0])*y[:,None],o
def cloak(B,name,long=1.28,open_=.62,turn=0.,nt=64,nr=36,flare=.15,under=.034,mass=.45,bend=.35,ripple=.05,waves=9,frames=60,fray=0,slot=0,drop=.40,rise=0.):
    U,Uf=layer(B,under,10); a=np.linspace(open_/2,2*np.pi-open_/2,nt)+turn; R,o=neck_ring(B,a); rows=[]; k=nr*2-1
    for i in range(nr):
        s=long*(i/(nr-1)); e=min(s,.20); f=max(0,s-.20); rows.append(R+o*np.array([1.15,1,.92])*(e*.90+f*flare+ripple*ss(.12,.75,s)*(np.sin(a*waves+1+.5*np.sin(a*2))+.35*np.sin(a*(waves*2-3)+2)))[:,None]-np.array([0,1,0])*(e*drop+f*.97))
    V=np.concatenate(rows); q=np.array([[r*nt+i,r*nt+i+1,(r+1)*nt+i+1,(r+1)*nt+i] for r in range(nr-1) for i in range(nt-1)]); q=q[:,::-1] if (rn(V,q)*np.tile(o,(nr,1))).sum(1).mean()<0 else q; V[:nt*8]=push_out(V[:nt*8],U,Uf,.006)
    pin=np.zeros(len(V)); pin[:2*nt]=1; D=drape(V,q,[(U,Uf)],pin,frames=frames,mass=mass,bend=bend,tension=16,thick=.005,quality=6); D=push_out(D,U,Uf,.004); v=np.repeat(np.linspace(0,1,nr),nt); W=weight_from(D,B,k=10,power=1.); low=np.zeros((1,66)); low[0,0]=.45; low[0,BONES.index('spine03')]=.55; f=ss(.0,.22,v)[:,None]; W=W*(1-f)+low*f; W[:2*nt]=weight_from(D[:2*nt],B,k=24,power=.5)
    tn=np.full((len(D),3),[.5,.5,0.]); u=np.tile(np.linspace(0,1,nt),nr); ed=np.minimum(u,1-u); tn[:,0]=.5-.32*ss(.78,1.,v)+.16*ss(.06,0,ed)+.12*np.exp(-((v-.13)/.05)**2)
    if fray: tn[:,2]=np.maximum(ss(1-.045*fray,1.0,v),ss(.018*fray,0,ed)*.8)
    P=Piece(); P.add(D,q,W,slot,tn); P.save(name,B,[],extra={'pin':np.round(pin*255).astype(np.uint8),**grid_lengths(D,nr,nt,False)},meta={'grid':[nr,nt,0],'thick':.004}); return D,q,nt
def hood(B,P,C,cq,mid,long=.33,open_=1.0,turn=0.,n=72,m=22,fray=0,puff=.03,lift=.05):
    """let down: it rises round the neck, turns over, and hangs behind in a soft bag"""
    U,Uf=layer(B,.036,10); a=np.linspace(open_/2,2*np.pi-open_/2,n)+turn; R,o=neck_ring(B,a,.080,-.022,.016); b=ss(-.15,1,-np.cos(a-turn)); Lg=.105+(long-.105)*b; rows=[]
    for i in range(m):
        t=i/(m-1); s=Lg*t; up=np.minimum(s,lift); f=np.maximum(0,s-lift); rows.append(R+o*(.006+.012*np.sin(np.minimum(t*4,1)*np.pi/2)+f*.62+.010*np.sin(a*5)*t)[:,None]+np.array([0,1,0])*(up-f*.55)[:,None])
    V=np.concatenate(rows); q=np.array([[r*n+i,r*n+i+1,(r+1)*n+i+1,(r+1)*n+i] for r in range(m-1) for i in range(n-1)]); q=q[:,::-1] if (rn(V,q)*np.tile(o,(m,1)))[n*8:].sum(1).mean()<0 else q; pin=np.zeros(len(V)); pin[:2*n]=1; pin[2*n:4*n]=.5; D=drape(V,q,[(U,Uf),(C,cq)],pin,frames=44,grow=.10,mass=.35,bend=.5,tension=12,thick=.005); D=push_out(D,U,Uf,.012); v=np.repeat(np.linspace(0,1,m),n); D=D+rn(D,q)*(puff*np.sin(np.clip(v,0,1)*np.pi)**1.2*np.tile(b,m))[:,None]; D=smooth(D,tris(q),3,.45); W=weight_from(D,B,k=24,power=.6); tn=np.full((len(D),3),[.5,.5,0.]); tn[:,0]=.5+.18*ss(.85,1,v)
    if fray: tn[:,2]=ss(.86,1,v)*.9
    P.add(D,q,W,mid,tn)
    # the lining's edge, seen inside the neck
    I_=D[:6*n]-rn(D,q)[:6*n]*.006; qi=q[(q<6*n).all(1)][:,::-1]; P.add(I_,qi,W[:6*n],mid,np.tile([.35,.42,0.],(6*n,1))); return D,q
def disc(P,B,c,n,r,mid,W,h=.004,ring=True):
    n=np.asarray(n,float)/np.linalg.norm(n); t=np.cross(n,[0,1,0]); t/=np.linalg.norm(t); b=np.cross(n,t); a=np.linspace(0,2*np.pi,30,endpoint=False); prof=[(0,h*.9),(r*.45,h*.8),(r*.55,h*.35),(r*.72,h*.35),(r*.80,h*1.2),(r*.95,h*1.1),(r,h*.4),(r*.97,-h)]; V=np.concatenate([c+np.outer(np.cos(a),t)*x+np.outer(np.sin(a),b)*x+n*y for x,y in prof]); q=np.array([[k*30+i,k*30+(i+1)%30,(k+1)*30+(i+1)%30,(k+1)*30+i] for k in range(len(prof)-1) for i in range(30)]); q=q[:,::-1] if (rn(V,q)@n)[60:120].mean()<0 else q; P.add(V,q,np.repeat(W,len(V),0),mid)
def clasp(B,P,D,nt,mid,kind='disc',row=2):
    a,b=D[row*nt],D[(row+1)*nt-1]; W=weight_from(((a+b)/2)[None],B,k=24,power=.6); f=np.array([0,.12,1.]); f/=np.linalg.norm(f); a=a+f*.006; b=b+f*.006
    if kind=='bar': cord(P,B,[a,(a+b)/2+f*.014-[0,.006,0],b],.0032,mid,W=W,n=14); disc(P,B,a,f,.017,mid,W); disc(P,B,b,f,.017,mid,W)
    else: c=(a+b)/2+f*.012; cord(P,B,[a,c,b],.0028,mid,W=W,n=14); disc(P,B,c,f,.026,mid,W,.005)
def fur(B,name,path,rad,n,long,rng,col=(.5,.5),W=None,comb=None):
    """a roll of fur along a line: short thick locks, laid back"""
    V,q=tube(path,rad,18,True); T=tris(q); Nn=rn(V,q); a,b,c=V[T[:,0]],V[T[:,1]],V[T[:,2]]; ar=np.linalg.norm(np.cross(b-a,c-a),axis=1); t=rng.choice(len(T),n,p=ar/ar.sum()); u=rng.random((n,2)); u=np.where(u.sum(1,keepdims=True)>1,1-u,u); P0=a[t]+(b[t]-a[t])*u[:,:1]+(c[t]-a[t])*u[:,1:]; N=unitv(Nn[T[t]].mean(1)); Wv=weight_from(V,B,k=24,power=.6); Wr=Wv[T[t][:,0]]
    d=unitv(N*.75+np.array([0,-.55,0])+(comb(P0) if comb else 0)+rng.normal(0,.28,(n,3))); L=long*rng.uniform(.6,1.25,n); X=[P0-N*.002]; 
    for k in range(4): d=unitv(d+np.array([0,-.20,0])+rng.normal(0,.10,(n,3))); X.append(X[-1]+d*(L/4)[:,None])
    X=np.stack(X,1); NR=np.repeat(N[:,None],5,1); r=ribbons(X,NR,rng.uniform(.006,.011,n),rng.random(n),rng,roll=.5,taper=.75); W2=np.repeat(Wr,10,0); si,sw=top4(W2); m,a_=pack_mesh(r[0],r[2],r[1],r[3],si,sw,col=r[4],extra={'t':oct8(r[5])}); return m,a_,(V,q,Wv)
if __name__=='__main__':
    B=Body(); w=sys.argv[1]; rng=np.random.default_rng(4)
    if w=='blanket': C,q,n=cloak(B,'cloak-blanket',1.08,.42,flare=.17,fray=1,mass=.35,bend=.3,waves=8); P=Piece(); hood(B,P,C,q,0,.30,.7,fray=1); clasp(B,P,C,n,1,'bar',4); P.save('cloak-blanket-top',B,[(C,q),layer(B,.03,10)])
    if w=='moss': C,q,n=cloak(B,'cloak-moss',1.27,.60,mass=.5); P=Piece(); hood(B,P,C,q,0,.36,.95); clasp(B,P,C,n,1,'disc',2); P.save('cloak-moss-top',B,[(C,q),layer(B,.03,10)])
    if w=='midnight': C,q,n=cloak(B,'cloak-plain',1.31,.66,mass=.5,waves=10); P=Piece(); hood(B,P,C,q,0,.20,1.0,puff=.02); clasp(B,P,C,n,1,'disc',2); P.save('cloak-plain-top',B,[(C,q),layer(B,.03,10)])
    if w=='mantle': C,q,n=cloak(B,'cloak-mantle',1.33,.50,turn=-1.15,mass=.6,waves=7); P=Piece(); hood(B,P,C,q,0,.13,.7,turn=-1.15,puff=.012); clasp(B,P,C,n,1,'disc',1); P.save('cloak-mantle-top',B,[(C,q),layer(B,.03,10)])
    if w=='fur':
        C,q,n=cloak(B,'cloak-fur',1.29,.62,mass=.7,waves=8,ripple=.045); P=Piece(); a=np.linspace(.40,2*np.pi-.40,46); R,o=neck_ring(B,a,.112,-.050,.016); dn=lambda s:np.array([[s*(.052+.012*k),R[0 if s>0 else -1][1]-.028*k-.012,R[0][2]+.004+.004*k] for k in range(1,8)]); path=np.concatenate([dn(1)[::-1],R,dn(-1)]); path=gf(path,2,axis=0,mode='nearest'); rad=.034*np.concatenate([np.linspace(.45,1,7),np.full(46,1.),np.linspace(1,.45,7)]); path=push_out(path,*layer(B,.03,10),.018); m,a_,(V,qq,Wv)=fur(B,'fur',path,rad,3600,.034,rng); save('cloak-fur-collar',m,a_); P.add(V,qq,Wv,0,np.tile([.4,.25,0.],(len(V),1))); clasp(B,P,C,n,1,'disc',3); P.save('cloak-fur-top',B,[(C,q),layer(B,.03,10)])
