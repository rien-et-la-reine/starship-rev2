# SPDX-License-Identifier: CC-BY-SA-4.0
# Reads KiCad's .glb exports in board millimetres. Files from the right half are mirrored onto the left one.
import os,json,struct,numpy as np
def read(p):
    d=open(p,'rb').read();n=struct.unpack('<I',d[12:16])[0];g=json.loads(d[20:20+n]);B=d[28+n:]
    def acc(i):
        a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];o=v.get('byteOffset',0)+a.get('byteOffset',0)
        t={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']];k={'SCALAR':1,'VEC3':3,'VEC2':2,'VEC4':4}[a['type']]
        return np.frombuffer(B,t,a['count']*k,o).reshape(-1,k)
    out=[]
    def walk(i,M,path):
        nd=g['nodes'][i];L=np.eye(4)
        if 'matrix' in nd:L=np.array(nd['matrix']).reshape(4,4).T
        else:
            x,y,z,w=nd.get('rotation',[0,0,0,1]);R=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
            L[:3,:3]=R*np.array(nd.get('scale',[1,1,1]));L[:3,3]=nd.get('translation',[0,0,0])
        M=M@L;path=path+[nd.get('name','')]
        if 'mesh' in nd:
            for pr in g['meshes'][nd['mesh']]['primitives']:
                v=acc(pr['attributes']['POSITION'])@M[:3,:3].T+M[:3,3]
                # Y-up metres -> board frame mm
                v=np.c_[v[:,0],-v[:,2],v[:,1]]*1000
                f=acc(pr['indices']).reshape(-1,3).astype(int);m=g['materials'][pr['material']] if 'material' in pr else {}
                out.append((path,v,f,m))
        for c in nd.get('children',[]):walk(c,M,path)
    for r in g['scenes'][g.get('scene',0)]['nodes']:walk(r,np.eye(4),[])
    return out
MIRROR=dict(main=(419.631,-.3565),thumb=(420.981,-.601))
def load(p):
    q=read(p)
    if os.path.basename(os.path.dirname(os.path.dirname(os.path.abspath(p))))!="R":return q
    sx,dy=MIRROR[os.path.basename(p).split("_")[0]];return [(a,np.c_[sx-v[:,0],v[:,1]+dy,v[:,2]],f[:,::-1],m) for a,v,f,m in q]
