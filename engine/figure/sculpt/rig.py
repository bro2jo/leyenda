"""The figure's bones: MakeHuman's 163 folded into the 66 a pose needs. Each vertex keeps its four strongest."""
import re,numpy as np
from human import BM,BA,joints
SIDE=['clavicle','shoulder01','upperarm01','upperarm02','lowerarm01','lowerarm02','wrist']+[f'finger{a}-{b}' for a in range(1,6) for b in (1,2,3)]+['upperleg01','upperleg02','lowerleg01','lowerleg02','foot','toe']
BONES=['root','spine05','spine04','spine03','spine02','spine01','neck01','neck02','neck03','head']+[f'{b}.{s}' for s in 'LR' for b in SIDE]
_par={b['name']:b['parent'] for b in BM['bones']}
def fold(n):
    if n.startswith('breast'): return 'spine02'
    if n.startswith('toe'): return 'toe'+n[-2:]
    if n.startswith('pelvis'): return 'root'
    while n not in BONES: n=_par[n]
    return n
MAP=np.array([BONES.index(fold(b['name'])) for b in BM['bones']])
def weights():
    W=np.zeros((len(BA['regions']),len(BONES)),np.float32); o=BA['wOff'].astype(int)
    v=np.repeat(np.arange(len(o)-1),np.diff(o)); np.add.at(W,(v,MAP[BA['wBone']]),BA['wVal']); return W/np.maximum(W.sum(1,keepdims=True),1e-6)
def rig(V):
    J=joints(V); out=[]
    for b in BONES:
        if b.startswith('toe'):
            s=b[-1]; h=(J[f'toe1-1.{s}'][0]+J[f'toe5-1.{s}'][0])/2; t=(J[f'toe1-2.{s}'][1]+J[f'toe3-3.{s}'][1])/2; p=f'foot.{s}'
        else: h,t,p=J[b]
        while p is not None and p not in BONES: p=_par[p]
        out.append([b,BONES.index(p) if p else -1,[round(float(x),5) for x in h],[round(float(x),5) for x in t]])
    return out
