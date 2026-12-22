"""What he always has on: the linen shirt with its sleeves rolled, wool trousers, a belt, boots or shoes; and the skin that shows."""
from tailor import *
from paint import raster
def landmarks(B):
    J=B.J; return dict(waist=J['spine04'][0][1]+.012,hip=J['upperleg01.L'][0][1],neck=J['neck01'][0][1],knee=J['lowerleg01.L'][0][1],ankle=J['foot.L'][0][1])
def arm_t(B,V,s=None):
    """how far down the arm a rest-pose point is: 0 shoulder, 1 elbow, 2 wrist"""
    o=np.sign(V[:,0]); o[o==0]=1; r=np.zeros(len(V))
    for sd,sg in (('L',1),('R',-1)):
        S,E,W=(B.J[k+sd][0] for k in ('upperarm01.','lowerarm01.','wrist.')); m=o==sg; p=V[m]; a=((p-S)@(E-S))/((E-S)@(E-S)); b=((p-E)@(W-E))/((W-E)@(W-E)); r[m]=np.where(b>0,1+b,np.minimum(a,1))
    return r
def body_ease(B): return B.ease(B.V[:NB],B.W[:NB]),B.F
def shirt(B,L,sleeve=1.10,long=False,name='shirt',open_to=.150):
    V=B.V; fc=V[B.F].mean(1); fr=B.reg[B.F].max(1); fmin=B.reg[B.F].min(1); t=arm_t(B,fc); ny=L['neck']; keep=(fmin>=1)&(fr<=5)&(fc[:,1]>L['waist']-.075)&(fc[:,1]<ny+.075)&(t<1.97)
    c=Cut(B,keep,1); nz=B.J['neck01'][0][2]+.012; c.trim(lambda v:np.hypot(v[:,0],(v[:,2]-nz)*.92)-.066); c.trim(lambda v:((sleeve if not long else 1.93)-.04-np.where(abs(v[:,0])>.2,arm_t(B,v),0))*.27); c.trim(lambda v:v[:,1]-L['waist']+.03); yv=ny-open_to; i,j=c.slit(lambda v:(v[:,2]>.02)&(v[:,1]>yv)); at=arm_t(B,c.V0)*(c.W[:,[BONES.index(b+'.'+s) for s in 'LR' for b in('upperarm01','upperarm02','lowerarm01','lowerarm02')]].sum(1)>.5)
    # ease: a full shirt, loose at the belly and the sleeve, close on the shoulder
    y=c.V0[:,1]; e=.008+.022*ss(ny-.10,L['waist']+.12,y)*ss(L['waist']-.012,L['waist']+.045,y)-.003*ss(.05,.25,at)+.013*ss(.35,.8,at); V=c.V+c.N*e[:,None]
    up=np.clip((y-yv)/(ny-yv),0,1.2); sd=np.where(c.edge,c.side,np.sign(c.V0[:,0]+1e-9)); fm=(c.V0[:,2]>.0)*np.exp(-(abs(c.V0[:,0])/.05)); V[:,0]+=sd*up**1.1*.036*fm*(y>yv); V[:,2]+=up*.006*fm
    tor=(at<=.05)*1.; V=push_out(smooth(V,tris(c.F),40,.5,mask=(~c.edge)*(.12+.88*tor)*ss(L['waist']-.01,L['waist']+.06,y)),*soft_body(B),.008); pin=np.zeros(len(V)); pin[y<L['waist']+.002]=1
    nk=(y>ny-.035)&(abs(c.V0[:,0])<.10); pin[nk]=np.maximum(pin[nk],.9); pin[at>sleeve-.10]=.95; pin[c.edge]=.6
    BV,BF=soft_body(B); D=drape(V,c.F,[(BV,BF)],pin,frames=34,grow=.07,mass=.2,bend=.16,tension=9); D=push_out(D,BV,BF,.0045); D=smooth(D,tris(c.F),5,.5,mask=.12+.75*ss(L['waist']+.12,L['waist']+.24,y)*ss(.12,.0,at)); ch=ss(-.0,.05,c.V0[:,2])*ss(L['waist']+.10,L['waist']+.17,y)*ss(ny-.05,ny-.09,y)*ss(.19,.15,abs(c.V0[:,0])); D=smooth(D,tris(c.F),45,.5,mask=ch*(~c.edge)); D=push_out(D,BV,BF,.004); D-=normals(D,tris(c.F))*(.0055*ss(sleeve-.13,sleeve-.07,at))[:,None]; P=Piece(); lost=np.zeros(len(D),bool); kf=~lost[c.F].any(1); ids,c.F=compact(c.F[kf]); D=D[ids]; y=y[ids]; at=at[ids]; [setattr(c,k,getattr(c,k)[ids]) for k in ('V0','W','edge','side')]
    ek=ss(L['waist']+.09,L['waist']+.16,D[:,1])*ss(ny-.09,ny-.14,D[:,1])*ss(.03,.07,D[:,2])*(~c.edge); D=even(D,tris(c.F),np.where((at<=.02)&(D[:,2]>.0),ek,-2.),.030); D=D+normals(D,tris(c.F))*(ek*(at<=.02)*.007)[:,None]
    n=normals(D,tris(c.F)); tone=np.full((len(D),3),[.5,.5,0.]); tone[:,0]=.5-.16*ss(L['waist']+.10,L['waist'],y)-.10*ss(.55,1.1,at); tone[c.edge,1]=.44; P.add(D,c.F,c.W,0,tone)
    # the shirt's own depth at its edges: a hem folded in
    for r in loops(c.F):
        R=D[r]; m=R.mean(0); 
        if m[1]<L['waist']: continue
        inn=R-n[r]*.004; T=np.gradient(R,axis=0); k=len(r); q=np.array([[a,a+1,a+1+k,a+k] for a in range(k-1)]); P.add(np.concatenate([R,inn]),q,np.concatenate([c.W[r]]*2),0)
    # sleeves rolled: three turns of cloth above the cut
    if not long:
        for r in loops(c.F):
            R=D[r]; 
            if abs(R.mean(0)[0])<.2: continue
            R=resample(R,56); ce=R.mean(0); sd2='L' if ce[0]>0 else 'R'; ax=B.ease(np.array([B.J['wrist.'+sd2][0]]),np.eye(66)[[BONES.index('lowerarm01.'+sd2)]])[0]-B.ease(np.array([B.J['lowerarm01.'+sd2][0]]),np.eye(66)[[BONES.index('lowerarm01.'+sd2)]])[0]; ax/=np.linalg.norm(ax); rad=R-ce; rad-=np.outer(rad@ax,ax); rl=np.linalg.norm(rad,axis=1).max()*.93; ce=ce+ax*(((R-ce)@ax).min()-.004); e1=np.cross(ax,[0,0,1.]); e1/=np.linalg.norm(e1); e2=np.cross(ax,e1); a=np.linspace(0,2*np.pi,56,endpoint=False); rn=np.outer(np.cos(a),e1)+np.outer(np.sin(a),e2)
            pr=[(-.004,-.006),(.0035,-.007),(.0068,-.002),(.0072,.008),(.0064,.016),(.0088,.0175),(.0105,.022),(.0100,.034),(.0082,.043),(.0040,.0455),(-.004,.043)]; Vr=[]
            for u,(h,s2) in enumerate(pr): w=.0022*np.sin(a*3+u*.35+ce[0]*9)+.0016*np.sin(a*7+u*.8)+.0011*np.sin(a*13-u); Vr.append(ce+rn*(rl+h+.0025+w)[:,None]+ax*(s2+.0035*np.sin(a*2+1+u*.1))[:,None])
            Vr=np.concatenate(Vr); q=np.array([[u*56+k,u*56+(k+1)%56,(u+1)*56+(k+1)%56,(u+1)*56+k] for u in range(len(pr)-1) for k in range(56)]); 
            if ((normals(Vr,tris(q))*(Vr-ce)).sum(1)).mean()<0: q=q[:,::-1]
            P.add(Vr,q,weight_from(Vr,B),0)
    # the collar: a band up the neck, folded over, its points falling open
    # its seam, read off the shirt by angle round the neck: 0 at the nape, out to where the front falls open
    from scipy.ndimage import gaussian_filter1d as gf
    zc=B.J['neck01'][0][2]+.012; be=np.array([v for x in loops(c.F) for v in x]); be=be[(y[be]>ny-.075)&(abs(D[be][:,0])<.13)]; Q=D[be]; ph=np.arctan2(Q[:,0],-(Q[:,2]-zc)); o_=np.argsort(ph); ph=ph[o_]; Q=Q[o_]; M_=min(2.62,ph.max(),-ph.min()); t=np.linspace(-1,1,60); R=np.stack([np.interp(t*M_,ph,Q[:,k]) for k in range(3)],1); R=gf(R,2.2,axis=0,mode='nearest'); o=np.stack([np.sin(t*M_),0*t,-np.cos(t*M_)],1); tip=abs(t)**5; st=.030*(1-.30*tip); fall=.038+.024*tip; V2=[]; pr=[(-.001,-.004),(-.004,.35),(-.006,.75),(-.005,1.0),(-.001,1.05),(.003,.97)]
    for h,u in pr: V2.append(R+o*h+np.array([0,1,0])*(st*u)[:,None])
    base=V2[-1]
    for u in (.25,.5,.75,1.0): V2.append(base+o*(.004+.012*u+.010*u*tip)[:,None]-np.array([0,1,0])*(fall*u)[:,None]+np.array([1,0,0])*(np.sign(t)*tip*u*.012)[:,None]+np.array([0,0,1.])*(tip*u*.006)[:,None])
    V2.append(V2[-1]-o*.002+np.array([0,.001,0])); V2=np.concatenate(V2); m=len(pr)+5; q=np.array([[a*60+b,a*60+b+1,(a+1)*60+b+1,(a+1)*60+b] for a in range(m-1) for b in range(59)]); 
    q=q[:,::-1] if ((normals(V2,tris(q))*np.tile(o,(m,1))).sum(1)[-180:]).mean()<0 else q; V2=push_out(V2,BV,BF,.004); V2[-300:]=push_out(V2[-300:],D,c.F,.0035); V2=smooth(V2,tris(q),2,.4); W2=weight_from(V2,B); P.add(V2,q,W2,0)
    # the placket and its buttons
    fr=np.where((abs(c.V0[:,0])<1e-4)&(c.V0[:,2]>.02)&(~c.edge)&(y<yv+.01))[0]; fr=fr[np.argsort(-y[fr])]; X=D[fr]; X[:,0]=gf(X[:,0],3); X=gf(X,1.2,axis=0); X=resample(X,40,False); Wp=weight_from(X,B); tn=np.gradient(X,axis=0); no=np.stack([0*tn[:,0],-tn[:,2],tn[:,1]],1); no*=np.sign(no[:,2:]); no/=np.linalg.norm(no,axis=1,keepdims=True); xs=[-.0145,-.014,-.007,0,.007,.014,.0145]; hs=[-.002,.0022,.003,.0032,.003,.0022,-.002]; Vp=np.concatenate([push_out(X+np.array([a,0,0]),D,c.F,.001)+no*h for a,h in zip(xs,hs)]); q=np.array([[a*40+b,(a+1)*40+b,(a+1)*40+b+1,a*40+b+1] for a in range(6) for b in range(39)]); q=q[:,::-1] if normals(Vp,tris(q))[:,2].mean()<0 else q; tp=np.full((len(Vp),3),[.5,.5,0.]); tp[40:80,1]=.42; tp[200:240,1]=.42; P.add(Vp,q,np.tile(Wp,(7,1)),0,tp)
    for u in range(4,40,8): p=X[u]+no[u]*.0052; bv,bf=button(p,no[u],.0062,.0028); P.add(bv,bf,np.repeat(Wp[u:u+1],len(bv),0),1)
    P.body=(D,c.F); P.save(name,B,[(BV,BF)]); return P
