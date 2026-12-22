import json,struct,gzip,numpy as np
import os
A=os.environ.get('MH_ASSETS',os.path.join(os.path.dirname(os.path.abspath(__file__)),'assets'))+'/'  # ara3d-data's assets (../README.md)
T={'Float32Array':'<f4','Uint32Array':'<u4','Uint16Array':'<u2','Int16Array':'<i2','Uint8Array':'u1','Int32Array':'<i4','Int8Array':'i1'}
def load(f):
    b=gzip.open(A+f).read(); n=struct.unpack('<I',b[4:8])[0]
    h=json.loads(b[8:8+n]); base=8+n
    out={}
    for a in h['arrays']:
        dt=np.dtype(T[a['type']]); o=base+a['offset']
        out[a['name']]=np.frombuffer(b,dt,a['length'],o)
    return h['meta'],out
