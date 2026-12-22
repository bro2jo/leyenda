"""His head: the sculpt, the painted skin (stubble, scar, weather), eyes' places, and the expressions as shapes."""
import sys,json
from human import *; from people import *; from mesh import *; from rig import *; from paint import *
from PIL import Image; from scipy.ndimage import gaussian_filter,map_coordinates
from mhp import A as MH
UNITS=['eye-left-closure','eye-right-closure','eye-left-slit','eye-right-slit','eye-left-opened-up','eye-right-opened-up','eyebrows-left-down','eyebrows-right-down','eyebrows-left-extern-up','eyebrows-right-extern-up','eyebrows-left-inner-up','eyebrows-right-inner-up','mouth-corner-puller','mouth-open','mouth-parling','mouth-retraction','mouth-upward-retraction','mouth-depression','mouth-compression','mouth-elevation','nose-left-elevation','nose-right-elevation','nose-compression','neck-platysma']
def unit(n):
    D=np.zeros((len(REG),3),np.float32); i,d=target('expression/units/caucasian/'+n); D[i]+=d*.1; return D
def region(V,person):
    """the faces of the head, the neck and the open collar, and no more: what the clothes cover is not made"""
    r=REG[F]; y=V[F][:,:,1].min(1); x=abs(V[F][:,:,0]).max(1); J=joints(V); ny=J['neck01'][0][1]
    return (r<=1).any(1)&(x<.16)|((r==2).all(1)&(y>ny-.175)&(x<.055+np.clip(y-(ny-.14),0,1)*1.8)&(x<.14)&(V[F][:,:,2].mean(1)>.0))|((r==2).all(1)&(y>ny-.07)&(x<.15))
def make(name,spec,tex,female=False,n=2048):
    V=ground(build(spec)); J=joints(V); W=weights(); k=region(V,name); f=F[k]; u=UV[FUV[k]]
    if not female:  # broken once, set a little crooked: the bridge kinks to his left and comes back
        c=(J['eye.L'][0]+J['eye.R'][0])/2; d=V[:NB]-np.array([0,c[1]-.022,0]); g=np.exp(-(d[:,1]/.012)**2-(d[:,0]/.014)**2)*(V[:NB,2]>c[2]); V[:NB,0]+=g*.0028
        d2=np.exp(-((V[:NB,1]-(c[1]-.047))/.010)**2-(V[:NB,0]/.02)**2)*(V[:NB,2]>c[2]); V[:NB,0]-=d2*.0010
    ids,fc=compact(f); Sm,f2=catmull(fc,len(ids)); P=Sm@V[ids]; WW=Sm@W[ids]; u2=sub_uv(u); M=[Sm@unit(x)[ids] for x in UNITS]
    # the atlas: the head's island fills the sheet, the open collar and the inside of the mouth share the strip below it
    cu,cv=u2[...,0].mean(1),u2[...,1].mean(1); isl=np.where((cu>.63)&(cv>.14)&(cv<.86),0,np.where((cv>.4)&(cu<.63)&(cu>.1),1,2)); A2=np.zeros_like(u2); box=[(0,.215,1,.785),(0,0,.60,.21),(.62,0,.38,.21)]; xf=[]
    for k3 in range(3):
        q=u2[isl==k3].reshape(-1,2); lo,hi=q.min(0)-.003,q.max(0)+.003; bx,by,bw,bh=box[k3]; t=(u2[isl==k3]-lo)/(hi-lo); A2[isl==k3]=np.stack([bx+t[...,1]*bw,by+t[...,0]*bh],-1); xf.append((lo,hi))  # turned: u runs across his face
    vi,uvn,f3=weld_uv(f2,A2); T=tris(f3); P=P[vi]; N=normals(Sm@V[ids],tris(f2))[vi]; si,sw=top4(np.asarray(WW)[vi])
    px=uvn*(n-1); X,hit=raster(px.astype(np.float64),np.c_[P,N].astype(np.float64),T.astype(np.int64),n); hit=hit>0
    im=np.asarray(Image.open(MH+'textures/'+tex).convert('RGB'),np.float32)/255; H,Wd=im.shape[:2]
    a=(np.arange(n)+.5)/n; gu,gv=np.meshgrid(a,a); ox=np.zeros((n,n)); oy=np.zeros((n,n))  # gu: atlas x, gv: atlas y
    for (lo,hi),(bx,by,bw,bh) in zip(xf,box):
        w=(gv>=by-.0025)&(gv<by+bh+.0025)&(gu>=bx-.01)&(gu<bx+bw+.01); ox[w]=(lo[0]+(gv-by)/bh*(hi[0]-lo[0]))[w]; oy[w]=(lo[1]+(gu-bx)/bw*(hi[1]-lo[1]))[w]
    co=[(1-oy)*H-.5,ox*Wd-.5]
    C=np.stack([map_coordinates(im[...,c],co,order=3,mode='nearest') for c in range(3)],-1).clip(0,1)
    return dict(V=V,J=J,P=P,N=N,T=T,uv=uvn,si=si,sw=sw,M=[m[vi] for m in M],X=X[...,:3],XN=X[...,3:6],hit=hit,C=C,n=n)
