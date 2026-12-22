"""What goes over the shirt: the laced jerkin, the quilted gambeson, the mail, the drover's coat with its cape.
Long skirts are saved as grids with a 'pin' per vertex: the page lets them hang and swing as real cloth."""
from basics import *
from scipy.ndimage import gaussian_filter1d as gf
def rn(V,F): return normals(V,tris(F))
def face_out(V,F,c):
    return F[:,::-1] if (rn(V,F)*(V-c)).sum(1).mean()<0 else F
def arm_plane(B,off): # >0 on the torso's side of the armhole: an upright cut through the shoulder, and never below the armpit
    S=B.J['upperarm01.L'][0]
    return lambda v:np.maximum(S[0]+off-abs(v[:,0])-.10*np.clip(S[1]-.02-v[:,1],0,.3),(S[1]-.20-v[:,1]))
def body_cut(B,L,hem,sleeve,neck=.066,armhole=None,only=None,levels=1):
    V=B.V; fc=V[B.F].mean(1); fr=B.reg[B.F].max(1); fmin=B.reg[B.F].min(1); t=arm_t(B,fc); ny=L['neck']; keep=(fmin>=1)&(fr<=5)&(fc[:,1]>hem-.05)&(fc[:,1]<ny+.075)&(t<1.97)
    if only=='arms': keep&=(abs(fc[:,0])>.10)&(fmin>=2)
    if armhole is not None: keep&=(fr<=4)
    c=Cut(B,keep,levels); nz=B.J['neck01'][0][2]+.012; 
    if only!='arms': c.trim(lambda v:np.hypot(v[:,0],(v[:,2]-nz)*.92)-neck)
    if armhole is not None: c.trim(arm_plane(B,armhole))
    if only=='arms': S0=B.J['upperarm01.L'][0]; c.trim(lambda v:abs(v[:,0])-S0[0]+.026+.12*np.clip(S0[1]-.02-v[:,1],0,.16))
    if sleeve and armhole is None: c.trim(lambda v:(sleeve-np.where(abs(v[:,0])>.2,arm_t(B,v),0))*.27)
    if only!='arms' and hem>L['hip']-.12: c.trim(lambda v:v[:,1]-hem)
    c.at=arm_t(B,c.V0)*(c.W[:,[BONES.index(b+'.'+s) for s in 'LR' for b in('upperarm01','upperarm02','lowerarm01','lowerarm02')]].sum(1)>.5); return c
def layer(B,amount,it=20):
    V,Fq=soft_body(B); n=rn(V,Fq); return smooth(V+n*amount,tris(Fq),it,.4),Fq
def rim(P,D,c,mid,t,tone=None,skip=lambda m:False,bulge=.25):
    """give every open edge its thickness"""
    n=rn(D,c.F)
    for r in loops(c.F):
        R=D[r]; 
        if skip(R.mean(0)): continue
        e=np.linalg.norm(R[0]-R[-1])<.03; k=len(r); T_=np.gradient(R,axis=0); T_/=np.maximum(np.linalg.norm(T_,axis=1,keepdims=True),1e-9); out=np.cross(T_,n[r]); m=c.F[np.isin(c.F,r).any(1)]; ins=D[m].mean(1).mean(0)
        nb=smooth(D,tris(c.F),1,1.)[r]-R; out*=np.sign((out*nb).sum(1).mean())*-1
        rows=[R,R+out*t*bulge-n[r]*t*.3,R+out*t*bulge*.8-n[r]*t*.75,R-n[r]*t,R-n[r]*t*1.1-out*t*2.5]; Vr=np.concatenate(rows); q=np.array([[a*k+b,a*k+(b+1)%k,(a+1)*k+(b+1)%k,(a+1)*k+b] for a in range(len(rows)-1) for b in range(k if e else k-1)]); fo=np.concatenate([n[r]*.6+out]*len(rows)); q=q[:,::-1] if (rn(Vr,q)*fo).sum(1).mean()<0 else q
        tn=np.full((len(Vr),3),[.5,.5,0.]); 
        if tone is not None: tn[:]=tone
        P.add(Vr,q,np.concatenate([c.W[r]]*len(rows)),mid,tn)
