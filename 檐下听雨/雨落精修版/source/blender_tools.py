"""Batch helpers for Cycles / Alembic production. No startup file or add-on changes are saved."""
from pathlib import Path
import bpy,numpy as np,os,sys,math
from mathutils import Vector
root=Path(__file__).resolve().parent.parent
os.chdir(root);sys.path.insert(0,str(root/'source'))
s=bpy.context.scene
def device():
    prefs=bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type='METAL';prefs.refresh_devices()
        for d in prefs.devices:d.use=(d.type=='METAL')
        if any(d.use for d in prefs.devices):s.cycles.device='GPU'
    except Exception as e:print('CPU fallback',e,flush=True)
    s.render.use_persistent_data=False
    print('Cycles',s.cycles.device,flush=True)

def geometry(m,v,f,velocity=None,smooth=True):
    m.clear_geometry()
    m.vertices.add(len(v));m.vertices.foreach_set('co',np.ascontiguousarray(v*.01,'f').ravel())
    m.loops.add(3*len(f));m.loops.foreach_set('vertex_index',np.ascontiguousarray(f,'i').ravel())
    m.polygons.add(len(f));m.polygons.foreach_set('loop_start',np.arange(len(f),dtype='i')*3)
    if smooth:m.polygons.foreach_set('use_smooth',np.ones(len(f),dtype=bool))
    if velocity is not None:
        vel=m.attributes.get('velocity') or m.attributes.new('velocity','FLOAT_VECTOR','POINT')
        vel.data.foreach_set('vector',np.ascontiguousarray(velocity*.01,'f').ravel())
    m.update()
def newmesh(name,collection,material=None):
    m=bpy.data.meshes.new(name);o=bpy.data.objects.new(name,m);collection.objects.link(o)
    if material:m.materials.append(material)
    return o
def crop(box):
    s.render.use_border=bool(box);s.render.use_crop_to_border=bool(box)
    if box:
        a,b,c,d=box
        s.render.border_min_x=a/1080;s.render.border_max_x=c/1080
        s.render.border_min_y=1-d/1440;s.render.border_max_y=1-b/1440

def configure(percent=100,samples=64,threshold=.024,shutter=.17):
    s.render.resolution_percentage=percent;s.cycles.samples=samples
    s.cycles.adaptive_min_samples=min(samples,16 if samples>36 else 6)
    s.cycles.adaptive_threshold=threshold
    s.cycles.use_denoising=True;s.cycles.use_adaptive_sampling=True
    s.cycles.max_bounces=12;s.cycles.transmission_bounces=10
    s.cycles.transparent_max_bounces=10;s.cycles.glossy_bounces=4
    s.cycles.diffuse_bounces=2 if samples>=40 else 1
    s.cycles.sample_clamp_indirect=5.5
    s.render.use_motion_blur=True;s.render.motion_blur_shutter=shutter
    s.render.image_settings.color_mode='RGB';s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_depth='16' if samples>=40 and percent==100 else '8'
    s.render.image_settings.compression=25
    s.render.use_sequencer=False;s.render.use_persistent_data=False

def bore_mesh(radii):
    from meshes import grid
    col=bpy.data.objects['莲盏 1'].users_collection[0]
    for k,r in enumerate(radii):
        key=f'水口｜内圈 {k+1}'
        o=bpy.data.objects.get(key) or newmesh(key,col,bpy.data.materials['03 • 链节'])
        a=np.arange(144)*math.pi/72
        rr=np.array([r-.25,r-.43,r-.36,r+.45,19.7,20.62,20.91,20.73,20.12,r+.37])[:,None]
        zz=np.array([-.82,-.34,.22,.72,1.05,.79,.24,-.35,-.84,-.99])[:,None]
        v=np.stack([rr*np.sin(a),-rr*np.cos(a),zz+157+140*k+0*a],2).reshape(-1,3)
        geometry(o.data,v,(grid(len(rr)+1,144)%len(v))[:,::-1])
def adjust_copper():
    water=bpy.data.materials['06 • 流水｜折射率 1.333']
    b=next(n for n in water.node_tree.nodes if n.type=='BSDF_GLASS')
    b.inputs['Color'].default_value=(.971,.986,.991,1.)
    b.inputs['Roughness'].default_value=.019
    bump=next(n for n in water.node_tree.nodes if n.type=='BUMP')
    bump.inputs['Strength'].default_value=.125;bump.inputs['Distance'].default_value=.00195
    p=bpy.data.objects['檐下｜铜面回光']
    p.data.animation_data_clear();p.data.energy=92;p.data.size=3.75;p.data.size_y=5.0;p.location=(-3.24,-5.28,3.45)
    p.rotation_euler=(Vector((.04,0,2.35))-p.location).to_track_quat('-Z','Y').to_euler()
    p.data.color=(1.,.821,.681)
    # Broken skylight on the side walls brings out the underside of the scalloped lips.
    key='青瓦下｜侧光'
    if not bpy.data.objects.get(key):
        L=bpy.data.lights.new(key,'AREA');o=bpy.data.objects.new(key,L);p.users_collection[0].objects.link(o)
        o.location=(4.1,-3.3,4.2)
        o.rotation_euler=(Vector((0,0,2.67))-o.location).to_track_quat('-Z','Y').to_euler()
        o.visible_transmission=False
        L.energy=43;L.size=2.8;L.size_y=4.2;L.shape='RECTANGLE';L.color=(.798,.883,1)
