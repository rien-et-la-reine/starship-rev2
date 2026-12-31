# SPDX-License-Identifier: CC-BY-SA-4.0
# Room around the M2 screw heads, beside the switches and under fully pressed keycaps. KiCad's python, from the repo folder: heads.py
import sys,os,json,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from glb import load
def dense(t,s=.12):
    n=np.clip(np.ceil(np.linalg.norm(t-np.roll(t,1,1),axis=2).max(1)/s),1,200).astype(int); o=[]
    for k in np.unique(n):
        i,j=np.meshgrid(range(k+1),range(k+1)); w=i+j<=k; i,j=i[w]/k,j[w]/k; x=t[n==k]; o.append((x[:,None,0]*(1-i-j)[None,:,None]+x[:,None,1]*i[None,:,None]+x[:,None,2]*j[None,:,None]).reshape(-1,3))
    return np.vstack(o)
def near(file,c,r,skip=()):
    o={}
    for p,v,f,m in load(file):
        n=next((x for x in p if x and not x.startswith('=>')),'?').split('=>')[0].strip('/'); t=v[f]; k=(t[:,:,0].min(1)<c[0]+r)&(t[:,:,0].max(1)>c[0]-r)&(t[:,:,1].min(1)<c[1]+r)&(t[:,:,1].max(1)>c[1]-r)
        if k.any(): o.setdefault(n,[]).append(dense(t[k]))
    return {n:np.vstack(a) for n,a in o.items() if n not in skip}
TOP,HR,HH,TRAVEL=1.6,1.9,2.0,3.45
for h in 'LR':
    G=json.load(open(f'base/out/{h}/m/geo.json')); x,y=G['puck']
    for b,base,H in(('main',TOP,[(x+19.05*a,y+19.05*c) for a,c in((1,0),(-1,0),(0,1),(0,-1))]),('thumb',TOP+2.2,[tuple(q) for q in G['thumb_screws']])):
        for c in H:
            P=near(f'base/out/{h}/models/{b}_parts.glb',c,6); r=[]
            for n,v in P.items():
                z=v[(v[:,2]>base+.02)&(v[:,2]<base+HH)]
                if len(z): d=np.hypot(z[:,0]-c[0],z[:,1]-c[1]); r.append((round(float(d.min()),2),n,round(float(z[d.argmin(),2]-base),2)))
            K=near(f'base/out/{h}/models/{b}_plinth.glb',c,6); lo=min((float(v[np.hypot(v[:,0]-c[0],v[:,1]-c[1])<HR][:,2].min()) for v in K.values() if (np.hypot(v[:,0]-c[0],v[:,1]-c[1])<HR).any()),default=None)
            r.sort(); q=r[0] if r else None
            print(h,b,'screw at (%.1f, %.1f):'%c,f'nearest part {q[1]}, {q[0]} mm from the screw centre, so {q[0]-HR:+.2f} mm to a 3.8 mm head (at {q[2]} mm up)' if q else 'nothing beside the head','| keycap above:',f'{lo-base-HH-TRAVEL:+.2f} mm to a 2 mm tall head, fully pressed' if lo else 'none')