def radius(over,y0,n=120,band=.028,win=.09,amax=.24):
    V=np.concatenate([o[2] if len(o)>2 else o[0] for o in over]); m=(abs(V[:,1]-y0)<band)&(abs(V[:,0])<amax); a=np.linspace(0,2*np.pi,n,endpoint=False); Q=V[m]; cz=(Q[:,2].min()+Q[:,2].max())/2; th=np.arctan2(Q[:,0],Q[:,2]-cz); rr=np.hypot(Q[:,0],Q[:,2]-cz); return a,gf(np.array([np.max(np.where(abs((th-x+np.pi)%(2*np.pi)-np.pi)<win,rr,0)) for x in a]),3,mode='wrap'),cz
def skirt(B,L,over,y0,y1,name,flare=.10,nt=60,nr=20,open_=(),lap=0.,grow=.0,mass=.4,bend=2.,slot=0,frames=40,legs=.008,waves=0,tone=None,thick=.004,save_=True,out=.004,pinrows=2,fr=.0,ripple=.012):
    out-=0
    """a skirt hung from the waist: a grid of nr rows by nt round, parted at the angles in open_ (one part per panel)"""
    a0,R,cz=radius(over,y0); bodyV,bodyF=layer(B,legs,6); parts=[]; cuts=sorted(open_) or [None]; res=[]
    for k,s in enumerate(cuts):
        if s is None: A=np.linspace(0,2*np.pi,nt+1); closed=True
        else: e=(cuts[(k+1)%len(cuts)]-s)%(2*np.pi) or 2*np.pi; n_=max(12,int(nt*e/(2*np.pi))); A=np.linspace(s-lap,s+e+lap,n_+1); closed=False
        m=len(A); rows=[]
        for r in range(nr):
            v=r/(nr-1); rad=np.interp(A%(2*np.pi),np.r_[a0,2*np.pi],np.r_[R,R[0]])+out+flare*v**.9+ripple*ss(.05,.7,v)*(np.sin(A*(waves or 9)+k)+.4*np.sin(A*((waves or 9)*2-3)+1.3))+(np.linspace(0,1,m)*.004 if s is not None else 0); rows.append(np.stack([np.sin(A)*rad*(1+.0*v),np.full(m,y0+(y1-y0)*v),np.cos(A)*rad+cz],1))
        V=np.concatenate(rows); q=np.array([[r*m+i,r*m+i+1,(r+1)*m+i+1,(r+1)*m+i] for r in range(nr-1) for i in range(m-1)])
        if closed: V=np.concatenate([x[:-1] for x in rows]); m-=1; q=np.array([[r*m+i,r*m+(i+1)%m,(r+1)*m+(i+1)%m,(r+1)*m+i] for r in range(nr-1) for i in range(m)])
        q=q[:,::-1] if (rn(V,q)*(V-[0,0,cz])*[1,0,1]).sum(1).mean()<0 else q; pin=np.zeros(len(V)); pin[:pinrows*m]=1
        D=drape(V,q,[(bodyV,bodyF)],pin,frames=frames,grow=grow,mass=mass,bend=bend,tension=15,thick=.004); D=push_out(D,bodyV,bodyF,.003); W=np.zeros((len(V),66)); vv=np.repeat(np.arange(nr)/(nr-1),m); sx=D[:,0]; f=ss(0,.5,vv)*.75; l=ss(-.10,.10,sx); W[:,0]=1-f; W[:,BONES.index('upperleg01.L')]=f*l*.5; W[:,BONES.index('upperleg02.L')]=f*l*.5; W[:,BONES.index('upperleg01.R')]=f*(1-l)*.5; W[:,BONES.index('upperleg02.R')]=f*(1-l)*.5
        top=pin>0; W[top]=0; W[top,0]=.5; W[top,1]=.5
        tn=np.full((len(V),3),[.5,.5,0.]); tn[:,0]=.5-.26*ss(.72,1.0,vv); 
        if tone is not None: tn=tone(vv,D,tn)
        res.append((D,q,W,tn,m,closed,pin))
    if save_: 
        for k,(D,q,W,tn,m,closed,pin) in enumerate(res):
            P=Piece(); P.add(D,q,W,slot,tn); P.save(name+('' if len(res)==1 else f'-{k+1}'),B,[],extra={'pin':np.round(pin*255).astype(np.uint8),**grid_lengths(D,nr,m,closed)},meta={'grid':[nr,m,int(closed)],'thick':thick})
    return res
def cord(P,B,pts,r,mid,seg=7,n=None,W=None):
    pts=np.asarray(pts,float); 
    if n: pts=resample(pts,n,False)
    v,f=tube(pts,r,seg); P.add(v,f,weight_from(v,B) if W is None else np.repeat(W,len(v),0),mid)
