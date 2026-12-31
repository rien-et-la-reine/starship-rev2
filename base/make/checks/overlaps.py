# SPDX-License-Identifier: CC-BY-SA-4.0
# Do any two parts overlap at the typing angle? FreeCAD's python: overlaps.py <half>
import sys,itertools
sys.path.append("C:/Program Files/FreeCAD 1.0/bin")
import FreeCAD,Part
D=sys.argv[1]+"/m/";R=lambda n:Part.read(D+n+".brep");S={}
import json,numpy as np
J=json.load(open(D+"joint.json"));a_=J["pos"]["normal"]["turn"]*(1 if np.cross(J["d"],J["ut"])@np.array(J["nt"])<0 else -1);V=lambda p:FreeCAD.Vector(*p)
TH={"thumb_tray","thumb_pcb","nuts_t"}   # these swing with the thumb; everything is drawn at 40 degrees, so turn them to the typing angle
def at(n,o):
    s=S[n]
    if n in TH and o not in TH and o!="feet":s=s.copy();s.rotate(V(J["axis"]),V(J["d"]),a_)
    return s
P="puck/main_tray puck/thumb_tray puck/main_pcb puck/spacers nuts/main_tray spacers/main_tray main_tray/main_pcb main_tray/thumb_pcb leg/main_tray leg_flat/main_tray bolt_flat/leg_flat bolt_flat/main_tray bolt_flat/mag_tray mag_tray/main_tray mag_leg/leg mag_leg/main_tray feet/thumb_tray feet/main_tray leg/thumb_tray nuts_t/thumb_tray thumb_tray/thumb_pcb thumb_tray/main_pcb main_tray/thumb_tray screw/knob knob/thumb_tray knob/main_tray knob/main_pcb knob/thumb_pcb screw/m3nut screw/main_tray screw/thumb_tray screw/thumb_pcb m3nut/main_tray dome_flat/bolt_flat dome_flat/leg_flat".split();bad=[]
for p in P:
    a,b=p.split("/")
    for n in(a,b):S.setdefault(n,R(n))
    v=sum(x.common(y).Volume for x in at(a,b).Solids for y in at(b,a).Solids if x.BoundBox.intersect(y.BoundBox))
    if v>.02:bad.append((p,round(v,2)))
print(len(P),"pairs, overlapping:",bad or "none")
