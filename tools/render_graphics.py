#!/usr/bin/env python3
"""Build and render the blast furnaces with Blender 4.5+.

Run with:
  blender --background --factory-startup --python tools/render_graphics.py -- --output /tmp/furnace-renders

The script creates every mesh and material procedurally. It does not load or
redistribute Factorio artwork. Rendered frames are assembled by
generate_graphics.py using Pillow.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]

TIERS = {
    "small":  {"n": 3, "w": 448, "h": 512, "ground": 414, "units": 1, "height": 4.7, "stacks": 1, "fans": 1},
    "medium": {"n": 5, "w": 640, "h": 704, "ground": 568, "units": 2, "height": 6.0, "stacks": 2, "fans": 2},
    "large":  {"n": 7, "w": 832, "h": 896, "ground": 724, "units": 3, "height": 7.2, "stacks": 2, "fans": 3},
}


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--tier", choices=[*TIERS, "all"], default="all")
    parser.add_argument("--samples", type=int, default=24)
    parser.add_argument("--frames", type=int, default=8)
    parser.add_argument("--test", action="store_true")
    return parser.parse_args(argv)


def material(name, color, metallic=0.0, roughness=.5, rust=False, emission=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bs.inputs["Metallic"].default_value = metallic
    bs.inputs["Roughness"].default_value = roughness
    if emission:
        bs.inputs["Emission Color"].default_value = (*color, 1)
        bs.inputs["Emission Strength"].default_value = emission
        bs.inputs["Base Color"].default_value = (*[c * .15 for c in color], 1)
    else:
        bs.inputs["Base Color"].default_value = (*color, 1)
    nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"])
    if not emission:
        tex = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 5.5 if rust else 9
        noise.inputs["Detail"].default_value = 4
        noise.inputs["Roughness"].default_value = .72
        nt.links.new(tex.outputs["Generated"], noise.inputs["Vector"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = .18
        ramp.color_ramp.elements[0].color = (*[c * .53 for c in color], 1)
        ramp.color_ramp.elements[1].position = .82
        ramp.color_ramp.elements[1].color = (*[min(1, c * 1.30 + .018) for c in color], 1)
        nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
        if rust:
            rust_noise = nt.nodes.new("ShaderNodeTexNoise")
            rust_noise.inputs["Scale"].default_value = 3.1
            rust_noise.inputs["Detail"].default_value = 3
            nt.links.new(tex.outputs["Generated"], rust_noise.inputs["Vector"])
            mask = nt.nodes.new("ShaderNodeValToRGB")
            mask.color_ramp.elements[0].position = .57
            mask.color_ramp.elements[0].color = (0, 0, 0, 1)
            mask.color_ramp.elements[1].position = .73
            mask.color_ramp.elements[1].color = (.58, .58, .58, 1)
            nt.links.new(rust_noise.outputs["Fac"], mask.inputs["Fac"])
            mix = nt.nodes.new("ShaderNodeMixRGB")
            mix.blend_type = "MIX"
            mix.inputs[2].default_value = (.24, .095, .037, 1)
            nt.links.new(mask.outputs["Color"], mix.inputs[0])
            nt.links.new(ramp.outputs["Color"], mix.inputs[1])
            nt.links.new(mix.outputs["Color"], bs.inputs["Base Color"])
        else:
            nt.links.new(ramp.outputs["Color"], bs.inputs["Base Color"])
        fine = nt.nodes.new("ShaderNodeTexNoise")
        fine.inputs["Scale"].default_value = 65
        fine.inputs["Detail"].default_value = 2
        nt.links.new(tex.outputs["Generated"], fine.inputs["Vector"])
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = .19
        bump.inputs["Distance"].default_value = .045
        nt.links.new(fine.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bs.inputs["Normal"])
    return mat


class Build:
    def __init__(self, key):
        self.key = key
        self.cfg = TIERS[key]
        self.n = self.cfg["n"]
        self.static: list = []
        self.moving: list = []
        self.fire: list = []
        self.lamps: list = []
        self.fans: list = []
        self.pistons: list = []
        self.door_anchors = []
        self.stack_anchors = []
        self.metal = material("weathered blue-grey steel", (.205, .255, .265), .72, .43, True)
        self.edge = material("dark cast iron", (.095, .115, .118), .68, .50, True)
        self.light_metal = material("worn machined steel", (.37, .405, .395), .82, .34, False)
        self.brick = material("firebrick", (.31, .145, .078), .05, .83, False)
        self.brick_light = material("firebrick light", (.40, .205, .112), .03, .86, False)
        self.black = material("soot black", (.018, .024, .025), .15, .91, False)
        self.yellow = material("safety ochre", (.68, .43, .075), .45, .56, True)
        self.copper = material("aged copper", (.29, .19, .105), .72, .48, True)
        self.fire_mat = material("furnace flame", (1.0, .19, .015), 0, .4, False, 9)
        self.fire_core = material("flame core", (1.0, .66, .16), 0, .4, False, 15)
        self.green = material("green status", (.12, .8, .30), .1, .3, False, 4)
        self.amber = material("amber status", (1.0, .47, .055), .1, .3, False, 4)
        self.red = material("red status", (.7, .055, .025), .1, .4, False, 2)

    def link(self, obj, group="static"):
        bpy.context.collection.objects.link(obj)
        setattr(obj, "render_group", group) if False else None
        getattr(self, group).append(obj)
        return obj

    def box(self, name, loc, dims, mat, bevel=.035, group="static"):
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
        obj = bpy.context.object
        obj.name = name
        obj.dimensions = dims
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        if mat:
            obj.data.materials.append(mat)
        if bevel:
            mod = obj.modifiers.new("soft manufactured edges", "BEVEL")
            mod.width = bevel
            mod.segments = 2
        # Move from the active scene collection to our bookkeeping list only.
        getattr(self, group).append(obj)
        return obj

    def cyl(self, name, loc, radius, depth, mat, vertices=16, rotation=(0, 0, 0), group="static", radius2=None):
        if radius2 is None:
            bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth,
                                               location=loc, rotation=rotation)
        else:
            bpy.ops.mesh.primitive_cone_add(vertices=vertices, radius1=radius, radius2=radius2,
                                            depth=depth, location=loc, rotation=rotation)
        obj = bpy.context.object
        obj.name = name
        obj.data.materials.append(mat)
        bevel = obj.modifiers.new("edge highlights", "BEVEL")
        bevel.width = min(.035, radius * .08)
        bevel.segments = 2
        getattr(self, group).append(obj)
        return obj

    def torus(self, name, loc, major, minor, mat, rotation=(0, 0, 0), group="static"):
        bpy.ops.mesh.primitive_torus_add(major_segments=20, minor_segments=6,
                                         location=loc, rotation=rotation,
                                         major_radius=major, minor_radius=minor)
        obj = bpy.context.object
        obj.data.materials.append(mat)
        getattr(self, group).append(obj)
        return obj

    def pipe(self, name, points, radius=.12, mat=None):
        curve = bpy.data.curves.new(name, "CURVE")
        curve.dimensions = "3D"
        curve.resolution_u = 3
        curve.bevel_depth = radius
        curve.bevel_resolution = 2
        spl = curve.splines.new("BEZIER")
        spl.bezier_points.add(len(points) - 1)
        for bp, co in zip(spl.bezier_points, points):
            bp.co = co
            bp.handle_left_type = "AUTO"
            bp.handle_right_type = "AUTO"
        obj = bpy.data.objects.new(name, curve)
        obj.data.materials.append(mat or self.metal)
        bpy.context.collection.objects.link(obj)
        self.static.append(obj)
        return obj

    def bolt(self, loc, radius=.035):
        return self.cyl("rivet", loc, radius, .035, self.light_metal, 8, rotation=(math.pi / 2, 0, 0))

    def platform(self):
        size = self.n - .24
        self.box("reinforced foundation", (0, 0, .16), (size, size, .32), self.edge, .10)
        self.box("deck", (0, .03, .35), (size - .10, size - .10, .12), self.metal, .035)
        front = -size / 2 - .012
        count = self.n * 4
        for i in range(count):
            x = -size / 2 + (i + .5) * size / count
            mat = self.yellow if i % 2 == 0 else self.black
            obj = self.box("hazard stripe", (x, front, .18), (size / count * .72, .035, .18), mat, .008)
            obj.rotation_euler[1] = -.18
        for x in [(-size / 2 + .35) + i * .48 for i in range(int(size / .48))]:
            self.bolt((x, front - .025, .31), .032)

    def unit(self, x, index):
        count = self.cfg["units"]
        width = {1: 1.75, 2: 1.72, 3: 1.68}[count]
        depth = min(2.05, self.n - 1.0)
        base_z = .43
        hearth_h = 1.22 + self.n * .06
        front = -depth / 2 - .025
        self.box("hearth shell", (x, 0, base_z + hearth_h / 2), (width, depth, hearth_h), self.metal, .075)
        # Refractory front is made from individual uneven bricks.
        brick_w = width - .18
        rows = 5
        bh = .19
        for row in range(rows):
            z = base_z + .12 + row * bh
            cols = 5 if row % 2 == 0 else 4
            for col in range(cols):
                bw = brick_w / cols - .022
                xx = x - brick_w / 2 + (col + .5) * brick_w / cols + (.06 if row % 2 else 0)
                if xx > x + brick_w / 2 - .04:
                    continue
                mat = self.brick_light if (row * 7 + col * 3 + index) % 5 == 0 else self.brick
                self.box("firebrick", (xx, front - .015, z), (bw, .055, bh - .018), mat, .012)
        door_w, door_h = width * .53, .80 + self.n * .025
        door_z = base_z + .51
        self.box("door outer frame", (x, front - .065, door_z), (door_w + .22, .15, door_h + .20), self.edge, .10)
        self.box("sooted opening", (x, front - .151, door_z), (door_w, .035, door_h), self.black, .11)
        for dx in (-door_w / 2 - .075, door_w / 2 + .075):
            for dz in (-door_h / 2 + .08, 0, door_h / 2 - .08):
                self.bolt((x + dx, front - .155, door_z + dz), .035)
        # Upper ventilation grille and its individual louvres.
        vent_z = base_z + hearth_h - .20
        self.box("upper vent recess", (x, front - .055, vent_z), (width * .58, .07, .22), self.black, .025)
        for vx in (-.20, 0, .20):
            self.box("vent louvre", (x + vx * width, front - .10, vent_z),
                     (width * .15, .035, .035), self.light_metal, .006)
        # Ladder up the side of each furnace shaft.
        lx = x + width * .43
        for dx in (-.10, .10):
            self.box("ladder rail", (lx + dx, front - .02, base_z + 1.15),
                     (.025, .035, 2.05), self.light_metal, .005)
        for rung in range(8):
            self.box("ladder rung", (lx, front - .045, base_z + .25 + rung * .25),
                     (.23, .035, .025), self.light_metal, .004)
        # Fire geometry sits just in front of the black recess; the frame masks it.
        for j in range(3):
            fx = x + (j - 1) * door_w * .23
            flame = self.cone_fire(fx, front - .18, door_z - door_h * .30,
                                   door_w * .14, door_h * (.44 + .10 * (j % 2)), j)
            self.fire.append(flame)
        # Upper bosh and tapered stack.
        bosh_h = .85 + self.n * .07
        bosh_z = base_z + hearth_h + bosh_h / 2 - .05
        self.cyl("tapered bosh", (x, .04, bosh_z), width * .55, bosh_h, self.metal, 12,
                 radius2=width * .38)
        stack_h = 1.20 + self.n * .16 + (.28 if self.n == 7 and index == 1 else 0)
        stack_z = bosh_z + bosh_h / 2 + stack_h / 2 - .08
        stack_r = width * .34
        self.cyl("blast furnace stack", (x, .06, stack_z), stack_r, stack_h, self.metal, 16,
                 radius2=stack_r * .82)
        for f in (.05, .36, .72, .96):
            z = stack_z - stack_h / 2 + stack_h * f
            r = stack_r * (1 - .18 * f) + .025
            self.torus("stack reinforcing ring", (x, .06, z), r, .045, self.edge)
        top_z = stack_z + stack_h / 2
        self.torus("charging rim", (x, .06, top_z), stack_r * .84, .075, self.light_metal)
        self.cyl("dark stack mouth", (x, .06, top_z + .005), stack_r * .76, .025, self.black, 20)
        # Vertical ribs catch highlights and make the silhouette less primitive.
        for a in (math.radians(25), math.radians(90), math.radians(155)):
            r = stack_r * .94
            self.box("stack rib", (x + math.cos(a) * r, .06 + math.sin(a) * r, stack_z),
                     (.055, .055, stack_h * .88), self.edge, .012)
        # Feed hopper on the side of each hearth.
        hx = x - width * .60
        self.cyl("ore feed hopper", (hx, -.05, base_z + hearth_h + .10), .34, .52,
                 self.edge, 4, radius2=.20)
        self.box("feed chute", (hx + .18, -.05, base_z + hearth_h - .16),
                 (.48, .40, .22), self.metal, .035)
        # Piston and indicator.
        piston = self.box("ram piston", (x, front - .13, base_z + hearth_h + .08),
                          (.36, .22, .18), self.light_metal, .025, "moving")
        rod = self.box("ram rod", (x, front - .13, base_z + hearth_h - .08),
                       (.09, .09, .28), self.light_metal, .015, "moving")
        self.pistons.append((piston, rod, base_z + hearth_h + .08))
        lamp = self.box("status lamp housing", (x + width * .39, front - .09, base_z + hearth_h * .78),
                        (.15, .09, .15), self.edge, .025)
        lamp_mat = self.green if index == 0 else self.amber
        led = self.box("status lamp", (x + width * .39, front - .145, base_z + hearth_h * .78),
                       (.085, .025, .085), lamp_mat, .018, "moving")
        self.lamps.append(led)
        self.door_anchors.append((x, front - .2, door_z))
        self.stack_anchors.append((x, .06, top_z + .2))

    def cone_fire(self, x, y, z, r, h, index):
        bpy.ops.mesh.primitive_cone_add(vertices=7, radius1=r, radius2=0, depth=h,
                                        location=(x, y, z + h / 2))
        obj = bpy.context.object
        obj.data.materials.append(self.fire_core if index == 1 else self.fire_mat)
        self.fire.append(obj)
        return obj

    def fan(self, x, y, z, radius):
        rotation = (math.pi / 2, 0, 0)
        self.cyl("fan housing", (x, y, z), radius, .34, self.edge, 20, rotation=rotation)
        self.cyl("fan dark recess", (x, y - .19, z), radius * .83, .035, self.black, 20, rotation=rotation)
        self.torus("fan rim", (x, y - .22, z), radius * .86, .055, self.light_metal, rotation)
        bpy.ops.object.empty_add(type="PLAIN_AXES", location=(x, y - .25, z))
        rotor = bpy.context.object
        self.moving.append(rotor)
        self.fans.append(rotor)
        for i in range(6):
            a = i * math.tau / 6
            blade = self.box("fan blade", (math.cos(a) * radius * .35, 0, math.sin(a) * radius * .35),
                             (radius * .48, .035, radius * .17), self.metal, .025, "moving")
            blade.parent = rotor
            blade.rotation_euler[1] = -a
            # Transform local coordinates into the rotor's XZ plane.
            blade.location = (math.cos(a) * radius * .35, 0, math.sin(a) * radius * .35)
        hub = self.cyl("fan hub", (x, y - .29, z), radius * .16, .12, self.light_metal, 12,
                       rotation=rotation, group="moving")

    def auxiliary(self):
        n = self.n
        # Side blowers and their prominent ducting.
        if n == 3:
            positions = [(-1.63, -.35, 1.00, .43)]
        elif n == 5:
            positions = [(-1.85, -.65, 1.10, .38), (-1.85, .45, 1.10, .38)]
        else:
            positions = [(-2.65, -.85, 1.18, .42), (-2.65, .15, 1.18, .42), (-2.65, 1.15, 1.18, .42)]
        for x, y, z, r in positions:
            self.fan(x, y, z, r)
            self.pipe("forced air duct", [(x, y + .2, z + .35), (x, y + .35, z + 1.25),
                                         (x + .55, y + .35, z + 1.55)], .13 + r * .08)
        # Rear regenerative stoves give the silhouette secondary towers.
        stove_count = self.cfg["stacks"]
        for i in range(stove_count):
            if n == 3:
                x, y = 1.42, .65
                height = 3.25
            elif n == 5:
                x, y = (-1.75 if i == 0 else 1.75), .85
                height = 3.65
            else:
                x, y = (-2.55 if i == 0 else 2.55), 1.15
                height = 4.15
            z0 = .42
            self.cyl("regenerative stove", (x, y, z0 + height / 2), .40, height, self.edge, 14)
            self.cyl("stove dome", (x, y, z0 + height), .43, .38, self.metal, 14, radius2=.12)
            for f in (.12, .43, .75):
                self.torus("stove band", (x, y, z0 + height * f), .415, .045, self.light_metal)
            self.pipe("stove crossover", [(x, y, z0 + height * .78),
                                         (x * .75, y, z0 + height * .86),
                                         (x * .45, .25, z0 + height * .80)], .14)
        # Electrical cabinet on the right front.
        cx = n / 2 - .43
        cy = -n / 2 + .75
        self.box("electrical cabinet", (cx, cy, .98), (.52, .42, 1.05), self.edge, .055)
        self.box("cabinet display", (cx, cy - .218, 1.20), (.32, .035, .25), self.black, .025)
        self.box("display glass", (cx, cy - .24, 1.20), (.24, .018, .16), self.green, .012)
        for i in range(4):
            self.box("cabinet vent", (cx, cy - .22, .69 + i * .075), (.32, .025, .025), self.light_metal, .005)
        self.pipe("cabinet conduit", [(cx, cy + .1, .48), (cx, cy + .1, .38),
                                     (cx - .5, cy + .1, .38)], .045, self.black)
        # Rear molten-iron manifold. It remains mostly occluded by the hearth
        # and does not cross the visible firing doors.
        manifold_y = n / 2 - .65
        self.pipe("molten iron manifold", [(-n / 2 + .55, manifold_y, .82),
                                          (n / 2 - .55, manifold_y, .82)], .14, self.copper)

    def build(self):
        self.platform()
        count = self.cfg["units"]
        spacing = {1: 0, 2: 1.85, 3: 1.82}[count]
        for i in range(count):
            x = (i - (count - 1) / 2) * spacing
            self.unit(x, i)
        self.auxiliary()
        return self


def setup_scene(cfg, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = cfg["w"]
    scene.render.resolution_y = cfg["h"]
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.compression = 25
    scene.render.fps = 60
    if hasattr(scene, "eevee"):
        scene.eevee.taa_render_samples = samples
        if hasattr(scene.eevee, "use_gtao"):
            scene.eevee.use_gtao = True
        if hasattr(scene.eevee, "gtao_distance"):
            scene.eevee.gtao_distance = 3
        if hasattr(scene.eevee, "gtao_factor"):
            scene.eevee.gtao_factor = 1.4
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    scene.view_settings.exposure = .10
    world = bpy.data.worlds.new("overcast industrial ambient")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (.32, .38, .42, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = .30
    target_z = (cfg["ground"] - cfg["h"] / 2) / 64
    bpy.ops.object.camera_add()
    camera = bpy.context.object
    target = Vector((0, 0, target_z))
    camera.location = target + Vector((10, -13, 10.5))
    direction = target - camera.location
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = cfg["h"] / 64
    camera.data.lens = 50
    scene.camera = camera
    bpy.context.view_layer.update()

    def area(name, loc, energy, size, color):
        data = bpy.data.lights.new(name, "AREA")
        data.energy = energy
        data.shape = "DISK"
        data.size = size
        data.color = color
        obj = bpy.data.objects.new(name, data)
        bpy.context.collection.objects.link(obj)
        obj.location = loc
        obj.rotation_euler = (Vector((0, 0, 2)) - obj.location).to_track_quat("-Z", "Y").to_euler()
        return obj

    area("large cool key", (-4, -6, 10), 850, 5, (.83, .91, 1.0))
    area("warm front fill", (6, -5, 5), 380, 4, (1.0, .83, .65))
    area("hard rim", (3, 7, 9), 1250, 3.5, (.80, .88, 1.0))
    return scene, camera


def render(scene, path):
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def project(camera, point):
    from bpy_extras.object_utils import world_to_camera_view
    co = world_to_camera_view(bpy.context.scene, camera, Vector(point))
    return [round(co.x * TIERS_CURRENT["w"], 2), round((1 - co.y) * TIERS_CURRENT["h"], 2)]


TIERS_CURRENT = TIERS["small"]


def main():
    opt = args()
    out = Path(opt.output)
    out.mkdir(parents=True, exist_ok=True)
    keys = [*TIERS] if opt.tier == "all" else [opt.tier]
    manifest = {}
    for key in keys:
        global TIERS_CURRENT
        cfg = TIERS[key]
        TIERS_CURRENT = cfg
        scene, camera = setup_scene(cfg, 8 if opt.test else opt.samples)
        art = Build(key).build()
        frames = 1 if opt.test else opt.frames
        # Static base: extinguish fire and hide moving components.
        for obj in art.fire + art.moving:
            obj.hide_render = True
        render(scene, out / f"{key}-base.png")
        for obj in art.fire + art.moving:
            obj.hide_render = False
        # Full-colour working frames. Keeping static geometry in these passes
        # gives correct occlusion; the game uses only the first as a base and
        # the separate emission sheets for fire.
        for frame in range(frames):
            for rotor in art.fans:
                rotor.rotation_euler[1] = -frame * math.tau / 8
            for piston, rod, z in art.pistons:
                dz = math.sin(frame * math.tau / 8) * .055
                piston.location.z = z + dz
                rod.location.z = z - .16 + dz
            render(scene, out / f"{key}-working-{frame:02d}.png")
        # Fire-only pass with all solid objects as holdouts is unnecessary for
        # the small recessed flames: project anchors for the 2D glow layer.
        manifest[key] = {
            "width": cfg["w"], "height": cfg["h"],
            "door_anchors": [project(camera, p) for p in art.door_anchors],
            "stack_anchors": [project(camera, p) for p in art.stack_anchors],
        }
        (out / "layout.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        if opt.test:
            break
    print("RENDER_MANIFEST", out / "layout.json")


if __name__ == "__main__":
    main()
