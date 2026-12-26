# Plain bodies for the drawings, from our own character sources: blender -b <character>/source/03_gear.blend --python base_render.py -- <out prefix> <regex of parts to hide>
# Needs CHARACTER=<name>.
import bpy,sys,re
sys.path.insert(0,str(__import__('pathlib').Path(bpy.data.filepath).parents[2]/'_template'/'stages'))
out,hide=sys.argv[sys.argv.index('--')+1:][:2]
low={'boot_sole_l','boot_sole_r','boot_sole_l_high','boot_sole_r_high','eyebrows','eyelashes','eyes','body','hair'}
H=re.compile(hide)
for o in bpy.data.objects:
    if o.type!='MESH': continue
    show=(o.name.endswith('_high') or o.name in {'eyebrows','eyelashes','eyes','body_game','hair'}|({'body_baked'} if 'rebel_' in bpy.data.filepath else set())) and not H.search(o.name)
    o.hide_render=not show; o.hide_viewport=False
import common
common.setup_review_lighting()
s=bpy.context.scene
s.render.engine='BLENDER_EEVEE'; s.render.film_transparent=True
s.render.resolution_x,s.render.resolution_y=1900,1900; s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGBA'
s.view_settings.view_transform='AgX'; s.view_settings.exposure=.45
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); s.collection.objects.link(cam); s.camera=cam
cam.data.type='ORTHO'; cam.data.ortho_scale=1.9
for n,y,r in (('front',-6,0),('back',6,3.14159265)):
    cam.location=(0,y,.95); cam.rotation_euler=(1.5707963,0,r)
    s.render.filepath=f'{out}_{n}.png'; bpy.ops.render.render(write_still=True)