def collar_band(P,B,D,c,mid,h=.045,t=.004,lean=.004,tone=None,gapdeg=0,neck=.075,n=72):
    """a standing collar round the neck, off the garment's own neck edge"""
    ny=B.J['neck01'][0][1]; zc=B.J['neck01'][0][2]+.012; be=np.array([v for x in loops(c.F) for v in x]); be=be[(D[be][:,1]>ny-.09)&(abs(D[be][:,0])<.14)]; Q=D[be]; ph=np.arctan2(Q[:,0],-(Q[:,2]-zc)); o=np.argsort(ph); M_=np.pi-math.radians(gapdeg); tt=np.linspace(-1,1,n); R=np.stack([np.interp(tt*M_,np.r_[ph[o]-2*np.pi,ph[o],ph[o]+2*np.pi],np.tile(Q[o][:,k],3)) for k in range(3)],1); R=gf(R,2,axis=0,mode='nearest'); od=np.stack([np.sin(tt*M_),0*tt,-np.cos(tt*M_)],1)
    top=np.array([0,0,zc-.004])+od*(neck-.004)[None]*[1,0,1] if np.ndim(neck) else np.array([0,0,zc-.004])+od*(neck-.004); top[:,1]=ny+.020+h*.55-.024*np.cos(np.pi-tt*M_)*1.; top[:,1]=np.maximum(top[:,1],R[:,1]+h*.45)
    pr=[(-.002,-.25),(.001,-.08),(.002,.10),(.001+lean*.4,.5),(lean,.92),(lean-.0008,1.0),(lean-t,1.0),(lean-t,.5),(-t-.001,0)]; V=np.concatenate([R*(1-max(b,0))+top*max(b,0)+od*a+np.array([0,min(b,0)*h,0]) for a,b in pr]); q=np.array([[a*n+i,a*n+i+1,(a+1)*n+i+1,(a+1)*n+i] for a in range(len(pr)-1) for i in range(n-1)]); q=q[:,::-1] if (rn(V,q)*np.tile(od,(len(pr),1)))[n:4*n].sum(1).mean()<0 else q; BV,BF=B.ease(B.V[:NB],B.W[:NB]),B.F; V=push_out(V,BV,BF,.003); tn=np.full((len(V),3),[.5,.5,0.]); 
    if tone is not None: tn[:]=tone
    P.add(V,q,weight_from(V,B),mid,tn); return R
def front_line(D,c,y1,y0):
    f=np.where((abs(c.V0[:,0])<1e-4)&(c.V0[:,2]>.0)&(c.V0[:,1]<y1)&(c.V0[:,1]>y0))[0]; f=f[np.argsort(-c.V0[f,1])]; X=D[f].copy(); X[:,0]=0; X=gf(X,1.5,axis=0,mode='nearest'); return resample(X,60,False)
def placket(P,B,X,w,h,mid,n,br,bmid,bh=.003,off=0.,first=4,last=56,tones=None):
    """the front edge lying over the other, and its buttons"""
    Wp=weight_from(X,B); tn=np.gradient(X,axis=0); no=np.stack([0*tn[:,0],-tn[:,2],tn[:,1]],1); no*=np.sign(no[:,2:]+1e-9); no/=np.linalg.norm(no,axis=1,keepdims=True); m=len(X); xs=[-w,-w*.97,-w*.5,0,w*.5,w*.97,w]; hs=[-.004,h*.7,h,h,h,h*.7,-.004]; V=np.concatenate([X+np.array([a+off,0,-abs(a)*.06])+no*b for a,b in zip(xs,hs)]); q=np.array([[a*m+b,(a+1)*m+b,(a+1)*m+b+1,a*m+b+1] for a in range(6) for b in range(m-1)]); q=q[:,::-1] if rn(V,q)[:,2].mean()<0 else q; tp=np.full((len(V),3),[.5,.5,0.]); tp[m:2*m,1]=.42; tp[5*m:6*m,1]=.42; P.add(V,q,np.tile(Wp,(7,1)),mid,tp)
    for k,u in enumerate(np.linspace(first,last,n).astype(int)):
        s=(1,1.12,.9,1.05,1)[k%5] if tones else 1; bv,bf=button(X[u]+no[u]*(h+bh*.7)+np.array([off,0,0]),no[u]+np.array([.05*math.sin(k*2.3),.04*math.cos(k*1.7),0]),br*s,bh); tb=np.full((len(bv),3),[.5,.5,0.]); 
        if tones: tb[:,1]=tones[k%len(tones)]
        P.add(bv,bf,np.repeat(Wp[u:u+1],len(bv),0),bmid,tb)
