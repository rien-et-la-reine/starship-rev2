# SPDX-License-Identifier: CC-BY-SA-4.0
# Where the hinge seats, where it must not, and the swing in between. FreeCAD's python: hinge.py <half> m s0 s57 s180 x20 o90
# s = seated (teeth in), o = loosened and slid 1.6 mm, l = seated but forced round 3 degrees, x = seated at an angle that must not lock. Angles are folds: 0 flat, 40 normal, 180 stowed
import sys,json,time
sys.path.append("C:/Program Files/FreeCAD 1.0/bin")
import FreeCAD as A,Part,numpy as np
S=sys.argv[1]+"/"+sys.argv[2]+"/";J=json.load(open(S+"joint.json"));ax=A.Vector(*J["axis"]);dv=A.Vector(*J["d"]);R=lambda n:Part.read(S+n+".brep")
um,nm,ut,nt=[np.array(J[k]) for k in("um","nm","ut","nt")];sgn=1 if np.cross(np.array(J["d"]),ut)@nt<0 else -1;t0=time.time()
Wm,Wt=R("main_tray"),R("thumb_tray");cyl=lambda r:Part.makeCylinder(r,80,ax-dv*40,dv)
Mz,Tz=Wm.common(cyl(12.5)),Wt.common(cyl(12.5));words=sys.argv[3:];far=any(w[0] in"so" for w in words)
if far:Mr,Tr=Wm.cut(cyl(7.5)),Wt.cut(cyl(7.5));O={k:R(k) for k in("main_pcb","puck","leg","leg_flat","thumb_pcb")}
for w in words:
    m,a=w[0],float(w[1:])-40;out=[];L=["leg_flat"] if a<-20 else ["leg","leg_flat"] if a>100 else ["leg"]
    def mv(t):
        q=t.copy();q.rotate(ax,dv,sgn*(a+(3 if m=="l" else 0)));q.translate(dv*(-1.6 if m=="o" else 0));return q
    P=[("hinge",Tz,Mz)]
    if m in"so":P+=[("thumb tray/main tray",Tr,Mr)]+[("thumb tray/"+k,Tr,O[k]) for k in["main_pcb","puck"]+L]+[("thumb board/main tray",O["thumb_pcb"],Mr)]+[("thumb board/"+k,O["thumb_pcb"],O[k]) for k in["main_pcb","puck"]+L]
    for n,t,x in P:
        q=mv(t)
        if q.BoundBox.intersect(x.BoundBox):
            v=q.common(x).Volume
            if v>.02:out.append(f"{n} {v:.1f}")
    print({"s":"seated","o":"loose ","l":"forced 3 deg","x":"no seat here"}[m],f"{a+40:4.0f} fold:",", ".join(out) or "clear",f"({time.time()-t0:.0f}s)",flush=True)
