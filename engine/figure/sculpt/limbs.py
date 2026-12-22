"""The skin below the collar that ever shows: forearms and hands, feet. And what goes on the feet."""
from basics import *
from PIL import Image; from scipy.ndimage import gaussian_filter
from mhp import A as MH
def skin_sheet(B,name,tex,sel,n=1024,female=False):
    """only the texels these limbs use; the rest of the sheet is blank"""
    im=np.asarray(Image.open(MH+'textures/'+tex).convert('RGB').resize((n,n),Image.LANCZOS),np.float32)/255; U=UV[FUV[sel]]; fs=B.F[sel]; ids=fs.ravel(); uv=U.reshape(-1,2); T=tris(np.arange(len(ids)).reshape(-1,4)); px=np.stack([uv[:,0],1-uv[:,1]],1)*(n-1); X,hit=raster(px.astype(np.float64),B.V[ids].astype(np.float64),T.astype(np.int64),n); hit=hit>0
    g=(im*[.3,.59,.11]).sum(-1,keepdims=True); C=g+(im-g)*(.85 if not female else .9); C=C**(1.18 if not female else 1.02)*(np.array([.86,.74,.65]) if not female else np.array([.98,.86,.80])); k=fbm(X,60,3,4)-.5; C*=1+k[...,None]*np.array([.10,.17,.17])
    J=B.J
    for s in 'LR':
        for f in range(1,6):
            for q,rr,a in ((1,.010,.8),(2,.0075,.9),(3,.0055,.6)):
                p=J[f'finger{f}-{q}.{s}'][0]; d=np.exp(-((X-p)**2).sum(-1)/rr**2)*a; C*=1-d[...,None]*np.array([.03,.15,.15])
    out=C.copy(); kk=hit.astype(np.float32); 
    for sg in (2,5): w=gaussian_filter(kk,sg); b=np.stack([gaussian_filter(out[...,c]*kk,sg) for c in range(3)],-1)/np.maximum(w,1e-4)[...,None]; m=(~hit)&(w>1e-3); out[m]=b[m]; kk=np.where(m,1,kk); hit=hit|m
    out[~hit]=np.median(C[hit],0); Image.fromarray((out.clip(0,1)*255+.5).astype(np.uint8)[::-1]).save(f'{OUT}/{name}.webp',quality=84,method=6)
def limb(B,name,keep,others):
    ids,f=compact(B.F[keep]); Sm,f2=catmull(f,len(ids)); u2=sub_uv(UV[FUV[keep]]); V=Sm@B.V[ids].astype(float); W=np.asarray(Sm@B.W[ids]); vi,uv,f3=weld_uv(f2,u2); N=normals(V,tris(f2))[vi]; T=tris(f3); E=B.ease(V,W); ao=occlusion((E,tris(f2)),others,.06); si,sw=top4(W[vi]); m,a=pack_mesh(V[vi],T,N,uv,si,sw,ao=(.35+.65*ao[vi])); save(name,m,a)
def limbs(B,L,name='darrow',tex='skin_middleage_caucasian_male_bare.jpg',female=False):
    fc=B.V[B.F].mean(1); r=B.reg[B.F]; t=arm_t(B,fc); arm=((r.min(1)>=4)&(r.max(1)<=6)&((t>.80)|(r.max(1)==6))); foot=(r.min(1)>=8)&(fc[:,1]<L['knee']-.03); skin_sheet(B,name+'-limbs',tex,arm|foot,female=female); limb(B,name+'-hands',arm,[]); limb(B,name+'-feet',foot,[])
def last(B,L,sd,grow=.0055,box=.010,vox=.0042,top=.30,smoothit=26):
    """a shoemaker's last: the foot closed over, its toes gone, the arch filled; the shaft goes up the shin"""
    o=1 if sd=='L' else -1; fc=B.V[B.F].mean(1); r=B.reg[B.F]; keep=(r.min(1)>=8)&(fc[:,0]*o>0)&(fc[:,1]<L['ankle']+top+.05); ids,f=compact(B.F[keep]); V=B.V[ids].astype(float); N=normals(V,tris(f)); V=V+N*grow
    # close the shaft's open top so the remesher sees a solid
    lp=loops(f)[0]; c=len(V); V=np.r_[V,[V[lp].mean(0)]]; f=np.r_[f,[[lp[i],lp[(i+1)%len(lp)],c,c] for i in range(len(lp))]]
    toe=[]; J=B.J  # fill between the toes and square the box
    a,b=J['toe1-1.'+sd][0],J['toe5-1.'+sd][0]; e1,e5=J['toe1-2.'+sd][1],J['toe5-3.'+sd][1]; bl.reset(); ob=bl.mesh('b',V,f)
    for u in np.linspace(0,1,7):
        p=a*(1-u)+b*u; q=e1*(1-u)+e5*u+np.array([0,0,.006*np.sin(np.pi*u)]); tv,tf=tube(np.linspace(p-[0,0,.02],q+[0,0,.002],8)+[0,.004,0],np.linspace(.020,.0145+.003*(1-u),8),12); k=bl.mesh('t',tv,tf); toe.append(k)
    bpy.ops.object.select_all(action='DESELECT'); [x.select_set(True) for x in toe+[ob]]; bpy.context.view_layer.objects.active=ob; bpy.ops.object.join(); m=ob.modifiers.new('r','REMESH'); m.mode='VOXEL'; m.voxel_size=vox; bpy.context.view_layer.update(); d=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); n=len(d.vertices); P=np.zeros(n*3,np.float32); d.vertices.foreach_get('co',P); P=P.reshape(-1,3); P=np.stack([P[:,0],P[:,2],-P[:,1]],1).astype(float); Fq=np.array([list(p.vertices) if len(p.vertices)==4 else [*p.vertices,p.vertices[-1]] for p in d.polygons])
    T=tris(Fq); lab=sp.csgraph.connected_components(sp.csr_matrix((np.ones(len(T)*3),(T.ravel(),np.roll(T,-1,1).ravel())),(n,n)),directed=False)[1]; big=np.argmax(np.bincount(lab)); kf=lab[Fq[:,0]]==big; ids,Fq=compact(Fq[kf]); P=P[ids]; T=tris(Fq)
    P=smooth(P,T,smoothit,.5,mask=ss(L['ankle']+.10,L['ankle']+.02,P[:,1])*.9+.35); return P,Fq