def jerkin(B,L):
    hem=L['waist']-.115; c=body_cut(B,L,hem,None,neck=.078,armhole=.004); ny=L['neck']; i,j=c.slit(lambda v:v[:,2]>.0); y=c.V0[:,1]; T=tris(c.F); under=layer(B,.018,10); e=.024+.012*ss(L['waist']+.05,hem,y); V=smooth(c.V+c.N*e[:,None],T,40,.5,mask=(~c.edge)*1.); V=push_out(V,*under,.006); V=smooth(V,T,6,.4,mask=(~c.edge)*1.); V=push_out(V,*under,.006)
    up=ss(hem,ny,y); g=.012+.010*up+.030*ss(ny-.11,ny,y); fm=np.exp(-(abs(c.V0[:,0])/.035)); V[:,0]+=c.side*g*np.where(c.edge,1,fm)*(c.V0[:,2]>0); w=.004*np.sin(y*41+c.V0[:,0]*9)*np.exp(-((y-L['waist']-.03)/.06)**2); V+=rn(V,c.F)*w[:,None]; V=push_out(V,*under,.004); P=Piece(); tone=np.full((len(V),3),[.5,.5,0.]); d=np.full(len(V),9.); ed=np.unique(np.concatenate(loops(c.F))); d=cKDTree(V[ed]).query(V)[0]; tone[:,0]=.5+.42*ss(.03,.0,d)+.16*ss(L['waist']+.1,L['waist'],y); tone[:,1]=.5-.14*np.exp(-((d-.011)/.0025)**2); P.add(V,c.F,c.W,0,tone); rim(P,V,c,0,.0042,[.85,.5,0]); D=V
    # the lace: eyelets down each edge, one thong crossing between them
    ey={}; 
    for s in (1,-1):
        m=c.edge&(c.side==s)&(y<ny-.065)&(y>hem+.015); I_=np.where(m)[0]; I_=I_[np.argsort(-y[I_])]; X=resample(D[I_],9,False); X[:,0]+=s*.011; n=rn(D,c.F)[I_]; nn=n.mean(0); nn/=np.linalg.norm(nn); ey[s]=(X+nn*.002,nn)
        for x in X: bv,bf=button(x+nn*.0012,nn,.0052,.0016); P.add(bv,bf,weight_from(bv,B),2)
    for s in (1,-1):
        pts=[]; 
        for k in range(9): X,n=ey[s if k%2==0 else -s]; pts+= [X[k]+n*.002,X[k]+n*.0052]
        cord(P,B,pts[::-1],.0021,1,n=90)
    b0=ey[1][0][0]; b1=ey[-1][0][0]; f=np.array([0,0,1.]); cord(P,B,[b0+f*.004,(b0+b1)/2+f*.010+[.004,.006,0],(b0+b1)/2+f*.011+[-.012,-.018,0],(b0+b1)/2+f*.010+[-.020,-.055,0],(b0+b1)/2+f*.010+[-.018,-.082,0]],.0021,1,n=24); cord(P,B,[b1+f*.004,(b0+b1)/2+f*.012+[-.004,.004,0],(b0+b1)/2+f*.012+[.014,-.022,0],(b0+b1)/2+f*.010+[.017,-.05,0],(b0+b1)/2+f*.010+[.026,-.070,0]],.0021,1,n=24)
    P.save('jerkin',B,[under]); return D,c.F
