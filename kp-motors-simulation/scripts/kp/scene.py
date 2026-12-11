"""Render settings, sky and sun."""
import bpy, math
from . import common as C


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def render_settings(res=(1280, 720), samples=8, fps=30):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    cy = sc.cycles
    cy.device = "CPU"
    cy.samples = samples
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.08
    cy.use_denoising = True
    try:
        cy.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    cy.max_bounces = 4
    cy.diffuse_bounces = 1
    cy.glossy_bounces = 1
    cy.transmission_bounces = 4
    cy.transparent_max_bounces = 6
    cy.volume_bounces = 0
    cy.caustics_reflective = False
    cy.caustics_refractive = False
    cy.blur_glossy = 1.0
    cy.sample_clamp_indirect = 6.0
    cy.use_animated_seed = False
    cy.use_light_tree = True
    cy.use_fast_gi = True
    cy.fast_gi_method = "REPLACE"
    cy.ao_bounces_render = 1
    sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.fps = fps
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 92
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
    sc.view_settings.exposure = -0.6


def sky_and_sun(sun_elev_deg=32, sun_az_deg=125, strength=1.0):
    """Physically based sky (Nishita/multiple-scattering) + matching sun lamp."""
    sc = bpy.context.scene
    w = bpy.data.worlds.new("World")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    sky = nt.nodes.new("ShaderNodeTexSky")
    for t in ("MULTIPLE_SCATTERING", "NISHITA"):
        try:
            sky.sky_type = t
            break
        except Exception:
            continue
    try:
        sky.sun_elevation = math.radians(sun_elev_deg)
        sky.sun_rotation = math.radians(sun_az_deg)
        sky.altitude = 50
        sky.air_density = 1.0
        sky.aerosol_density = 2.5 if hasattr(sky, "aerosol_density") else None
    except Exception:
        pass
    try:
        sky.dust_density = 2.5
    except Exception:
        pass
    try:
        sky.sun_disc = False
    except Exception:
        pass
    # below the horizon the sky model goes dark; clamp the view direction to just above
    # the horizon so distant haze continues smoothly past the ground's edge
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    mx = nt.nodes.new("ShaderNodeMath"); mx.operation = "MAXIMUM"; mx.inputs[1].default_value = 0.035
    nt.links.new(sep.outputs["Z"], mx.inputs[0])
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(sep.outputs["X"], comb.inputs["X"]); nt.links.new(sep.outputs["Y"], comb.inputs["Y"])
    nt.links.new(mx.outputs[0], comb.inputs["Z"])
    nrm = nt.nodes.new("ShaderNodeVectorMath"); nrm.operation = "NORMALIZE"
    nt.links.new(comb.outputs[0], nrm.inputs[0])
    nt.links.new(nrm.outputs[0], sky.inputs["Vector"])
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.22 * strength
    # sun lamp aligned with the sky's sun
    L = bpy.data.lights.new("Sun", "SUN")
    L.energy = 3.2 * strength
    L.angle = math.radians(0.8)
    L.color = (1.0, 0.95, 0.87)
    so = bpy.data.objects.new("Sun", L)
    el, az = math.radians(sun_elev_deg), math.radians(sun_az_deg)
    # Sky texture: sun_rotation measured from +Y? Blender: rotation about Z, 0 = +Y direction... align lamp:
    so.rotation_euler = (math.pi / 2 - el, 0, az + math.pi / 2)
    sc.collection.objects.link(so)
    return so


def camera(name, lens=24, loc=(0, 0, 1.6), rot=(math.radians(90), 0, 0), dof=None, sensor=36):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_width = sensor
    cd.clip_start = 0.05
    cd.clip_end = 30000
    ob = bpy.data.objects.new(name, cd)
    ob.location = loc
    ob.rotation_euler = rot
    if dof:
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = dof
    bpy.context.scene.collection.objects.link(ob)
    return ob


def look_at(cam, target):
    from mathutils import Vector
    d = Vector(target) - cam.location
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