def eyeball(V):
    m,a=load('proxies/eyes_high-poly.pack'); r=a['refs'].reshape(-1,3); w=a['weights'].reshape(-1,3); o=a['offsets'].reshape(-1,3); s=[abs(V[i,x]-V[j,x])/(d*.1)*.1 for x,(i,j,d) in enumerate(m['scale'])]; P=(V[r]*w[...,None]).sum(1)+o*np.array(s); C={}
    for sd,k in (('L',P[:,0]>0),('R',P[:,0]<0)): q=P[k]; lo,hi=q.min(0),q.max(0); er=float(hi[0]-lo[0])/2; C[sd]=[round(float(v),5) for v in ((lo[0]+hi[0])/2,(lo[1]+hi[1])/2,hi[2]-er)]
    return C,round(er,5)
def lum(c): return (c*[.3,.59,.11]).sum(-1)
def paint(h,female=False,beard=True,seed=3):
    X,XN,C,n=h['X'],h['XN'],h['C'].copy(),h['n']; J=h['J']; x,y,z=X[...,0],X[...,1],X[...,2]; ax=abs(x); rng=np.random.default_rng(seed)
    e=(J['eye.L'][0]+J['eye.R'][0])/2; ex=abs(J['eye.L'][0][0]); m=(J['oris05'][0]+J['oris01'][0])/2; h['mouth']=m; Pv=h['P']; f0=(abs(Pv[:,0])<.012)&(Pv[:,2]>e[2]-.035)&(Pv[:,1]>e[1]-.15)&(Pv[:,1]<m[1]-.02); zz=Pv[f0]; chin=zz[np.argmax(zz[:,2]-zz[:,1]*.6)]; h['chin']=chin
    front=z>e[2]-.09
    # colour: weather in it; warm where blood is close (nose, cheeks, ears), cooler round the jaw and the eyes
    g=lum(C)[...,None]; C=g+(C-g)*(.82 if not female else .9); C=C**(1.18 if not female else 1.02)*(np.array([.93,.80,.70]) if not female else np.array([1.02,.90,.83]))/np.array([.93,.80,.72])*(.86 if not female else .95)
    def blob(px,py,pz,r,sx=1): return np.exp(-(((ax-px)/sx)**2+(y-py)**2+(z-pz)**2)/r**2)
    red=blob(0,e[1]-.045,e[2]+.03,.020)*.55+blob(.042,e[1]-.045,e[2]-.005,.026)*(.38 if not female else .75)+(ax>.072)*blob(.085,e[1]-.02,e[2]-.10,.035)*.7
    red*=.75+.5*fbm(X,90,3,5); C=C*(1-red[...,None]*np.array([-.03,.17,.17]))
    eyes=blob(ex,e[1]-.004,e[2]+.01,.019,1.35); C*=1-eyes[...,None]*np.array([.10,.17,.12])*(1 if not female else .6)
    mott=fbm(X,55,4,9)-.5; C*=1+mott[...,None]*np.array([.10,.16,.16]); C*=1+(fbm(X,420,2,21)-.5)[...,None]*.10
    Hh=np.zeros((n,n),np.float32)  # height, metres
    # pores and fine lines
    pores=fbm(X,1500,2,31); cheek=np.clip(1.2-abs(y-(e[1]-.05))/.07,0,1)*front; Hh-=(pores>.62)*(pores-.62)*.0006*(.5+cheek)
    if not female:
        # lines a face earns outdoors: across the brow, beside the eyes, from the nose to the mouth
        by=e[1]+.045; wob=.0022*np.sin(x*55)+.007*(fbm(X,45,2,41)-.5)*2; brk=.25+1.1*ss(.38,.62,fbm(X,34,2,43))
        for k,(dy,w,a) in enumerate([(0,.0011,.00042),(.0105,.0011,.00046),(.021,.001,.00032)]):
            q=np.exp(-((y-by-dy-wob-.10*x*x*8)/w)**2)*ss(.052,.02,ax)*front*brk; Hh-=q*a*.8; C*=1-q[...,None]*np.array([.035,.06,.065])
        for k in range(5):  # crow's feet
            a=np.radians(-28+k*14); dx=ax-(ex+.021); dy=y-(e[1]-.001); al=dx*np.cos(a)+dy*np.sin(a); ac=-dx*np.sin(a)+dy*np.cos(a)+al*al*4*(k-2)*.3
            q=np.exp(-(ac/.00075)**2)*ss(0,.004,al)*ss(.021,.008,al)*(z>e[2]-.075); Hh-=q*.00026; C*=1-q[...,None]*np.array([.05,.09,.09])
        for sx in (-.0062,.0055):  # the two between the brows
            q=np.exp(-((x-sx-.0012*np.sin((y-e[1])*160))/.0011)**2)*ss(e[1]+.006,e[1]+.016,y)*ss(e[1]+.036,e[1]+.024,y)*(z>e[2]); Hh-=q*.0005; C*=1-q[...,None]*np.array([.08,.13,.13])
        # the scar across the bridge
        sy=e[1]-.0165; sl=(y-sy)-.30*(x-.001)-.0008*np.sin(x*500); q=np.exp(-(sl/.00085)**2)*ss(.0165,.012,abs(x-.002))*(z>e[2]+.004); q2=np.exp(-(sl/.0026)**2)*ss(.018,.012,abs(x-.002))*(z>e[2]+.004)
        C=C*(1-q2[...,None]*np.array([.02,.20,.18])); C=C*(1-q[...,None]*np.array([.22,.42,.38])); Hh-=q*.00055; Hh+=(q2-q).clip(0)*.00022
        # a nick through the left brow's tail, old and white
        sl=(x-(ex+.012))-.5*(y-(e[1]+.018)); q=np.exp(-(sl/.0009)**2)*ss(.011,.007,abs(y-(e[1]+.02)))*(z>e[2]-.03); C+=q[...,None]*.10; Hh-=q*.0002
    # the brows' shadow on the skin under them
    bt=np.clip((ax-ex+.0190)/.0475,0,1); byy=e[1]+(.0143+.0047*np.sin(np.minimum(bt*1.15,1.3)*1.75)-.0050*np.maximum(bt-.66,0)/.34 if not female else .0205+.0052*np.sin(np.minimum(bt*1.25,1.3)*1.9)-.0062*np.maximum(bt-.62,0)/.38); bw=(.0062 if not female else .0036)*(1-bt**2.6*.7); q=np.exp(-((y-byy)/bw)**2)*ss(ex-.0225,ex-.0165,ax)*ss(ex+.0300,ex+.021,ax)*(z>e[2]-.05); C*=1-q[...,None]*(np.array([.34,.36,.36]) if not female else np.array([.12,.16,.2]))
    # freckles, a few
    fr=value_noise(X,330,77); fm=(fr>.90)*(fr-.90)*6*np.clip(1.3-abs(y-(e[1]-.03))/.045,0,1)*front; C*=1-fm[...,None]*np.array([.10,.17,.2])*(1 if not female else 1.8)
    lips=np.exp(-(((ax)/.026)**2+((y-m[1])/.0085)**2)**2)*(z>m[2]-.03)
    if not female: C=C*(1-lips[...,None]*np.array([.10,.06,.05])); g=lum(C)[...,None]; C=C+(g-C)*lips[...,None]*.30
    masks={}
    if not female and beard:
        # where a beard grows: below a line from the sideburn to the lip, the lip itself, under the jaw and out on the neck
        ez=e[2]-.095; t=np.clip((z-ez)/(m[2]-.012-ez),0,1); line=(e[1]-.026)*(1-t)+(m[1]+.010)*t-.015*np.sin(np.pi*t)
        cheekb=ss(line+.008,line-.017,y+(fbm(X,55,2,66)-.5)*.014); must=ss(.043,.022,ax+(fbm(X,120,2,63)-.5)*.012)*ss(m[1]+.0005,m[1]+.004,y)*ss(e[1]-.049,e[1]-.053,y)*(z>m[2]-.03)
        behind=ss(ez-.012,ez-.002,z)*np.maximum(ss(e[2]-.085,e[2]-.055,z),ss(m[1]-.03,m[1]-.02,y)); jl=chin[1]-.012+np.clip(e[2]+.012-z,0,1)*.30+(fbm(X,60,2,64)-.5)*.02; neck=ss(jl-.034,jl-.002,y); d=np.maximum(cheekb*neck,must)*behind*(1-np.clip(lips*1.25,0,1)); d*=1-.55*np.exp(-((ax-.017)/.006)**2-((y-m[1]+.010)/.006)**2); un=ss(jl+.012,jl-.006,y); d*=1-un*(1-.75*ss(e[2]-.070,e[2]-.022,z))
        d*=np.clip(.70+.65*fbm(X,70,3,61),0,1); masks['beard']=d
        ey=np.exp(-(((ax-ex)/.024)**2+((y-e[1])/.017)**2)**1.5)*(z>e[2]-.05); g_=lum(C)[...,None]; C=C+(g_*np.array([1.06,.99,.93])-C)*(ey*.42+.08)[...,None]; C*=1-d[...,None]*np.array([.30,.27,.22])  # the shadow under the skin
        # the hairs themselves, one stroke each, on a jittered lattice so they never clump
        tex=np.linalg.norm(np.gradient(X,axis=1),axis=-1); ty=np.linalg.norm(np.gradient(X,axis=0),axis=-1); ii=np.argwhere((d>.08)&h['hit']); area=(tex*ty)[ii[:,0],ii[:,1]]; pr=d[ii[:,0],ii[:,1]]*area; tot=int(21000); sel=ii[rng.choice(len(ii),tot,replace=False,p=pr/pr.sum())]
        lay=np.zeros((n,n),np.float32); gy=np.stack([np.gradient(y,axis=1),np.gradient(y,axis=0)],-1); L=.0021
        for r,c in sel:
            g=gy[r,c]; g=g/(np.linalg.norm(g)+1e-9); an=rng.normal(0,.45); g=np.array([g[0]*np.cos(an)-g[1]*np.sin(an),g[0]*np.sin(an)+g[1]*np.cos(an)])
            s=L*rng.uniform(.5,1.25); K=14
            for q in range(K):
                tt=q/K; cc=c-g[0]*tt*s/max(tex[r,c],1e-6); rr=r-g[1]*tt*s/max(ty[r,c],1e-6); a0=int(rr);b0=int(cc)
                if 0<=a0<n-1 and 0<=b0<n-1:
                    fa,fb=rr-a0,cc-b0; w=.62*(1-tt*.6)
                    for (i,j,ww) in ((0,0,(1-fa)*(1-fb)),(1,0,fa*(1-fb)),(0,1,(1-fa)*fb),(1,1,fa*fb)): lay[a0+i,b0+j]=max(lay[a0+i,b0+j],w*ww*1.35)
        lay=np.minimum(lay,1); C=C*(1-lay[...,None]*.86)+lay[...,None]*np.array([.045,.034,.028])*.8; Hh+=lay*.00016
    # the scalp under the hair, dark, so no parting shows bare skin
    sc=scalp(X,h); C=C*(1-sc[...,None]*(.80 if not female else .55))+sc[...,None]*np.array([.030,.022,.018] if not female else [.13,.075,.04])*.9
    rough=.50+.10*(fbm(X,300,2,51)-.5)-.10*blob(0,e[1]-.04,e[2]+.03,.022)-.05*blob(0,e[1]+.05,e[2],.05)-.16*lips+.10*masks.get('beard',0)
    h['mask']=masks; return C.clip(0,1),Hh,rough
