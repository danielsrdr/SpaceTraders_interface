"""Rendu Cycles de contrôle (fond spatial sombre, éclairage trois points)."""

from __future__ import annotations

import math

import bpy
from mathutils import Vector


def _look_at(obj, target) -> None:
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def render(path: str, samples: int = 48, size=(1400, 900), views=((-38, 22), (140, 18))) -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"

    world = bpy.data.worlds.new("space")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.006, 0.008, 0.016, 1)
    bg.inputs["Strength"].default_value = 1.0
    scene.world = world

    objs = [o for o in scene.objects if o.type == "MESH"]
    lo = Vector((min(min((o.matrix_world @ Vector(c)).x for c in o.bound_box) for o in objs),
                 min(min((o.matrix_world @ Vector(c)).y for c in o.bound_box) for o in objs),
                 min(min((o.matrix_world @ Vector(c)).z for c in o.bound_box) for o in objs)))
    hi = Vector((max(max((o.matrix_world @ Vector(c)).x for c in o.bound_box) for o in objs),
                 max(max((o.matrix_world @ Vector(c)).y for c in o.bound_box) for o in objs),
                 max(max((o.matrix_world @ Vector(c)).z for c in o.bound_box) for o in objs)))
    center = (lo + hi) / 2
    radius = (hi - lo).length / 2

    def light(name, kind, energy, loc, color=(1, 1, 1), size_=2.0):
        data = bpy.data.lights.new(name, kind)
        data.energy = energy
        data.color = color
        if kind == "AREA":
            data.size = size_
        obj = bpy.data.objects.new(name, data)
        scene.collection.objects.link(obj)
        obj.location = loc
        _look_at(obj, center)

    light("key", "AREA", 900, center + Vector((radius * 1.6, -radius * 1.4, radius * 1.8)), (1, 0.97, 0.92), 4)
    light("rim", "AREA", 700, center + Vector((-radius * 1.8, radius * 1.6, radius * 0.6)), (0.6, 0.75, 1.0), 3)
    light("fill", "AREA", 160, center + Vector((-radius * 1.2, -radius * 1.8, -radius * 0.8)), (1, 0.85, 0.7), 5)

    cam_data = bpy.data.cameras.new("cam")
    cam_data.lens = 50
    cam = bpy.data.objects.new("cam", cam_data)
    scene.collection.objects.link(cam)
    dist = radius * 2.6
    scene.camera = cam
    for i, (az_deg, el_deg) in enumerate(views):
        az, el = math.radians(az_deg), math.radians(el_deg)
        cam.location = center + Vector((-math.cos(el) * math.sin(az) * dist, -math.cos(el) * math.cos(az) * dist, math.sin(el) * dist))
        _look_at(cam, center)
        scene.render.filepath = path.replace(".png", f"-{i}.png")
        bpy.ops.render.render(write_still=True)
