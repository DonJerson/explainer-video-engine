"""Portrait camera, render settings and Cycles device selection."""
import bpy
from mathutils import Vector
from .studio import aim, place


def camera(st, keys, fstop=3.8, focus=None):
    st.group("00  CAMERA")
    data = bpy.data.cameras.new('Portrait')
    ob = st.add('Portrait',data)
    st.scene.camera = ob
    data.sensor_fit = 'VERTICAL'
    data.sensor_height = 36
    data.clip_start=.009
    data.clip_end=320
    data.dof.use_dof=True
    data.dof.aperture_fstop=fstop
    data.dof.aperture_blades=8
    data.dof.focus_object = focus
    target=st.empty('Aim')
    place(target,[(fr,where) for fr,_,where,_ in keys])
    for fr,pos,where,lens in keys:
        ob.location = pos
        aim(ob,where)
        ob.keyframe_insert('location',frame=fr)
        ob.keyframe_insert('rotation_euler',frame=fr)
        data.lens=lens
        data.keyframe_insert('lens',frame=fr)
        data.dof.focus_distance=(Vector(where)-Vector(pos)).length
        data.dof.keyframe_insert('focus_distance',frame=fr)
    track=ob.constraints.new('TRACK_TO')
    track.target = target
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis='UP_Y'
    return ob


def devices(scene, device):
    if device != "CPU":
        prefs=bpy.context.preferences.addons['cycles'].preferences
        for backend in (["OPTIX","CUDA","METAL","HIP"] if device=='AUTO' else [device]):
            try:
                prefs.compute_device_type=backend
                prefs.refresh_devices()
            except (TypeError,RuntimeError):
                continue
            if any(d.type==backend for d in prefs.devices):
                for d in prefs.devices:
                    d.use=d.type==backend
                scene.cycles.device='GPU'
                return backend
    scene.cycles.device='CPU'
    return 'CPU'


def configure(st, width, samples, device='AUTO', blur=False):
    sc = st.scene
    sc.render.engine='CYCLES'
    print('Render device',devices(sc,device),flush=True)
    sc.render.resolution_x=width
    sc.render.resolution_y=round(width*16/9)
    sc.render.resolution_percentage=100
    sc.render.fps=30
    sc.render.film_transparent=False
    sc.render.use_persistent_data=True
    sc.render.use_motion_blur=blur
    sc.render.motion_blur_shutter=.32
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB'
    sc.render.image_settings.color_depth='8'
    sc.render.image_settings.compression=20
    sc.cycles.samples=samples
    sc.cycles.use_adaptive_sampling=True
    sc.cycles.adaptive_threshold=.034 if samples>=24 else .069
    sc.cycles.use_denoising=True
    sc.cycles.denoiser='OPENIMAGEDENOISE'
    if hasattr(sc.cycles,'denoising_use_gpu'):
        sc.cycles.denoising_use_gpu=True
    sc.cycles.max_bounces=6
    sc.cycles.diffuse_bounces=2
    sc.cycles.glossy_bounces=3
    sc.cycles.transmission_bounces=4
    sc.cycles.transparent_max_bounces=8
    sc.cycles.caustics_reflective=False
    sc.cycles.caustics_refractive=False
    sc.cycles.sample_clamp_indirect=5
    if st.soft or st.film or st.night or st.gold:
        sc.view_settings.view_transform='AgX'
        sc.view_settings.look='AgX - Medium High Contrast' if not st.film else 'AgX - High Contrast'
        sc.view_settings.exposure=0 if not st.night else .25
    else:
        sc.view_settings.view_transform='Khronos PBR Neutral'
        sc.view_settings.look='None'
        sc.view_settings.exposure=-.48
    sc.frame_start=1
    sc.frame_end=150