def boots(B,L,name='boots-worn',height=.265,cuff=True,slouch=1.0,low=False,riding=False,color=0):
    Pc=Piece(); 
    for sd in 'LR':
        o=1 if sd=='L' else -1; P,Fq=last(B,L,sd,grow=.0070 if not low else .0045,top=max(height,.05)); an=B.J['foot.'+sd][0]; top=L['ankle']+height if not low else L['ankle']+.005
        if low: cut=top-.012*np.cos(np.arctan2(P[:,0]-an[0],P[:,2]-an[2]-.03))-.02*ss(.02,.07,P[:,2]-an[2])
        else: cut=np.full(len(P),top)
        c=P[Fq][:,:,1].mean(1)<cut[Fq].mean(1); ids,f=compact(Fq[c]); V=P[ids]; y=V[:,1]; cx,cz=an[0],an[2]; T=tris(f)
        # the edge made level, then the shaft eased off the leg
        edge=np.unique(np.concatenate([np.array(l) for l in loops(f)[:1]])); V[edge,1]=np.minimum(cut[ids][edge],V[edge,1]+.004) if low else top; N=normals(V,T); sh=ss(L['ankle']+.02,L['ankle']+.13,y); V+=N*(sh*(.007 if not riding else .002))[:,None]
        a=np.arctan2(V[:,0]-cx,V[:,2]-cz)
        if not low: # creases: deep where the ankle bends, slack rings up the shaft
            z=y-L['ankle']; k=(.0040*np.sin((z*95+.9*np.cos(a)+.8*np.sin(a*2+o)))*np.exp(-((z-.035)/.045)**2)*(.6+.6*np.cos(a))+slouch*.0026*np.sin(z*62+1.3*np.cos(a-o*.6)+1.1*np.sin(a*2+1))*ss(.05,.10,z)*ss(height-.01,height-.05,z)); V+=N*(k*(1 if not riding else .45))[:,None]
        fl=V[:,2]-an[2]; vamp=np.exp(-((fl-.105)/.022)**2)*ss(.018,.05,y); V+=N*(vamp*.0018*np.sin(fl*520+V[:,0]*40))[:,None]
        # the sole: the bottom flattened, the welt standing out round it, a stacked heel
        V[:,1]=np.maximum(V[:,1],.0135); tone=np.full((len(V),3),[.5,.5,0.]); tone[:,0]=.5+.32*ss(.055,.02,V[:,1])*ss(.02,.12,fl)+.28*vamp-.12*ss(.03,.015,V[:,1]); W=weight_from(V,B,B.V[:NB],4); smw=ss(L['ankle']+.0,L['ankle']+.07,V[:,1]); Pc.add(V,f,W,color,tone)
        low_=V[(V[:,1]<.030)]; pc=low_[:,[0,2]].mean(0); th=np.linspace(0,2*np.pi,96,endpoint=False); d=low_[:,[0,2]]-pc; sup=np.array([ (d@[np.sin(x),np.cos(x)]).max() for x in th]); # the outline by its support, back to a curve
        ds=np.gradient(np.r_[sup[-2:],sup,sup[:2]],th[1])[2:-2]; out=np.stack([pc[0]+sup*np.sin(th)+ds*np.cos(th),pc[1]+sup*np.cos(th)-ds*np.sin(th)],1); from scipy.ndimage import gaussian_filter1d as gf; out=gf(out,1.5,axis=0,mode='wrap'); cc=out.mean(0); dr=(out-cc)/np.linalg.norm(out-cc,axis=1,keepdims=True); w=.0045 if not low else .002; wa=ss(-.005,.03,out[:,1]-an[2])*ss(.085,.05,out[:,1]-an[2]); inn=.007*wa*np.where((out[:,0]-cc[0])*o<0,1,.25)
        prof=[(-.03,.0175),(.0-w*.2,.0172),(w,.0165),(w+.0008,.0145),(w+.0006,.0105),(w-.0003,.0090),(-.002,.0088),(-.04,.0088)] if not low else [(-.03,.013),(w,.0125),(w+.0005,.010),(w,.0040),(-.002,.003),(-.04,.003)]; Vs=np.concatenate([np.c_[(out-dr*inn[:,None]+dr*h)[:,0],np.full(96,yy),(out-dr*inn[:,None]+dr*h)[:,1]] for h,yy in prof]); tl=ss(.10,.17,Vs[:,2]-an[2]); Vs[:,1]+=tl*.004; q=np.array([[k*96+i,k*96+(i+1)%96,(k+1)*96+(i+1)%96,(k+1)*96+i] for k in range(len(prof)-1) for i in range(96)]); ok=lambda V,q,c0:q[:,::-1] if (normals(V,tris(q))*(V-c0)).sum(1).mean()<0 else q; q=ok(Vs,q,Vs.mean(0)); Wf=np.zeros((len(Vs),66)); tz=ss(B.J['toe1-1.'+sd][0][2]-.012,B.J['toe1-1.'+sd][0][2]+.012,Vs[:,2]); Wf[:,BONES.index('toe.'+sd)]=tz; Wf[:,BONES.index('foot.'+sd)]=1-tz; Pc.add(Vs,q,Wf,3)
        if not low:
            hb=out[out[:,1]<an[2]+.012]; 
            ho=out.copy(); lim=an[2]+.010; ho[:,1]=np.minimum(ho[:,1],lim); prof=[(.0035,.0135),(.0040,.0115),(.0032,.0060),(.0036,.0),(-.03,.0)]; hc=np.array([ho[:,0].mean(),(ho[:,1].min()+lim)/2]); hd=(ho-hc)/np.maximum(np.linalg.norm(ho-hc,axis=1,keepdims=True),1e-6); Vh=np.concatenate([np.c_[(ho+hd*h)[:,0],np.full(96,yy),np.minimum((ho+hd*h)[:,1],lim+.002)] for h,yy in prof]); q=np.array([[k*96+i,k*96+(i+1)%96,(k+1)*96+(i+1)%96,(k+1)*96+i] for k in range(len(prof)-1) for i in range(96)]); q=ok(Vh,q,Vh.mean(0)); Wh=np.zeros((len(Vh),66)); Wh[:,BONES.index('foot.'+sd)]=1; Pc.add(Vh,q,Wh,3)
            # the top: folded down in a cuff, or a plain bound edge
            r=loops(f)[0]; R=resample(V[r],72); ce=R.mean(0); d=R-ce; d[:,1]=0; d/=np.linalg.norm(d,axis=1,keepdims=True); aa=np.arctan2(d[:,0],d[:,2]); R[:,1]=top; wob=lambda k:(.0018*np.sin(aa*3+k)+.0013*np.sin(aa*5+2*k))
            pr=[(-.004,-.010),(-.003,.004),(.001,.0075),(.0060,.0060),(.0085,-.004),(.0092,-.022),(.0100,-.038),(.0088,-.041),(.004,-.040)] if cuff else [(-.004,-.012),(-.0035,.003),(-.001,.0052),(.0022,.0045),(.0030,.001),(.0026,-.006),(.0004,-.0075)]
            Vc=np.concatenate([R+d*(h+wob(k*.3)*(1 if cuff else .3))[:,None]+np.array([0,1,0])*(yy+(.004*np.sin(aa*2+o) if cuff else 0)*(yy<-.02))[...,None] if not np.isscalar(yy) else R+d*(h+wob(k*.3)*(1 if cuff else .3))[:,None]+np.outer(yy+(.004*np.sin(aa*2+o)*(yy<-.02) if cuff else np.zeros(72)),[0,1,0]) for k,(h,yy) in enumerate(pr)]); q=np.array([[k*72+i,k*72+(i+1)%72,(k+1)*72+(i+1)%72,(k+1)*72+i] for k in range(len(pr)-1) for i in range(72)]); mid=Vc[4*72:6*72]; nn=normals(Vc,tris(q))[4*72:6*72]; q=q[:,::-1] if (nn*np.tile(d,(2,1))).sum(1).mean()<0 else q; t2=np.full((len(Vc),3),[.5,.5,0.]); t2[:,0]=.62; Pc.add(Vc,q,weight_from(Vc,B,B.V[:NB],4),1,t2)
            # a strap over the instep with its buckle, for the worn pair; a pull at the back for the riding boot
    BV=B.V[:NB]; Pc.save(name,B,[],eased=False,dist=.10); return Pc
if __name__=='__main__':
    B=Body(); L=landmarks(B); w=sys.argv[1:]
    if 'limbs' in w: limbs(B,L)
    if 'worn' in w: boots(B,L)
    if 'shoes' in w: boots(B,L,'boots-shoes',low=True)
    if 'riding' in w: boots(B,L,'boots-riding',height=.325,cuff=False,riding=True)