def save_frame(folder,f):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    s.render.filepath=str((folder/f'{f:03}.png').resolve())
    bpy.ops.render.render(write_still=True)
def frame_list(value):
    return list(range(*map(int,value.split(':')))) if ':' in value else [int(i) for i in value.split(',')]

def stone_and_spill(variant=0):
    from basin import stone,grit
    obj=bpy.data.objects['钵体｜粗凿玄武岩']
    geometry(obj.data,*stone()[:2])
    geometry(bpy.data.objects['砾粒｜湿石'].data,*grit()[:2])
    liquid=bpy.data.materials['05 • 深钵｜水面']
    m=bpy.data.materials.get('11 • 钵边浅滩｜漫流') or bpy.data.materials.new('11 • 钵边浅滩｜漫流')
    m.use_nodes=True;nt=m.node_tree;nt.nodes.clear()
    def node(n,x,y):
        a=nt.nodes.new('ShaderNode'+n);a.location=(x,y);return a
    def link(a,i,b,j):nt.links.new(a.outputs[i],b.inputs[j])
    out=node('OutputMaterial',610,100);mix=node('MixShader',340,100)
    link(mix,0,out,0)
    clear=node('BsdfTransparent',65,12);clear.inputs['Color'].default_value=(.73,.81,.84,1)
    wo=node('BsdfPrincipled',45,-153)
    wo.inputs['Base Color'].default_value=(.008,.014,.015,1);wo.inputs['Roughness'].default_value=.073
    wo.inputs['IOR'].default_value=1.333
    wo.inputs['Coat Weight'].default_value=.093
    wo.inputs['Coat Roughness'].default_value=.058
    link(clear,0,mix,1);link(wo,0,mix,2)
    p=node('NewGeometry',-1311,335);sep=node('SeparateXYZ',-1102,335);link(p,0,sep,0)
    cut=node('MapRange',-382,385)
    cut.inputs[1].default_value=-.16;cut.inputs[2].default_value=.032
    cut.inputs[3].default_value=.59 if not variant else .82
    cut.inputs[4].default_value=.98
    link(sep,2,cut,0);link(cut,0,mix,0)
    tex=node('TexNoise',-960,-70);link(p,0,tex,'Vector')
    tex.inputs['Scale'].default_value=19.3;tex.inputs['Detail'].default_value=2.9
    bump=node('Bump',-422,-45);bump.inputs['Strength'].default_value=.28;bump.inputs['Distance'].default_value=.0037
    link(tex,0,bump,'Height');link(bump,0,wo,'Normal');link(bump,0,wo,'Coat Normal')
    o=bpy.data.objects.get('Overflow') or newmesh('Overflow',obj.users_collection[0],m)
    return o