def trousers(B,L,name='trousers',grow=.055,tuck=None):
    fc=B.V[B.F].mean(1); r=B.reg[B.F]; keep=((r.min(1)>=2)&(r.max(1)<=3)|(r.min(1)>=7)|((r.min(1)>=2)&(r.max(1)<=7)))&(fc[:,1]<L['waist']+.022)&(fc[:,1]>L['ankle']+.045)&(r.max(1)!=9)&~np.isin(r,(4,5,6)).any(1); c=Cut(B,keep,1); y=c.V0[:,1]; e=.0085+.013*ss(L['hip']+.07,L['hip']-.14,y)+(.010 if not tuck else .003)*ss(L['knee']+.10,L['knee']-.08,y); 
    if tuck: e=e*ss(tuck-.055,tuck+.035,y)+.0025*ss(tuck+.035,tuck-.055,y)+.005*np.exp(-((y-tuck-.045)/.035)**2)
    V=c.V+c.N*e[:,None]; cr=(abs(c.V0[:,0])<.05)&(y<L['hip']-.02)&(y>L['hip']-.13); V=push_out(smooth(V,tris(c.F),24,.5,mask=(.35+.65*(np.exp(-((y-L['hip']+.03)/.09)**2)))*ss(L['waist']+.02,L['waist']-.04,y)),*body_ease(B),.007)
    pin=np.zeros(len(V)); pin[y>L['waist']-.02]=1; pin[y<(L['ankle']+.075 if not tuck else tuck-.02)]=.7 if not tuck else 1; pin=np.maximum(pin,.25*ss(L['hip']-.06,L['hip']+.02,y)); BV,BF=body_ease(B); D=drape(V,c.F,[(BV,BF)],pin,frames=34,grow=grow,mass=.32,bend=.28,tension=12); D=push_out(D,BV,BF,.004); D=smooth(D,tris(c.F),1,.35); P=Piece(); tone=np.full((len(D),3),[.5,.5,0.]); kn=np.exp(-((y-L['knee']-.02)/.07)**2)*(c.V0[:,2]>.02); tone[:,0]=.5+.34*kn+.22*np.exp(-((y-L['hip']+.10)/.10)**2)*(c.V0[:,2]>0); sm=np.exp(-((c.N[:,2])/.10)**2)*(y<L['hip']+.02); tone[:,1]=.5-.05*(sm>.8); P.add(D,c.F,c.W,0,tone)
    # a waistband
    a=np.linspace(0,2*np.pi,96,endpoint=False); q0=D[abs(y-L['waist']-.004)<.018]; cz=(q0[:,2].min()+q0[:,2].max())/2; th=np.arctan2(q0[:,0],q0[:,2]-cz); rr=np.hypot(q0[:,0],q0[:,2]-cz); Rr=np.array([np.max(np.where(abs((th-x+np.pi)%(2*np.pi)-np.pi)<.12,rr,0)) for x in a]); prof=[(-.006,-.020),(.0015,-.0195),(.0028,-.016),(.003,.006),(.002,.010),(-.003,.0105),(-.006,.004)]; Vb=np.concatenate([np.stack([np.sin(a)*(Rr+h),L['waist']-.004+u-.006*np.cos(a),np.cos(a)*(Rr+h)+cz],1) for h,u in prof]); q=np.array([[k*96+i,k*96+(i+1)%96,(k+1)*96+(i+1)%96,(k+1)*96+i] for k in range(6) for i in range(96)]); q=q[:,::-1] if (normals(Vb,tris(q))*(Vb-[0,L['waist'],cz])).sum(1).mean()<0 else q; Wr=np.zeros((len(Vb),66)); Wr[:,0]=.45; Wr[:,1]=.55; P.add(Vb,q,Wr,0); P.band=(Vb,q)
    P.body=(np.concatenate([D,P.band[0]]),np.concatenate([c.F,P.band[1]+len(D)])); P.save(name,B,[(BV,BF)]); return P
