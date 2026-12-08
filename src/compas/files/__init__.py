"""
This package defines a number of file formats and provides functionality for reading and writing data in these formats.

"""

from .gltf.gltf import read_gltf, write_gltf
from .gltf.gltf_document import GLTFDocument
from .gltf.gltf_encoder import GLTFEncoder
from .gltf.gltf_mesh import GLTFMesh
from .gltf.gltf_parser import GLTFParser
from .gltf.gltf_reader import GLTFReader
from .gltf.gltf_payload import GLTFPayload
from .gltf.gltf_resources import GLTFResourceLoader, GLTFSource
from .gltf.gltf_types import GLTFConversionWarning
from .gltf.gltf_writer import GLTFWriter
from .obj import OBJData, OBJParser, OBJReader, OBJWriter, obj_data, read_obj, read_obj_meshes, weld_obj_data, write_obj
from .obj_document import OBJDocument, OBJElementReference, OBJFace, OBJGroup, OBJLine, OBJObject, OBJPoint, OBJVertexReference
from .off import OFFParser, OFFReader, OFFWriter, read_off, write_off
from .off_document import OFFDocument
from .ply import PLYData, PLYParser, PLYReader, PLYWriter, ply_data, read_ply, write_ply
from .ply_arrays import read_ply_arrays, write_ply_arrays
from .ply_document import PLYDocument, PLYElement, PLYProperty
from .spz import SPZError, read_spz, write_spz
from .stl import STLData, STLParser, STLReader, STLWriter, read_stl, stl_data, weld_stl_data, write_stl
from .stl_document import STLDocument, STLFacet, STLSolid
from .xml import parse_xml, read_xml, write_xml, xml_to_string

__all__ = [
    "read_gltf",
    "write_gltf",
    "GLTFDocument",
    "GLTFEncoder",
    "GLTFMesh",
    "GLTFParser",
    "GLTFReader",
    "GLTFPayload",
    "GLTFResourceLoader",
    "GLTFSource",
    "GLTFConversionWarning",
    "GLTFWriter",
    "OBJData",
    "OBJParser",
    "OBJReader",
    "OBJWriter",
    "obj_data",
    "read_obj",
    "read_obj_meshes",
    "weld_obj_data",
    "write_obj",
    "OBJDocument",
    "OBJElementReference",
    "OBJFace",
    "OBJGroup",
    "OBJLine",
    "OBJObject",
    "OBJPoint",
    "OBJVertexReference",
    "OFFParser",
    "OFFReader",
    "OFFWriter",
    "read_off",
    "write_off",
    "OFFDocument",
    "PLYData",
    "PLYParser",
    "PLYReader",
    "PLYWriter",
    "ply_data",
    "read_ply",
    "write_ply",
    "read_ply_arrays",
    "write_ply_arrays",
    "SPZError",
    "read_spz",
    "write_spz",
    "PLYDocument",
    "PLYElement",
    "PLYProperty",
    "STLData",
    "STLParser",
    "STLReader",
    "STLWriter",
    "read_stl",
    "stl_data",
    "weld_stl_data",
    "write_stl",
    "STLDocument",
    "STLFacet",
    "STLSolid",
    "parse_xml",
    "read_xml",
    "write_xml",
    "xml_to_string",
]
