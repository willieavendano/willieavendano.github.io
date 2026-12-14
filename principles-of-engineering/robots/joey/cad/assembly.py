"""Reference pickup pose. Run after build.py, with CadQuery. Grey solids are space reservations."""
from pathlib import Path
import cadquery as cq
import math
root=Path(__file__).resolve().parent
a=cq.Assembly(name='BrickSort')
parts={}
def shape(n): return cq.importers.importStep(str(next(root.glob(f'{n:02d}-*.step'))))
def block(x,y,z,w,d,h):return cq.Workplane('XY').box(w,d,h).translate((x,y,z))
def put(name,obj,c='#748696'):
    a.add(obj,name=name,color=cq.Color(c))
    parts[name]=obj
O=(0,0,0)
def side(n):return shape(n).rotate(O,(1,0,0),-90)
# Bench datum = top of scrap board. Support the station independently.
put('deck',shape(1).translate((0,0,40)),'#25465c')
put('yaw',block(10,0,30,40,20,30))
put('turret',shape(2).translate((0,0,59)),'#397f97')
put('shoulder',block(10,-37,102,40,30,20))
# Shaft spacing = 130 mm. Put the fingers 1.5 mm above the station surface.
z=33+3.6+32+3+1.5
angle=math.degrees(math.asin((102-z)/130))
ex=math.sqrt(130**2-(102-z)**2)
def pitch(part):return part.rotate(O,(0,1,0),angle).translate((0,-3,102))
put('upper',pitch(side(3)),'#1d9184')
put('elbow',pitch(block(120,-15,0,40,30,20)))
put('forearm',side(4).translate((ex,16,z)),'#1d9184')
def wrist(p):return p.translate((ex,49,z-36.6))
put('palm',wrist(shape(5)),'#305678')
put('micro',wrist(block(88,0,-9,23,12,18)))
put('yoke',wrist(shape(7).translate((0,-5,13))),'#e79031')
for s in [-1,1]:
    put('finger'+str(s),wrist(shape(6).rotate(O,(1,0,0),180).translate((130,12*s,0))),'#d27a16')
put('cradle',shape(8).translate((ex+121,49,0)),'#224559')
put('test_brick',block(ex+121+15.9,49,7.8,31.8,15.8,9.6),'#e04756')
for i,(name,p) in enumerate(parts.items()):
    for other,q in list(parts.items())[:i]:
        common=p.val().intersect(q.val()).Volume()
        if common>0.01: raise ValueError((name,other,common))
a.export(str(root/'pickup.step'))
print('No positive-volume intersections at pickup for the modeled envelopes. X reach',round(ex+130,2),'mm')