def gambeson(B,L):
    hem=L['waist']-.03; ny=L['neck']; c=body_cut(B,L,hem,1.90,neck=.060); T=tris(c.F); y=c.V0[:,1]; at=c.at; under=layer(B,.010,10); e=.026-.008*ss(.1,.5,at)-.005*ss(1.2,1.85,at); V=smooth(c.V+c.N*e[:,None],T,46,.5,mask=ss(hem,hem+.05,y)*ss(ny+.02,ny-.03,y)*(1-.9*ss(1.75,1.88,at))); V=push_out(V,*under,.008); V=smooth(V,T,8,.4)
    wv=.0035*np.sin(y*52+np.arctan2(c.V0[:,0],c.V0[:,2])*2)*np.exp(-((y-L['waist']-.045)/.05)**2)*(at<=0)+.0036*np.sin(at*30+c.V0[:,2]*20)*np.exp(-((at-1.0)/.16)**2)+.0022*np.sin(at*46)*ss(1.3,1.8,at); V+=rn(V,c.F)*wv[:,None]; P=Piece(); tn=np.full((len(V),3),[.5,.5,0.]); seam=np.exp(-((at-.20)/.02)**2)*(at>0); tn[:,0]=.5-.24*ss(L['waist']+.12,hem,y)*(at<=0)-.3*ss(1.5,1.9,at)+.15*np.exp(-((at-1)/.12)**2); tn[:,1]=.5-.16*seam; P.add(V,c.F,c.W,(at>.20)*1,tn); rim(P,V,c,3,.007,[.4,.44,0],skip=lambda m:abs(m[0])<.33)
    collar_band(P,B,V,c,3,.052,.007,.004,[.45,.5,0],neck=.070); X=front_line(V,c,ny-.02,hem+.004); placket(P,B,X,.017,.0045,3,8,.0085,2,.004,.004,3,56); s=skirt(B,L,[(V,c.F,V[at<=0])],hem+.012,L['hip']-.16,'gambeson-skirt',flare=.045,nr=11,open_=(.03,),lap=.05,mass=.7,bend=6,slot=0,thick=.007,frames=26,out=-.004,ripple=.004); bodyD=(V,c.F); P.save('gambeson',B,[under,(s[0][0],s[0][1])]); belt(B,L,[(V,c.F,V[at<=0])],'belt-gambeson',w=.040); return bodyD
def hauberk(B,L,G):
    hem=L['waist']-.03; ny=L['neck']; c=body_cut(B,L,hem,1.28,neck=.071); y=c.V0[:,1]; at=c.at; T=tris(c.F); e=.034+.016*ss(.3,1.2,at); V=smooth(c.V+c.N*e[:,None],T,50,.5,mask=ss(hem,hem+.05,y)*ss(ny+.02,ny-.03,y)*ss(1.3,1.1,at)+.1*(at>1)); V=push_out(V,*G,.006); pin=np.zeros(len(V)); pin[y<hem+.02]=1; pin[(y>ny-.03)&(abs(c.V0[:,0])<.1)]=1; pin[at>1.2]=.6; D=drape(V,c.F,[G],pin,frames=26,grow=.03,mass=1.2,bend=.05,tension=20); ch=ss(-.0,.05,c.V0[:,2])*ss(hem+.06,hem+.14,y)*ss(ny-.05,ny-.10,y)*ss(.20,.16,abs(c.V0[:,0])); D=push_out(D,*G,.004); D=smooth(D,T,60,.5,mask=ch+.02); D=push_out(D,*G,.0035); P=Piece(); tn=np.full((len(D),3),[.5,.5,0.]); tn[:,0]=.5-.3*ss(.8,1.28,at); P.add(D,c.F,c.W,0,tn); rim(P,D,c,0,.003,skip=lambda m:m[1]<hem+.03); s=skirt(B,L,[(D,c.F,D[at<=0])],hem+.012,L['knee']+.02,'hauberk-skirt',flare=.075,nr=20,mass=1.4,bend=.1,slot=0,thick=.003,frames=34,out=-.004,waves=10,ripple=.016,legs=.012); P.save('hauberk',B,[G,(s[0][0],s[0][1])]); belt(B,L,[(D,c.F,D[at<=0])],'belt-hauberk',w=.044)
