from collections.abc import Iterator
from dataclasses import dataclass
from dataclasses import field
from typing import Any
from typing import Union


class BaseGLTFDataClass:
    """Base behavior for structured glTF values with extras and extensions."""

    extras: Any
    extensions: Union[dict[str, Any], None]

    def add_extension(self, extension: Any) -> None:
        """Attach a typed extension by its declared key."""
        if not self.extensions:
            self.extensions = {}
        self.extensions[extension.key] = extension

    def iter_data(self) -> Iterator["BaseGLTFDataClass"]:
        """Iterate recursively over this value and nested structured values.

        Yields
        ------
        BaseGLTFDataClass
            This value followed by nested values.

        """
        yield self
        for value in vars(self).values():
            yield from _iter_data(value)

    def extension_keys(self) -> set[str]:
        """Collect extension keys from this value hierarchy.

        Returns
        -------
        set[str]
            Referenced extension keys.

        """
        keys = set()
        for item in self.iter_data():
            if item.extensions:
                keys.update(item.extensions)
        return keys


def _iter_data(value: Any) -> Iterator[BaseGLTFDataClass]:
    if isinstance(value, BaseGLTFDataClass):
        yield from value.iter_data()
    elif isinstance(value, dict):
        for item in value.values():
            yield from _iter_data(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _iter_data(item)


@dataclass
class SamplerData(BaseGLTFDataClass):
    mag_filter: Union[int, None] = None
    min_filter: Union[int, None] = None
    wrap_s: Union[int, None] = None
    wrap_t: Union[int, None] = None
    name: Union[str, None] = None
    extras: Any = None
    extensions: Union[dict[str, Any], None] = None


@dataclass
class TextureData(BaseGLTFDataClass):
    sampler: Union[int, None] = None
    source: Union[int, None] = None
    name: Union[str, None] = None
    extras: Any = None
    extensions: Union[dict[str, Any], None] = None


@dataclass
class TextureInfoData(BaseGLTFDataClass):
    index: int
    tex_coord: Union[int, None] = None
    extras: Any = None
    extensions: Union[dict[str, Any], None] = None


@dataclass
class OcclusionTextureInfoData(TextureInfoData):
    strength: Union[float, None] = None


@dataclass
class NormalTextureInfoData(TextureInfoData):
    scale: Union[float, None] = None


@dataclass
class PBRMetallicRoughnessData(BaseGLTFDataClass):
    base_color_factor: Union[list[float], None] = None
    base_color_texture: Union[TextureInfoData, None] = None
    metallic_factor: Union[float, None] = None
    roughness_factor: Union[float, None] = None
    metallic_roughness_texture: Union[TextureInfoData, None] = None
    extras: Any = None
    extensions: Union[dict[str, Any], None] = None


@dataclass
class MaterialData(BaseGLTFDataClass):
    name: Union[str, None] = None
    extras: Any = None
    pbr_metallic_roughness: Union[PBRMetallicRoughnessData, None] = None
    normal_texture: Union[NormalTextureInfoData, None] = None
    occlusion_texture: Union[OcclusionTextureInfoData, None] = None
    emissive_texture: Union[TextureInfoData, None] = None
    emissive_factor: Union[list[float], None] = None
    alpha_mode: Union[str, None] = None
    alpha_cutoff: Union[float, None] = None
    double_sided: Union[bool, None] = None
    extensions: Union[dict[str, Any], None] = None


@dataclass
class CameraData(BaseGLTFDataClass):
    type_: str
    orthographic: Union[dict[str, Any], None] = None
    perspective: Union[dict[str, Any], None] = None
    name: Union[str, None] = None
    extras: Any = None
    extensions: Union[dict[str, Any], None] = None

    @property
    def type(self) -> str:
        return self.type_


@dataclass
class AnimationSamplerData(BaseGLTFDataClass):
    input_: list[Any]
    output: list[Any]
    interpolation: Union[str, None] = None
    extras: Any = None
    extensions: Union[dict[str, Any], None] = None

    @property
    def input(self) -> list[Any]:
        return self.input_


@dataclass
class TargetData(BaseGLTFDataClass):
    path: str
    node: Union[int, None] = None
    extras: Any = None
    extensions: Union[dict[str, Any], None] = None


@dataclass
class ChannelData(BaseGLTFDataClass):
    sampler: int
    target: TargetData
    extras: Any = None
    extensions: Union[dict[str, Any], None] = None


@dataclass
class AnimationData(BaseGLTFDataClass):
    channels: list[ChannelData]
    samplers_dict: dict[int, AnimationSamplerData]
    name: Union[str, None] = None
    extras: Any = None
    extensions: Union[dict[str, Any], None] = None
    _sampler_index_by_key: Union[dict[int, int], None] = field(init=False, default=None, repr=False, compare=False)

    def get_sampler_index_by_key(self) -> dict[int, int]:
        self._sampler_index_by_key = {key: index for index, key in enumerate(self.samplers_dict)}
        return self._sampler_index_by_key


@dataclass
class SkinData(BaseGLTFDataClass):
    joints: list[int]
    inverse_bind_matrices: Union[list[Any], None] = None
    skeleton: Union[int, None] = None
    name: Union[str, None] = None
    extras: Any = None
    extensions: Union[dict[str, Any], None] = None


@dataclass
class ImageData(BaseGLTFDataClass):
    data: Union[bytes, None] = None
    uri: Union[str, None] = None
    mime_type: Union[str, None] = None
    name: Union[str, None] = None
    extras: Any = None
    extensions: Union[dict[str, Any], None] = None


@dataclass
class PrimitiveData(BaseGLTFDataClass):
    attributes: dict[str, list[Any]]
    indices: Union[list[int], None] = None
    material: Union[int, None] = None
    mode: Union[int, None] = None
    targets: Union[list[dict[str, list[Any]]], None] = None
    extras: Any = None
    extensions: Union[dict[str, Any], None] = None

    def __post_init__(self) -> None:
        if not self.attributes:
            self.attributes = {}
