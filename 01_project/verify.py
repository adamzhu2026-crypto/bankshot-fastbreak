"""Verify the native BANKSHOT timeline. Blender 4.5.18 LTS, no add-ons."""
import bpy, os, sys, json, math, hashlib, csv, struct
import numpy as np
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
s=bpy.context.scene
root=Path(bpy.data.filepath).resolve().parents[1]
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
alter=argv[0] if len(argv)==1 and argv[0].startswith('test-') else ''
def ok(b,m):
    if not b:raise RuntimeError(m)
    print('PASS',m,flush=True)
if alter=='test-ball':bpy.data.objects['BALL | game'].animation_data_clear()
if alter=='test-ring':bpy.data.objects['RIM | east'].location.y+=.22
if alter=='test-cut':s.timeline_markers.remove(s.timeline_markers[1])
if alter=='test-format':s.render.image_settings.color_depth='8'
if alter=='test-short':s.frame_end=472
if alter=='test-hand':bpy.data.objects['RED07 . grip.R'].location.z+=.195
ok(s.name.startswith('BANKSHOT') and bpy.app.version[:2]==(4,5) and s.frame_start==1 and s.frame_end==720 and s.render.fps==24 and s.render.fps_base==1 and s.unit_settings.system=='METRIC' and s.unit_settings.scale_length==1,'01 timeline and units')
im=s.render.image_settings
print('SETTINGS',im.file_format,im.color_depth,im.color_mode,s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage,s.render.engine,s.eevee.taa_render_samples,s.view_settings.view_transform,s.render.filepath,flush=True)
ok(im.file_format=='PNG' and im.color_depth=='16' and im.color_mode=='RGB' and (s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage)==(1280,720,100) and s.render.engine=='BLENDER_EEVEE_NEXT' and s.eevee.taa_render_samples==8 and s.view_settings.view_transform=='Standard' and s.render.filepath.replace(chr(92),"/")=='//../04_render/SH01/####','02 RGB16 and EEVEE settings')
ok(not bpy.data.libraries and not list(bpy.utils.blend_paths(absolute=False,packed=False)) and not any(a.animation_data and len(a.animation_data.drivers) for a in s.objects) and not any(z.type in {'CLOTH','SOFT_BODY','FLUID','NODES','DYNAMIC_PAINT'} for o in s.objects for z in o.modifiers) and not s.rigidbody_world,'03 self contained and keyed')
shots=list(csv.DictReader((root/'shotlist.csv').open(encoding='utf8')))
markers=sorted(s.timeline_markers,key=lambda m:m.frame)
ok(len(shots)==len(markers)==4 and len(bpy.data.cameras)==4 and all(m.frame==i*180+1 and m.camera and m.camera.name==r['camera'] and m.name.startswith(r['shot']) and int(r['frame_in'])==m.frame and int(r['frame_out'])==m.frame+179 and m.camera.animation_data for i,(m,r) in enumerate(zip(markers,shots))),'04 bound cameras vs shotlist')
def byname(n):return s.objects[n]


tags=['RED04','RED07','RED11','BLUE02','BLUE08','BLUE13']
arms=[byname('RIG_'+t)for t in tags]
ok(len(bpy.data.armatures)==6 and all(len(o.pose.bones)==15 and o.animation_data and sum(1 for b in o.pose.bones if b.parent)==14 and sum(1 for q in s.objects if q.parent==o and q.parent_type=='BONE' and q.children)==15 for o in arms),'05 six 15-bone rigs with bound geometry')
orb=byname('BALL | game')
rim=byname('RIM | east')
net=byname('NET | east')
ok(orb.animation_data and net.animation_data and len([a for a in s.objects if a.name.startswith('RIM | ')])==2 and len([a for a in s.objects if a.name.startswith('Maple')])>=37,'06 two baskets, court, animated ball and net')
def loc(o):return o.matrix_world.translation.copy()
def proj(o):
    a=world_to_camera_view(s,s.camera,o)
    return min(a.x,a.y,1-a.x,1-a.y) if a.z>0 else -1