def belt(B,L,over,name='belt',y0=None,w=.036,out=.0025,slot=0):
    """a strap round whatever he wears at the waist, with a square buckle and a tongue through it"""
    y0=y0 or L['waist']-.004; V=np.concatenate([o[2] if len(o)>2 else o[0] for o in over]); m=(abs(V[:,1]-y0)<.028)&(abs(V[:,0])<.24); a=np.linspace(0,2*np.pi,120,endpoint=False); Q=V[m]; cz=(Q[:,2].min()+Q[:,2].max())/2; th=np.arctan2(Q[:,0],Q[:,2]-cz); rr=np.hypot(Q[:,0],Q[:,2]-cz); R=np.array([np.max(np.where(abs((th-x+np.pi)%(2*np.pi)-np.pi)<.09,rr,0)) for x in a]); from scipy.ndimage import gaussian_filter1d as gf; R=gf(R,3,mode='wrap')+out; tilt=.006*np.cos(a)
    prof=[(-.004,-.5),(.0,-.5),(.0028,-.44),(.0034,-.36),(.0034,.36),(.0028,.44),(.0,.5),(-.004,.5)]; Vb=np.concatenate([np.stack([np.sin(a)*(R+h),y0+u*w-tilt,np.cos(a)*(R+h)+cz],1) for h,u in prof]); q=np.array([[k*120+i,k*120+(i+1)%120,(k+1)*120+(i+1)%120,(k+1)*120+i] for k in range(len(prof)-1) for i in range(120)]); P=Piece(); Wr=np.zeros((1,66)); Wr[0,0]=.45; Wr[0,1]=.55; WW=lambda n:np.repeat(Wr,n,0); T=tris(q); q=q[:,::-1] if (normals(Vb,T)*(Vb-[0,y0,cz])).sum(1).mean()<0 else q; tone=np.full((len(Vb),3),[.5,.5,0.]); tone[240:360,0]=.8; tone[480:600,0]=.8; P.add(Vb,q,WW(len(Vb)),slot,tone)
    zf=R[0]+cz; yb=y0-.006
    # the loose end, tucked past the buckle and hanging a little
    X=np.array([[.030+.012*k,yb-.0008*k**1.7,np.interp(.030+.012*k,np.sin(a[:20])*R[:20],np.cos(a[:20])*R[:20])+cz+.0055+.0008*k] for k in range(8)]); Vt=[]; 
    for h,u in ((.0,-.5),(.0022,-.46),(.0028,0),(.0022,.46),(0,.5)): Vt.append(X+np.array([0,1,0])*u*w*.94+np.array([.15,0,1])*h)
    Vt=np.concatenate(Vt); q=np.array([[k*8+i,k*8+i+1,(k+1)*8+i+1,(k+1)*8+i] for k in range(4) for i in range(7)]); q=q[:,::-1] if normals(Vt,tris(q))[:,2].mean()<0 else q; P.add(Vt,q,WW(len(Vt)),slot)
    bz=zf+.0075; hw,hh=.021,.0255; c=[(-hw,-hh),(hw,-hh),(hw,hh),(-hw,hh)]; pts=[]
    for k in range(4):
        p0,p1=np.array(c[k]),np.array(c[(k+1)%4]); d=(p1-p0)/np.linalg.norm(p1-p0); 
        for u in np.linspace(.006,np.linalg.norm(p1-p0)-.006,5): pts.append([*(p0+d*u),0])
    pts=np.array(pts); ptsn=np.concatenate([pts,pts[:1]]); bv,bf=tube(ptsn+[0,yb,bz],.0030,8,False); P.add(bv,bf,WW(len(bv)),slot+1); bv,bf=tube([[-hw,yb,bz+.001],[-.004,yb+.001,bz+.0045],[hw+.003,yb,bz+.002]],[.0024,.0024,.0014],8); P.add(bv,bf,WW(len(bv)),slot+1); P.save(name,B,[o[:2] for o in over]); return P
if __name__=='__main__':
    B=Body(); L=landmarks(B); w=sys.argv[1:] or ['all']; print(L)
    if 'shirt' in w: shirt(B,L)
    if 'trousers' in w: 
        t=trousers(B,L)
    if 'tucked' in w: t=trousers(B,L,'trousers-tucked',tuck=.335); belt(B,L,[t.body])
