from dataclasses import dataclass


@dataclass
class IVec2:
    x: int
    y: int


@dataclass
class IVec3:
    x: int
    y: int
    z: int


@dataclass
class IVec4:
    x: int
    y: int
    z: int
    w: int


@dataclass
class FVec2:
    x: float
    y: float


@dataclass
class FVec3:
    x: float
    y: float
    z: float


@dataclass
class FVec4:
    x: float
    y: float
    z: float
    w: float


@dataclass
class Rect:
    x: float
    y: float
    w: float
    h: float
