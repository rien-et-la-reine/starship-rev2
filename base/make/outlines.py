# SPDX-License-Identifier: CC-BY-SA-4.0
# Reads the board outlines, puck and thumb screw positions from starship.kicad_pcb. The right half is mirrored onto the left one.
# KiCad's python, from the repo folder: outlines.py <output folder>
import pcbnew,json,sys,numpy as np,boards
import os
HERE=os.path.dirname(os.path.abspath(__file__));S=sys.argv[1];mm=pcbnew.ToMM;src="starship.kicad_pcb";b=boards.load(src);ps=pcbnew.SHAPE_POLY_SET();b.GetBoardPolygonOutlines(ps,False)
TR=dict(main=(419.631,-.3565),thumb=(420.981,-.601));P=lambda o:np.array([(mm(o.CPoint(k).x),-mm(o.CPoint(k).y)) for k in range(o.PointCount())]);ar=lambda q:sum(a[0]*c[1]-c[0]*a[1] for a,c in zip(q,np.roll(q,-1,0)))/2
F={f.GetReference():f for f in b.GetFootprints()};pos=lambda r:np.array([[mm(F[r].GetPosition().x),-mm(F[r].GetPosition().y)]]);old=json.load(open(HERE+"/start/geo.json"))
for side in"LR":
    mir=(lambda q,g:np.c_[TR[g][0]-q[:,0],q[:,1]+TR[g][1]]) if side=="R" else (lambda q,g:q)
    G={k:old[k] for k in("Rm","tm","Rt","tt")};box={}
    for i in range(ps.OutlineCount()):
        bb=ps.Outline(i).BBox();l,w=mm(bb.GetLeft()),mm(bb.GetWidth())
        if (l<210)!=(side=="L"):continue
        g="main" if w>100 else "thumb";bb.Inflate(pcbnew.FromMM(3));box[g]=bb;q=mir(P(ps.Outline(i)),g);s=np.sign(ar(np.array(old[g])));G[g]=(q if ar(q)*s>0 else q[::-1]).tolist()
        if g=="thumb":
            G["thumb_holes"]=[]
            for h in range(ps.HoleCount(i)):q=mir(P(ps.Hole(i,h)),g);s=np.sign(ar(np.array(old["thumb_holes"][0])));G["thumb_holes"].append((q if ar(q)*s>0 else q[::-1]).tolist())
    a=dict(L=("H206",("H303","H304","H305","H306")),R=("H406",("H501","H504","H505","H506")))[side]
    G["puck"]=mir(pos(a[0]),"main")[0].tolist();G["thumb_screws"]=[mir(pos(h),"thumb")[0].tolist() for h in a[1]];os.makedirs(f"{S}/{side}/m",exist_ok=True);json.dump(G,open(f"{S}/{side}/m/geo0.json","w"));print(side,"puck",np.round(G["puck"],2),"screws",np.round(G["thumb_screws"],1).tolist())
