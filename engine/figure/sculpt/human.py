"""The human base: MakeHuman's CC0 body, shaped by its targets. Units: metres, y up, z forward (his face), x to his left."""
import numpy as np
from mhp import load
BM,BA=load('base.pack'); TM,TA=load('targets.pack')
def _raw(k): return TA[k+'lo'].astype(np.int64)|(TA[k+'hi'].astype(np.int64)<<8)
_r=[_raw(k) for k in 'xyz']
def target(name):
    """The pack stores each axis as running 16-bit deltas inside a target."""
    o,n,s=TM['targets'][name]
    d=np.stack([(np.cumsum(r[o:o+n])&65535).astype(np.uint16).astype(np.int16) for r in _r],1).astype(np.float32)*s
    return np.cumsum(TA['idx'][o:o+n].astype(np.int64)),d   # indices are steps too
def add(V,name,w):
    i,d=target(name); V[i]+=d*w
F=BA['faceVerts'].reshape(-1,4).astype(np.int64); FUV=BA['faceUVs'].reshape(-1,4).astype(np.int64); UV=BA['uvs'].reshape(-1,2)
REG=BA['regions']
NB=13380
def macro(V,g='male',age=0.1,muscle=.6,weight=.4,race='caucasian',height=0.,prop=0.):
    ages={'young':1-age,'old':age}
    mus={'averagemuscle':1-abs(muscle-.5)*2,'maxmuscle':max(0,muscle*2-1),'minmuscle':max(0,1-muscle*2)}
    wei={'averageweight':1-abs(weight-.5)*2,'maxweight':max(0,weight*2-1),'minweight':max(0,1-weight*2)}
    for a,wa in ages.items():
        if wa>0: add(V,f'macrodetails/{race}-{g}-{a}',wa)
        for m,wm in mus.items():
            for w,ww in wei.items():
                k=wa*wm*ww
                if k<=0: continue
                add(V,f'macrodetails/universal-{g}-{a}-{m}-{w}',k)
                if height: add(V,f'macrodetails/height/{g}-{a}-{m}-{w}-{"max" if height>0 else "min"}height',k*abs(height))
                if prop: add(V,f'macrodetails/proportions/{g}-{a}-{m}-{w}-{"ideal" if prop>0 else "uncommon"}proportions',k*abs(prop))
                if g=='female':
                    n=f'breast/female-{a}-{m}-{w}-averagecup-averagefirmness'
                    if n in TM['targets']: add(V,n,k)
def both(V,n,w):
    add(V,n.replace('/','/l-',1),w); add(V,n.replace('/','/r-',1),w)
def build(spec):
    V=BA['positions'].reshape(-1,3).astype(np.float32).copy()
    macro(V,**spec['macro'])
    for n,w in spec.get('t',{}).items():
        if n.endswith('*'): both(V,n[:-1],w)
        else: add(V,n,w)
    return V*.1
def joints(V):
    J={k:V[v].mean(0) for k,v in BM['joints'].items()}
    return {b['name']:(J[b['head']],J[b['tail']],b['parent']) for b in BM['bones']}
def ground(V): V[:,1]-=V[:NB,1].min(); return V
