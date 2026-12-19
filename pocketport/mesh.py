"""Portable PPMG v1 bounded static geometry codec."""
from dataclasses import dataclass
import math
import struct

MAX_VERTS = 4096
MAX_TRIANGLES = 4096

class MeshError(ValueError):
    pass

@dataclass(frozen=True)
class Mesh:
    vertices: tuple[tuple[float, ...], ...]
    triangles: tuple[tuple[int, int, int], ...]

_MESH_HEADER = struct.Struct("<4sHHII")
_VERTEX = struct.Struct("<8f")
_TRI = struct.Struct("<3H")


def encode_mesh(mesh: Mesh) -> bytes:
    if not (3 <= len(mesh.vertices) <= MAX_VERTS
            and 1 <= len(mesh.triangles) <= MAX_TRIANGLES):
        raise MeshError("Mesh exceeds 3DS runtime geometry budget")
    data = bytearray(_MESH_HEADER.pack(
        b"PPMG", 1, 0, len(mesh.vertices), len(mesh.triangles)))
    for vertex in mesh.vertices:
        if len(vertex) != 8 or not all(math.isfinite(v) for v in vertex):
            raise MeshError("Invalid PPMG vertex")
        data.extend(_VERTEX.pack(*vertex))
    for tri in mesh.triangles:
        if len(tri) != 3 or min(tri) < 0 or max(tri) >= len(mesh.vertices):
            raise MeshError("Invalid triangle index")
        data.extend(_TRI.pack(*tri))
    return bytes(data)


def decode_mesh(data: bytes) -> Mesh:
    if len(data) < _MESH_HEADER.size:
        raise MeshError("Truncated PPMG header")
    magic, ver, flags, nv, nt = _MESH_HEADER.unpack_from(data)
    if (magic != b"PPMG" or ver != 1 or flags != 0
            or not (3 <= nv <= MAX_VERTS) or not (1 <= nt <= MAX_TRIANGLES)):
        raise MeshError("Invalid PPMG header")
    expected = _MESH_HEADER.size + nv * _VERTEX.size + nt * _TRI.size
    if len(data) != expected:
        raise MeshError("Truncated or excessive PPMG data")
    vertices = tuple(_VERTEX.unpack_from(
        data, _MESH_HEADER.size + i * _VERTEX.size) for i in range(nv))
    triangles = tuple(_TRI.unpack_from(
        data, _MESH_HEADER.size + nv * _VERTEX.size + i * _TRI.size)
                      for i in range(nt))
    if any(not all(math.isfinite(x) for x in v) for v in vertices):
        raise MeshError("Non-finite PPMG vertex")
    if any(max(t) >= nv for t in triangles):
        raise MeshError("PPMG triangle index outside vertex buffer")
    return Mesh(vertices, triangles)