def scalp(X,h):
    """how much hair grows at a point: the hairline as an angle up from the head's middle, all the way round"""
    J=h['J']; e=(J['eye.L'][0]+J['eye.R'][0])/2; c=np.array([0,e[1]+.012,e[2]-.085]); d=X-c; az=np.degrees(np.arctan2(abs(d[...,0]),d[...,2])); el=np.degrees(np.arctan2(d[...,1],np.hypot(d[...,0],d[...,2])))
    line=np.interp(az,[0,18,34,48,60,70,80,88,96,108,120,135,150,180],[35,35,38,31,17,5,-15,-21,8,14,4,-24,-33,-36]); jag=(fbm(X,160,2,71)-.5)*7; return ss(-2.5,3.5,el-line+jag)*(X[...,1]>J['neck03'][0][1]-.02)
def fill(im,hit):
    """bleed the paint past the island's edge so no seam shows"""
    out=im.copy(); k=hit.astype(np.float32); 
    for s in (2,6,18): 
        w=gaussian_filter(k,s); b=np.stack([gaussian_filter(im[...,c]*k,s) for c in range(im.shape[-1])],-1)/np.maximum(w,1e-4)[...,None]; m=(~hit)&(w>1e-3); out[m]=b[m]; k=np.where(m,1,k); im=out; hit=hit|m
    return out