def drover(B,L):
    hem=L['waist']-.02; ny=L['neck']; c=body_cut(B,L,hem,1.90,neck=.072); y=c.V0[:,1]; at=c.at; T=tris(c.F); under=layer(B,.018,8); yv=ny-.055; c.slit(lambda v:(v[:,2]>.0)&(v[:,1]>yv)); y=c.V0[:,1]; at=np.r_[at,at[-0:][:0]] if len(at)==len(y) else np.r_[at,np.zeros(len(y)-len(at))]; T=tris(c.F); e=.030+.012*ss(.1,.6,at)+.004*ss(1.5,1.9,at)+.008*ss(ny-.15,L['waist']+.1,y); V=smooth(c.V+c.N*e[:,None],T,40,.5,mask=(~c.edge)*(ss(hem,hem+.05,y)*ss(ny+.02,ny-.03,y)*ss(1.95,1.8,at)+.08)); up=np.clip((y-yv)/(ny-yv),0,1.2); fm=np.exp(-(abs(c.V0[:,0])/.05))*(c.V0[:,2]>0); V[:,0]+=c.side*up*.020*fm*(y>yv); V=push_out(V,*under,.008); pin=np.zeros(len(V)); pin[y<hem+.02]=1; pin[(y>ny-.03)&(abs(c.V0[:,0])<.1)]=1; pin[at>1.82]=.9; pin[c.edge]=.8; D=drape(V,c.F,[under],pin,frames=30,grow=.05,mass=.5,bend=1.2,tension=14); D=push_out(D,*under,.005); D=smooth(D,T,3,.4); P=Piece(); tn=np.full((len(D),3),[.5,.5,0.]); tn[:,0]=.5+.35*np.exp(-((at-1.0)/.10)**2)-.25*ss(1.6,1.9,at)+.2*ss(ny-.1,ny,y); P.add(D,c.F,c.W,0,tn); rim(P,D,c,0,.005,[.75,.48,0],skip=lambda m:m[1]<hem+.03)
    X=front_line(D,c,yv+.004,hem+.004); placket(P,B,X,.022,.005,0,5,.0125,1,.0045,.006,4,55,tones=(.40,.40,.62,.40,.24))
    # the left cuff, turned: a deep fold of the lining side
    r=[r for r in loops(c.F) if D[r].mean(0)[0]>.3][0]; R=resample(D[r],56); ce=R.mean(0); ax=(B.ease(np.array([B.J['wrist.L'][0]]),np.eye(66)[[BONES.index('lowerarm01.L')]])-B.ease(np.array([B.J['lowerarm01.L'][0]]),np.eye(66)[[BONES.index('lowerarm01.L')]]))[0]; ax/=np.linalg.norm(ax); o=R-ce; o-=np.outer(o@ax,ax); ro=np.linalg.norm(o,axis=1).max(); o/=np.linalg.norm(o,axis=1,keepdims=True); rows=[ce+o*(ro+h)-ax*s for h,s in ((-.006,-.002),(.001,-.004),(.005,0),(.0075,.02),(.009,.045),(.0085,.062),(.003,.064))]; Vc=np.concatenate(rows); q=np.array([[a*56+i,a*56+(i+1)%56,(a+1)*56+(i+1)%56,(a+1)*56+i] for a in range(6) for i in range(56)]); P.add(Vc,face_out(Vc,q,ce),weight_from(Vc,B),2)
    # the collar, folded over and soft
    zc=B.J['neck01'][0][2]+.012; be=np.array([v for x in loops(c.F) for v in x]); be=be[(y[be]>ny-.05)&(abs(D[be][:,0])<.13)]; Q=D[be]; ph=np.arctan2(Q[:,0],-(Q[:,2]-zc)); o_=np.argsort(ph); M_=min(2.75,ph.max(),-ph.min()); t=np.linspace(-1,1,60); R=gf(np.stack([np.interp(t*M_,ph[o_],Q[o_][:,k]) for k in range(3)],1),2.5,axis=0,mode='nearest'); o=np.stack([np.sin(t*M_),0*t,-np.cos(t*M_)],1); tip=abs(t)**5; st=.034*(1-.25*tip); fall=.052+.02*tip; pr=[(-.002,-.006),(-.004,.35),(-.005,.75),(-.003,1.0),(.002,1.08),(.008,.98)]; V2=[R+o*h+np.array([0,1,0])*(st*u)[:,None] for h,u in pr]; base=V2[-1]
    for u in (.25,.5,.75,1.0): V2.append(base+o*(.005+.018*u+.012*u*tip)[:,None]-np.array([0,1,0])*(fall*u)[:,None]+np.array([1,0,0])*(np.sign(t)*tip*u*.014)[:,None]+np.array([0,0,1.])*(tip*u*.008)[:,None])
    V2.append(V2[-1]-o*.005); V2=np.concatenate(V2); m=len(pr)+5; q=np.array([[a*60+b,a*60+b+1,(a+1)*60+b+1,(a+1)*60+b] for a in range(m-1) for b in range(59)]); q=q[:,::-1] if ((rn(V2,q)*np.tile(o,(m,1))).sum(1)[-180:]).mean()<0 else q
    # the cape: a short cone over the shoulders, sewn on under the collar
    BV,BF=B.ease(B.V[:NB],B.W[:NB]),B.F; n=84; A=np.linspace(-1,1,n)*2.86; Ro=np.stack([np.interp(A,ph[o_],Q[o_][:,k]) for k in range(3)],1); Ro=gf(Ro,4,axis=0,mode='nearest'); oo=np.stack([np.sin(A),0*A,-np.cos(A)],1); rows=[]; nr=20
    for r_ in range(nr): u=r_/(nr-1); rows.append(Ro+oo*(.006+.235*u*(.62+.38*abs(np.sin(A))**1.2)+.010*u*np.sin(A*7))[:,None]+np.array([0,1,0])*(.022-.10*u-.10*u*u))
    Vc=np.concatenate(rows); q2=np.array([[a*n+i,a*n+i+1,(a+1)*n+i+1,(a+1)*n+i] for a in range(nr-1) for i in range(n-1)]); q2=q2[:,::-1] if rn(Vc,q2)[:,1].mean()<0 else q2; Vc=push_out(Vc,D,c.F,.010); pn=np.zeros(len(Vc)); pn[:2*n]=1; C=drape(Vc,q2,[(D,c.F)],pn,frames=36,grow=.0,mass=.5,bend=1.6,tension=16,thick=.004); C=push_out(C,D,c.F,.008); C=smooth(C,tris(q2),4,.4); C=push_out(C,D,c.F,.007); dd,jj=cKDTree(D).query(C,k=24); ww=1/(dd+.012)**1.2; Wc=(c.W[jj]*(ww/ww.sum(1,keepdims=True))[...,None]).sum(1); Pc=Piece(); vv=np.repeat(np.arange(nr)/(nr-1),n); tc=np.full((len(C),3),[.5,.5,0.]); tc[:,0]=.5+.3*ss(.85,1,vv)+.25*ss(.12,0,vv); Pc.add(C,q2,Wc,0,tc); V2=push_out(V2,BV,BF,.005); V2[-300:]=push_out(V2[-300:],C,q2,.006); V2=smooth(V2,tris(q),2,.4); P.add(V2,q,weight_from(V2,B),0,np.tile([.72,.5,0.],(len(V2),1)))
    # sewn back on: a run of pale stitches under the collar; the three-tined tear on the left front, closed small and tight
    nc=rn(C,q2)
    def stitch(p,d,l,r=.0010,mid=3): j=cKDTree(C).query(p)[1]; nn=nc[j]; p=C[j]+(p-C[j])-nn*((p-C[j])@nn); d=d-nn*(d@nn); d/=np.linalg.norm(d); cord(Pc,B,[p-d*l/2-nn*.001,p-d*l*.3+nn*.0016,p+d*l*.3+nn*.0016,p+d*l/2-nn*.001],r,mid,5)
    ring=C[(nr*0+3)*n:(3+1)*n]; 
    for k in range(4,n-4): 
        if k%1==0: stitch((ring[k]+ring[k+1])/2,ring[k+1]-ring[k]+oo[k]*.006*(1 if k%2 else -1),.0085)
    i0=np.argmin(((C-np.array([.115,C[:,1].max()-.135,.09]))**2).sum(1)); p0=C[i0]; nn=nc[i0]; e1=np.cross([0,1,0],nn); e1/=np.linalg.norm(e1); e2=np.cross(nn,e1); jx=np.random.default_rng(3)
    for col in (-.013,0,.013):
        for k in range(9): stitch(p0+e1*(col+jx.uniform(-.0006,.0006))+e2*(-.016+.004*k),e1*.9+e2*jx.uniform(-.25,.25),.0075+.001*jx.uniform(-1,1),.0009)
    Pc.save('drover-cape',B,[(D,c.F),(BV,BF)]); s=skirt(B,L,[(D,c.F,D[at<=0])],hem+.012,L['knee']-.13,'drover-skirt',flare=.085,ripple=.034,nr=24,open_=(.045,),lap=.05,mass=.6,bend=.9,slot=0,thick=.004,frames=44,out=-.003,waves=8,legs=.012); P.save('drover',B,[under,(C,q2),(s[0][0],s[0][1])])
if __name__=='__main__':
    B=Body(); L=landmarks(B); w=sys.argv[1:]
    if 'jerkin' in w: jerkin(B,L)
    if 'gambeson' in w or 'hauberk' in w: 
        G=gambeson(B,L)
        if 'hauberk' in w: hauberk(B,L,G)
    if 'drover' in w: drover(B,L)