def wet_materials(variant=2):
    # Thin sheets over stone show the rough underlying rock. Fresnel makes the lip silver only at grazing angles.
    m=bpy.data.materials['11 • 钵边浅滩｜漫流']
    nt=m.node_tree
    clear=next(n for n in nt.nodes if n.type=='BSDF_TRANSPARENT')
    clear.inputs['Color'].default_value=(.88,.94,.97,1)
    cut=next(n for n in nt.nodes if n.type=='MAP_RANGE')
    cut.inputs[1].default_value=-.087
    cut.inputs[2].default_value=.045
    cut.inputs[3].default_value=.177 if variant==2 else .28
    cut.inputs[4].default_value=.71
    wo=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    wo.inputs['Roughness'].default_value=.059
    wo.inputs['Coat Roughness'].default_value=.075
    wo.inputs['Coat Weight'].default_value=.185
    wo.inputs['Base Color'].default_value=(.021,.026,.028,1)
    wo.inputs['Metallic'].default_value=.049
    layer=nt.nodes.new('ShaderNodeLayerWeight');layer.location=(-543,623)
    layer.inputs[0].default_value=.24
    mult=nt.nodes.new('ShaderNodeMath');mult.operation='MULTIPLY_ADD';mult.location=(-42,455)
    mult.inputs[1].default_value=.48;mult.use_clamp=True
    nt.links.new(layer.outputs['Fresnel'],mult.inputs[0]);nt.links.new(cut.outputs[0],mult.inputs[2])
    mix=next(n for n in nt.nodes if n.type=='MIX_SHADER')
    nt.links.new(mult.outputs[0],mix.inputs[0])
    # A low wet courtyard bounce visible to reflection rays at the front side.
    collection=bpy.data.objects['北窗｜柔逆光'].users_collection[0]
    for name,xyz,size,watts in [('湿阶反照｜檐下',(-.1,-7.6,-1.24),(4.2,1.72),41),('雨庭｜右侧返光',(3.46,-6.4,1.73),(1.75,4.09),26)]:
        l=bpy.data.lights.new(name,'AREA');o=bpy.data.objects.new(name,l);collection.objects.link(o)
        o.location=xyz;o.rotation_euler=(Vector((-.46,-2.6,-.012))-o.location).to_track_quat('-Z','Y').to_euler()
        o.visible_transmission=False;o.visible_diffuse=False
        l.color=(.769,.895,1.);l.energy=watts*(1 if variant==2 else 1.57)
        l.shape='RECTANGLE';l.size,l.size_y=size
    # Entrained bubbles catch a silver rim. The body remains clear and the denser central patch stays dark.
    def sparkle(label,factor):
        m=bpy.data.materials.new(label);m.use_nodes=True
        n=m.node_tree.nodes;n.clear();links=m.node_tree.links
        def add(t,x,y):
            o=n.new('ShaderNode'+t);o.location=(x,y);return o
        output=add('OutputMaterial',526,76);mix=add('MixShader',303,66)
        b=add('BsdfGlass',-5,69);b.inputs['IOR'].default_value=1.333;b.inputs['Roughness'].default_value=.021
        b.inputs['Color'].default_value=(.967,.984,1.,1.)
        glint=add('Emission',-5,-176);glint.inputs[0].default_value=(.692,.86,1.002,1)
        glint.inputs[1].default_value=factor
        fresnel=add('LayerWeight',-560,246);fresnel.inputs[0].default_value=.47
        math=add('Math',-248,267);math.operation='MULTIPLY_ADD';math.inputs[1].default_value=.61;math.inputs[2].default_value=.15
        links.new(fresnel.outputs['Fresnel'],math.inputs[0]);links.new(math.outputs[0],mix.inputs[0])
        links.new(b.outputs[0],mix.inputs[1]);links.new(glint.outputs[0],mix.inputs[2])
        links.new(mix.outputs[0],output.inputs[0]);m.cycles.emission_sampling='NONE'
        return m
    o=bpy.data.objects['Spray'];o.data.materials.clear()
    o.data.materials.append(sparkle('12 • 入钵｜小水花',.59))
    newmesh('Foam',o.users_collection[0],sparkle('13 • 回水｜含气薄膜',.96 if variant==2 else 1.19))

def wall_gloss(variant):
    film=bpy.data.objects['Overflow']
    film.visible_shadow=False
    nt=film.data.materials[0].node_tree
    surf=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    clear=next(n for n in nt.nodes if n.type=='BSDF_TRANSPARENT')
    cut=next(n for n in nt.nodes if n.type=='MAP_RANGE')
    fres=next(n for n in nt.nodes if n.type=='MATH' and n.operation=='MULTIPLY_ADD')
    clear.inputs['Color'].default_value=(.943,.961,.976,1.)
    cut.inputs[1].default_value=-.014;cut.inputs[2].default_value=.041
    cut.inputs[3].default_value=.108;cut.inputs[4].default_value=.89
    surf.inputs['Roughness'].default_value=.052;surf.inputs['Coat Weight'].default_value=.205
    surf.inputs['Metallic'].default_value=.04
    fres.inputs[1].default_value=.28
    # Preserve the broad stone colour under the film and add a narrow reflective lobe.
    output=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
    mix=next(n for n in nt.nodes if n.type=='MIX_SHADER')
    bump=next(n for n in nt.nodes if n.type=='BUMP')
    bump.inputs['Strength'].default_value=.21
    gloss=nt.nodes.new('ShaderNodeBsdfAnisotropic');gloss.location=(271,-566)
    gloss.inputs['Roughness'].default_value=.079
    gloss.inputs['Color'].default_value=(.031,.043,.052,1.) if variant==3 else (.017,.020,.022,1.)
    nt.links.new(bump.outputs[0],gloss.inputs['Normal'])
    add=nt.nodes.new('ShaderNodeAddShader');add.location=(611,134)
    output.location=(921,102)
    nt.links.new(mix.outputs[0],add.inputs[0]);nt.links.new(gloss.outputs[0],add.inputs[1]);nt.links.new(add.outputs[0],output.inputs[0])