# Supplementary checks for the articulated athlete edition. Blender ships NumPy.
skins=[(o,m.object)for o in s.objects for m in o.modifiers if m.type=='ARMATURE']
skinned=[sum(1 for o,t in skins if t==arm and len(o.vertex_groups)>1)for arm in arms]
print('META skin count',skinned,flush=True)
for tag,arm in zip(tags,arms):
    groups=[set(g.name for g in ob.vertex_groups if any(x.group==g.index and x.weight>.1 for v in ob.data.vertices for x in v.groups)) for ob,target in skins if target==arm and len(ob.data.vertices)>20]
    for suffix in ('.L','.R'):
        if not all(any(set(need).issubset(g) for g in groups) for need in (['upper_arm'+suffix,'forearm'+suffix,'grip'+suffix],['thigh'+suffix,'calf'+suffix,'shoe'+suffix],['hips','thigh'+suffix])):
            raise RuntimeError('Missing weighted arm, leg or short panel on '+tag+suffix)
hands={}
for w in tags:
    for k in ('.L','.R'):
        grip=byname(w+' . grip'+k);parts=[]
        for obj in grip.children:
            if obj.type!='MESH' or not obj.name.startswith('Hand | '):continue
            evaled=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
            co=np.empty(len(evaled.data.vertices)*3,np.float32)
            evaled.data.vertices.foreach_get('co',co)
            rel=np.array(grip.matrix_world.inverted()@obj.matrix_world)
            parts.append((co.reshape(-1,3)@rel[:3,:3].T+rel[:3,3])*1000)
        if len(parts)<11:raise RuntimeError('Missing palm, digit or nail')
        hands[w,k]=(grip,np.concatenate(parts))