def normal_map(H,X,hit):
    """tangent normals from the height, true to the scale each texel has on him"""
    du=np.linalg.norm(np.gradient(gaussian_filter(X,(2,2,0)),axis=1),axis=-1); dv=np.linalg.norm(np.gradient(gaussian_filter(X,(2,2,0)),axis=0),axis=-1); H=gaussian_filter(H,.6)
    nx=-np.gradient(H,axis=1)/np.maximum(du,2e-5); ny=-np.gradient(H,axis=0)/np.maximum(dv,2e-5); nx[~hit]=0; ny[~hit]=0
    l=1/np.sqrt(1+nx*nx+ny*ny); return np.stack([nx*l,ny*l],-1)
def export(name,spec,tex,female=False,n=2048,q=86):
    h=make(name,spec,tex,female,n); C,H,R=paint(h,female); hit=h['hit']; C=fill(C,hit); C[~hit]=C[~hit]*0+np.median(C[hit],0) if False else C[~hit]; nm=normal_map(H,h['X'],hit)
    Image.fromarray((C*255+.5).astype(np.uint8)).save(f'{OUT}/{name}-skin.webp',quality=q,method=6)
    Image.fromarray((np.dstack([nm*.5+.5,R.clip(0,1)])*255+.5).clip(0,255).astype(np.uint8)).save(f'{OUT}/{name}-relief.webp',quality=q-4,method=6)
    meta,a=pack_mesh(h['P'],h['T'],h['N'],h['uv'],h['si'],h['sw']); shapes={}
    for u,D in zip(UNITS,h['M']):
        i=np.where(np.abs(D).max(1)>8e-5)[0]; s=np.abs(D[i]).max()/32000; a['m_'+u+'_i']=i.astype(np.uint16 if len(D)<65536 else np.uint32); a['m_'+u+'_d']=np.round(D[i]/s).astype(np.int16); shapes[u]=float(s)
    meta['shapes']=shapes; meta['rig']=rig(h['V']); J=h['J']; meta['eyes']={s:[round(float(v),5) for v in J['eye.'+s][0]] for s in 'LR'}; ep=eyeball(h['V']); meta['eyes']=ep[0]; meta['er']=ep[1]; save(name+'-head',meta,a); teeth(name,h); return h