def shape_lips(weight):
    from meshes import rim,ramp
    # Two hand-formed notches and a slight height bias. Use exactly the profile in the boundary sampler.
    def deform(x,k):
        z0=157+140*k
        h=x[:,2]-z0
        theta=np.arctan2(x[:,0],-x[:,1]);rad=np.hypot(x[:,0],x[:,1])
        phase=theta-[-.765,.822,2.1][k]
        dz=(-1.72*np.cos(phase)-1.28*np.cos(2*phase+.39)+.87*np.sin(5*theta+2.13*k))*weight*ramp(h,38,61)
        hr=np.clip(h,0,87)
        dr=rim(hr+dz,theta,k)-rim(hr,theta,k)
        x[:,0]*=1+dr/np.maximum(rad,.01);x[:,1]*=1+dr/np.maximum(rad,.01);x[:,2]+=dz
        return x
    for k in range(3):
        suffix=('' if k==0 else f'.{k:03d}')
        for key in (f'莲盏 {k+1}','露珠｜瓣上'+suffix,'莲瓣｜合缝'+suffix):
            o=bpy.data.objects[key]
            if o.type=='MESH':
                m=o.data;xyz=np.empty((len(m.vertices),3),'f')
                m.vertices.foreach_get('co',xyz.ravel())
                xyz=deform(xyz*100,k)
                m.vertices.foreach_set('co',np.ascontiguousarray(xyz*.01,'f').ravel());m.update()
            else:
                for sp in o.data.splines:
                    verts=np.asarray([p.co[:] for p in sp.points],'f')
                    verts[:,:3]=deform(verts[:,:3]*100,k)*.01
                    sp.points.foreach_set('co',np.ascontiguousarray(verts,'f').ravel())

def soak_rock(folder):
    """Map residual film moisture back to the same angular stone strips, including after the front passes."""
    from basin import thin_data,angles
    fp=thin_data();s0=fp['s'];start=int(fp['start']);a=fp['a'][0,fp['columns']]
    rock=bpy.data.objects['钵体｜粗凿玄武岩'];m=rock.data
    u=np.unique(np.r_[np.linspace(-118,-10,18),np.linspace(-10,78,101),np.linspace(78,160,24),np.linspace(160,280,6)])
    theta=angles(1536)
    x=((theta-a[0])/(a[1]-a[0])+.5)/len(a);y=((u-s0[0])/(s0[1]-s0[0])+.5)/len(s0)
    U,V=np.meshgrid(x,y)
    X=np.stack([U.ravel(),V.ravel()],-1).astype('f')
    assert len(X)==len(m.vertices)
    ij=np.empty(len(m.loops),'i');m.loops.foreach_get('vertex_index',ij)
    uv=m.uv_layers.new(name='沿石｜湿痕')
    uv.uv.foreach_set('vector',np.ascontiguousarray(X[ij],'f').ravel())
    material=rock.data.materials[0].copy()
    material.name='04b • 玄武岩｜分区浸润'
    m.materials[0]=material
    nt=material.node_tree
    path=folder/'wet'/'trace_001.png'
    im=bpy.data.images.load(str(path),check_existing=False);im.source='SEQUENCE'
    im.colorspace_settings.name='Non-Color'
    im.name='浸润图 • 504 frames'
    def add(name,x,y):
        a=nt.nodes.new('ShaderNode'+name);a.location=(x,y);return a
    assign=add('UVMap',-1313,663);assign.uv_map=uv.name
    img=add('TexImage',-1018,666);img.image=im;img.extension='CLIP';img.interpolation='Linear'
    img.image_user.frame_start=1;img.image_user.frame_offset=0;img.image_user.frame_duration=504
    img.image_user.use_auto_refresh=True;img.image_user.use_cyclic=False
    nt.links.new(assign.outputs[0],img.inputs[0])
    bs=next(q for q in nt.nodes if q.type=='BSDF_PRINCIPLED')
    base=bs.inputs['Base Color'].links[0].from_socket
    blend=add('MixRGB',52,554);blend.blend_type='MULTIPLY'
    blend.inputs[2].default_value=(.51,.59,.67,1)
    nt.links.new(img.outputs[0],blend.inputs[0]);nt.links.new(base,blend.inputs[1]);nt.links.new(blend.outputs[0],bs.inputs['Base Color'])
    wet=add('MapRange',-365,-534);wet.inputs[3].default_value=.44;wet.inputs[4].default_value=.119
    nt.links.new(img.outputs[0],wet.inputs[0]);nt.links.new(wet.outputs[0],bs.inputs['Roughness'])
    return im