print('META skin groups',skinned,'palm samples',sum(len(arr)for grip,arr in hands.values()),flush=True)
S='RED07'
pts={};grips={};feet={};squad={};cam=[];screen=[];rings=[];net_moves=[];centres=[]
surface={};rotations={};largestTurn=0;frameEdge=[];digits={}
for f in range(1,721):
    s.frame_set(f)
    if s.camera!=markers[(f-1)//180].camera:raise RuntimeError('unexpected camera '+str(f))
    p=loc(orb);pts[f]=p
    screen.append((proj(p),f))
    # Bound against a sphere of radius 118 mm. Evaluate moving mesh vertices in the grip frame.
    for (name,k),(palm,vtx) in hands.items():
        m=palm.matrix_world
        local=np.array(m.inverted()@p)*1000
        rot=m.to_quaternion()
        if (name,k)in rotations:
            step=math.degrees(rot.rotation_difference(rotations[name,k]).angle)
            largestTurn=max(largestTurn,min(step,abs(360-step)))
        rotations[name,k]=rot
        if np.linalg.norm(local)<320:
            gap=np.min(np.linalg.norm(vtx-local,axis=1))-118
            surface[f,name,k]=float(gap)
    campt=s.camera.matrix_world.inverted()@p
    if campt.z>=0:raise RuntimeError('ball behind camera')
    fr=world_to_camera_view(s,s.camera,p)
    rr=.118*s.camera.data.lens/(-campt.z)/20.25
    frameEdge.append((min(fr.y,1.-fr.y,fr.x*16/9,(1.-fr.x)*16/9)-rr,f))
    if (f-1)%180==0 or f%180==0:cam.append(loc(s.camera))
    for t in tags:
        squad[f,t]=loc(byname(t+' . hips'))
        for k in ['.L','.R']:
            feet[f,t,k]=loc(byname(t+' . shoe'+k))
            if t.startswith('RED'):
                grips[f,t,k]=(loc(byname(t+' . grip'+k))-p).length
    if 560<=f<=590:
        h=loc(rim)
        rings.append((math.hypot((p-h).xy.length-.235,p.z-h.z)-.128,f))
        if 569<=f<=572:centres.append(((p-h).xy.length,f))
        net_moves.append(net.scale.z)
def sample(f):return tuple(round(a,4) for a in pts[f])
start=[(f,'RED04','.R') for f in (1,41,81,121,156)]
finish=[(209,S,'.L'),(209,S,'.R'),(231,S,'.L'),(271,S,'.L'),(311,S,'.L'),(351,S,'.L'),(391,S,'.R'),(431,S,'.R'),(471,S,'.R'),(524,S,'.R')]
touch=[(grips[k],k) for k in start+finish]
lows=[21,61,101,251,291,331,371,411,451]
accel=[abs(pts[f+1].z+pts[f-1].z-2*pts[f].z+9.81/3600) for f in [*range(157,209),*range(525,560),*range(561,584)]]
static=max((feet[f,'RED11',k]-feet[289,'RED11',k]).length for f in range(235,345)for k in ('.L','.R'))
screenGap=min(((squad[f,'BLUE08']-squad[f,'RED11']).xy.length,f)for f in range(235,345))
switch=[(f,round(squad[f,S].x,3),round(squad[f,'BLUE08'].x,3),round(squad[f,'RED11'].x,3),round(squad[f,'RED11'].y,3))for f in (235,289,344,465)]
heights=[(t,round(max(squad[f,t].z for f in range(491,548)),3))for t in [S,'BLUE13']]
print('META',len(bpy.data.objects),len(bpy.data.actions),len(bpy.data.materials),flush=True)
print('GRIP',len(touch),min(touch),max(touch),'ankles',round(min(p.z for p in feet.values()),5),'floor',round(min(p.z for p in pts.values()),5),flush=True)
print('HEIGHT',[(f,sample(f))for f in(1,156,181,209,371,524,540,560,569,570,571,572,590,720)],'jumps',heights,flush=True)
print('FLOOR',static,screenGap,switch,'step',max((pts[f]-pts[f-1]).length for f in range(2,721)),flush=True)
print('CAMERA',min(screen),'dolly',[round((cam[i+1]-cam[i]).length,3)for i in range(0,8,2)],'gravity',max(accel),'clearance',min(rings),'net',max(net_moves),'center',min(centres),flush=True)
ok(min(touch)[0]>.119 and max(touch)[0]<.144 and all(abs(pts[i].z-.118)<.0001 for i in lows) and min(p.z for p in feet.values())>.097 and min(p.z for p in pts.values())>.117 and max((pts[f]-pts[f-1]).length for f in range(2,721))<.175,'07 grip stations, dribble lows and floor')
ok(pts[156].x<-2 and pts[209].x>1 and pts[156].y<-2 and pts[209].y>.70 and pts[181].z>2.5 and max(accel)<.000003 and heights[0][1]>1.37 and heights[1][1]>1.12,'08 lob, jump and ballistic arcs')
ok(abs(pts[560].x-8.262)<.0001 and all(pts[f].x<pts[560].x for f in range(524,591)if f!=560) and pts[569].z>3.05>pts[572].z and (pts[570]-loc(rim)).xy.length<.02 and min(rings)[0]>.013 and max(net_moves)>1.21,'09 off the board, through the rim, net response')
ok(min(v for v,f in screen if 1<=f<=588)>.009 and all((cam[i+1]-cam[i]).length>1 for i in range(0,8,2)),'10 four tracking moves, ball framed through basket')
ok(static<.002 and .5<screenGap[0]<1 and squad[235,S].x<squad[235,'RED11'].x<squad[344,S].x and squad[344,'BLUE08'].y>2.4 and squad[345,'RED11'].y>1 and squad[465,'RED11'].y<-1,'11 set screen, dribbler passes screener, defender detours, roll')
station=[abs(surface.get(q,999))for q in start+finish]
print('PALM min sampled gap mm',round(min(surface.values()),4),'max station gap mm',round(max(station),4),'samples',len(surface),'peak degrees per frame',round(largestTurn,4),flush=True)
print('FRAME minimum projected sphere margin',min(frameEdge),flush=True)
ok(min(surface.values())>-.9 and max(station)<2.5 and largestTurn<25,'13 animated palm and finger samples vs ideal ball')
ok(min(frameEdge)[0]>.035 and all(m.camera.data.dof.use_dof for m in markers),'14 jersey and limb skin, camera focus and projected margin')
if argv==['images']:
    images=sorted((root/'04_render').glob('SH*/*.png'))
    ok(len(images)==720 and all(p.relative_to(root).as_posix()=='04_render/SH%02d/%04d.png'%((i-1)//180+1,i) and p.open('rb').read(26)==b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR'+struct.pack('>IIBB',1280,720,16,2)for i,p in enumerate(images,1)),'12 720 numbered RGB16 PNG frames')
s.frame_set(1)
print('VERIFIED BANKSHOT')