def teeth(name,h):
    """the CC0 teeth and tongue, fitted behind his lips; the lower row moves with the jaw"""
    V=h['V']; Vs=[];Fs=[];Ms=[];mid=[]; n=0; base=None
    for k,f in enumerate(('proxies/teeth_teeth_base.pack','proxies/tongue_tongue01.pack')):
        m,a=load(f); r=a['refs'].reshape(-1,3); w=a['weights'].reshape(-1,3); o=a['offsets'].reshape(-1,3); s=[abs(V[i,x]-V[j,x])/(d*.1)*.1 for x,(i,j,d) in enumerate(m['scale'])] if m.get('scale') else [.1]*3
        fit=lambda X:(X[r]*w[...,None]).sum(1); P=fit(V)+o*np.array(s); q=a['faceVerts'].reshape(-1,4).astype(int); D=fit(unit('mouth-open')); ids,q=compact(q); P=P[ids]; D=D[ids]
        low=P[:,1]<np.median(P[:,1]); D=np.where(low[:,None],D[low].mean(0) if low.any() else 0,0) if k==0 else D; Vs.append(P); Fs.append(q+n); Ms.append(D); mid.append(np.full(len(P),k)); n+=len(P)
    V_=np.concatenate(Vs); D=np.concatenate(Ms); mid=np.concatenate(mid); T=tris(np.concatenate(Fs)); W=np.zeros((len(V_),66)); W[:,BONES.index('head')]=1; si,sw=top4(W); zf=V_[:,2].max(); ao=np.clip(1-(zf-V_[:,2])/.030,.12,1); red=np.zeros(len(V_)); 
    if (mid==0).any():
        t=mid==0; y=V_[t][:,1]; up=y>np.median(y); g=np.zeros(t.sum()); yu=y[up]; yl=y[~up]; g[up]=ss(np.percentile(yu,55),np.percentile(yu,72),yu); g[~up]=ss(np.percentile(yl,45),np.percentile(yl,28),yl); red[t]=g
    red[mid==1]=1; tone=np.stack([red,np.full(len(V_),.5),0*red],1); m,a=pack_mesh(V_,T,None,None,si,sw,ao=ao,col=tone,mid=mid); i=np.where(abs(D).max(1)>8e-5)[0]; s=abs(D[i]).max()/32000; a['m_mouth-open_i']=i.astype(np.uint16); a['m_mouth-open_d']=np.round(D[i]/s).astype(np.int16); m['shapes']={'mouth-open':float(s)}; save(name+'-teeth',m,a)
if __name__=='__main__':
    w=sys.argv[1] if len(sys.argv)>1 else 'darrow'; dr=len(sys.argv)>2  # a second word: a quick draft at half size
    if w=='shaven':  # the same skin without the stubble, at half size: the page blends to it
        h=make('darrow',DARROW,'skin_middleage_caucasian_male_bare.jpg',False,1024); C,H,R=paint(h,False,False); Image.fromarray((fill(C,h['hit']).clip(0,1)*255+.5).astype(np.uint8)).save(f'{OUT}/darrow-shaven.webp',quality=84,method=6)
    elif w=='teeth': teeth('darrow',{'V':ground(build(DARROW))}); teeth('rae',{'V':ground(build(RAE))})
    elif w=='darrow': export('darrow',DARROW,'skin_middleage_caucasian_male_bare.jpg',n=1024 if dr else 2048)
    else: export('rae',RAE,'skin_young_caucasian_female_bare.jpg',True,1024 if dr else 1536)
