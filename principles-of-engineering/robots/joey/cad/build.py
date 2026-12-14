"""BrickSort • millimetres • run with uv run --python 3.12 --with cadquery --with trimesh python build.py"""
from pathlib import Path
import cadquery as cq
import trimesh
root=Path(__file__).resolve().parent
def box(x,y,z,w,d,h):
    return cq.Workplane("XY").box(w,d,h,centered=(True,True,False)).translate((x,y,z))
def drill(x,y,d=3.4):
    return cq.Workplane('XY',origin=(x,y,-5)).circle(d/2).extrude(110)
def slot(x,y,l,w=3.5,a=0):
    return cq.Workplane('XY',origin=(x,y,-5)).slot2D(l,w,a).extrude(110)
def save(name,part):
    assert part.val().isValid() and len(part.solids().vals())==1,name
    f=root/(name+'.stl')
    part.val().exportStl(str(f),tolerance=.04,angularTolerance=.15)
    mesh=trimesh.load(f)
    print(name,mesh.extents,round(mesh.volume*.00124,1))
    assert mesh.is_volume and mesh.extents.max()<175
    cq.exporters.export(part,str(f.with_suffix('.step')))
def standard(p,cx,cy):
    p=p.cut(box(cx,cy,-1,41.4,21.4,9))
    for x in (-24.7,24.7):
        for y in (-5,5): p=p.cut(slot(cx+x,cy+y,5,3.5))
    return p
def horn(p,x,y):
    p=p.cut(drill(x,y,7))
    for a in (-1,1):
        p=p.cut(slot(x+10*a,y,8,2.5)).cut(slot(x,y+10*a,8,2.5,90))
    return p
# Tower frame and deck stand 40 mm above a clamped scrap board.
deck=standard(box(0,0,0,96,76,5),10,0)
for x in [-40,40]:
    for y in [-30,30]:deck=deck.cut(drill(x,y,4.5))
    for y in [-20,20]:deck=deck.cut(slot(x*.48,y,32,8))
save('01-deck',deck)
# L cradle. Shoulder opening cut in XZ before union. Flange plane y=-17.
# Keep standard screw seats fully within side wall.
wall=standard(box(9,32,0,64,64,5),10,43).cut(box(10,56,-1,41.4,20,8))
wall=wall.rotate((0,0,0),(1,0,0),90).translate((0,-17,0))
base=horn(box(5,-2,0,76,52,5),0,0).union(wall)
save('02-turret',base)
# Elbow spline at +130 when its case runs back toward shoulder.
link=box(44,0,0,88,23,5).union(cq.Workplane('XY').circle(17).extrude(5))
link=link.union(box(120,0,0,64,34,5))
link=standard(horn(link,0,0),120,0).cut(slot(52,0,56,10))
save('03-upper',link)
# Forearm plate prints flat. Foot bolts to separate palm through two holes.
side=horn(box(0,4,0,34,42,4),0,0).union(box(62,12,0,124,18,4))
side=side.union(box(102,23,0,70,20,4)).cut(slot(44,12,35,7))
side=side.union(box(100,31,0,64,4,16))
for x in (76,124):
    side=side.cut(drill(x,9).rotate((0,0,0),(1,0,0),90).translate((0,40,0)))
save('04-forearm',side)
# Horizontal palm x=130, y=0 brick pickup. MG90 shaft at 94,0.
palm=box(103,0,0,84,64,3.6)
for x in (76,124): palm=palm.cut(drill(x,-24))
palm=palm.cut(box(88,0,-1,24,13.6,8))
for x in (74,102): palm=palm.cut(drill(x,0,2.4))
for x in (122,138):
    palm=palm.cut(slot(x,17,18,3.6,90)).cut(drill(x,-12))
palm=palm.cut(slot(94,20,40,11)).cut(slot(97,-13,41,7))
save('05-palm',palm)
# Print two identical shoes upright with feet on the bed. Bolt from above into nuts at base.
jaw=box(0,0,0,24,7,5).union(box(0,0,5,9.6,7,27))
for x in (-8,8):jaw=jaw.cut(drill(x,0,3.3))
save('06-jaw',jaw)
# Drive tongue travels +/-6 mm on two shoulder bolts. M2 horn pin through slot.
yoke=box(130,17,0,24,7,3).union(box(115,17,0,16,7,3)).union(box(110,8,0,7,19,3))
yoke=yoke.union(box(109,0,0,14,8,3)).cut(slot(109,0,9,2.8))
for x in (122,138):yoke=yoke.cut(drill(x,17))
save('07-yoke',yoke)
# Single ended backstop. Short guides leave sides clear at grip station 9 mm.
rail=box(54,0,0,122,34,3).union(box(-2,0,3,4,23,9))
for s in [-1,1]:
    rail=rail.union(box(1.8,s*9.6,3,3.6,2,4))
    for x in (22,100):rail=rail.cut(drill(x,13*s))
# Raised rear saddle for tape/zip-tie fixation of vertical sensor. Shim to set optical centre.
rail=rail.union(box(111,0,3,3,30,21))
for y in (-11,11):
    rail=rail.cut(slot(y,14,13,3.4,90).rotate((0,0,0),(1,1,1),120).translate((100,0,0)))
save('08-cradle',rail)
