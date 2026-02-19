"""Procedural STL generator for drone and table designs (MVP CAD export)."""

from __future__ import annotations

from io import BytesIO
import math

import numpy as np
from stl import Mode, mesh


def _box_mesh(center: tuple[float, float, float], size: tuple[float, float, float]) -> mesh.Mesh:
    cx, cy, cz = center
    sx, sy, sz = size
    x0, x1 = cx - sx / 2, cx + sx / 2
    y0, y1 = cy - sy / 2, cy + sy / 2
    z0, z1 = cz - sz / 2, cz + sz / 2

    vertices = np.array(
        [
            [x0, y0, z0],
            [x1, y0, z0],
            [x1, y1, z0],
            [x0, y1, z0],
            [x0, y0, z1],
            [x1, y0, z1],
            [x1, y1, z1],
            [x0, y1, z1],
        ],
        dtype=np.float32,
    )
    faces = np.array(
        [
            [0, 3, 1], [1, 3, 2],
            [0, 1, 5], [0, 5, 4],
            [1, 2, 6], [1, 6, 5],
            [2, 3, 7], [2, 7, 6],
            [3, 0, 4], [3, 4, 7],
            [4, 5, 6], [4, 6, 7],
        ],
        dtype=np.int32,
    )
    data = np.zeros(len(faces), dtype=mesh.Mesh.dtype)
    box = mesh.Mesh(data)
    for idx, face in enumerate(faces):
        for vertex in range(3):
            box.vectors[idx][vertex] = vertices[face[vertex]]
    return box


def _merge_meshes(parts: list[mesh.Mesh]) -> mesh.Mesh:
    return mesh.Mesh(np.concatenate([part.data for part in parts]))


def _mesh_to_bytes(stl_mesh: mesh.Mesh, name: str) -> bytes:
    buffer = BytesIO()
    stl_mesh.save(name, fh=buffer, mode=Mode.BINARY)
    return buffer.getvalue()


def generate_drone_stl_bytes(parameters: dict[str, float | int]) -> bytes:
    num_rotors = int(parameters["num_rotors"])
    prop_diameter_inch = float(parameters["prop_diameter_inch"])

    prop_radius_m = (prop_diameter_inch * 0.0254) / 2
    arm_radius = 0.25 + prop_radius_m * 0.8

    parts: list[mesh.Mesh] = []
    parts.append(_box_mesh(center=(0.0, 0.0, 0.0), size=(0.22, 0.05, 0.22)))
    parts.append(_box_mesh(center=(0.0, 0.045, 0.0), size=(0.13, 0.03, 0.08)))

    for index in range(num_rotors):
        theta = (2 * math.pi * index) / num_rotors
        x = math.cos(theta) * arm_radius
        z = math.sin(theta) * arm_radius
        parts.append(_box_mesh(center=(x * 0.5, 0.0, z * 0.5), size=(abs(x) + 0.02, 0.02, abs(z) + 0.02)))
        parts.append(_box_mesh(center=(x, 0.03, z), size=(0.06, 0.04, 0.06)))
        parts.append(_box_mesh(center=(x, 0.055, z), size=(prop_radius_m * 1.7, 0.005, 0.02)))

    return _mesh_to_bytes(_merge_meshes(parts), "drone")


def generate_table_stl_bytes(parameters: dict[str, float | int]) -> bytes:
    length = float(parameters["table_length_m"])
    width = float(parameters["table_width_m"])
    height = float(parameters["table_height_m"])
    top_thickness = float(parameters["top_thickness_m"])
    leg_diameter = float(parameters["leg_diameter_m"])
    leg_size = max(0.02, leg_diameter)

    top_center_y = height - (top_thickness / 2)
    parts: list[mesh.Mesh] = [
        _box_mesh(center=(0.0, top_center_y, 0.0), size=(length, top_thickness, width)),
    ]

    leg_height = max(0.05, height - top_thickness)
    x_offset = (length / 2) - (leg_size / 2)
    z_offset = (width / 2) - (leg_size / 2)
    leg_centers = [
        (x_offset, leg_height / 2, z_offset),
        (-x_offset, leg_height / 2, z_offset),
        (x_offset, leg_height / 2, -z_offset),
        (-x_offset, leg_height / 2, -z_offset),
    ]

    for center in leg_centers:
        parts.append(_box_mesh(center=center, size=(leg_size, leg_height, leg_size)))

    return _mesh_to_bytes(_merge_meshes(parts), "table")
