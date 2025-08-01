from __future__ import annotations
from typing import Optional
from datatype import *


def edge_function(a: IVec2, b: IVec2, p: IVec2) -> float:
    """计算点p相对于边ab的位置关系"""
    return (b.x - a.x) * (p.y - a.y) - (b.y - a.y) * (p.x - a.x)


def clampf(v: float, x: float, y: float) -> float:
    return min(max(v, x), y)


class Shader:
    def __init__(self, renderer: Renderer):
        self.renderer = renderer

    def vertex(self, pos: FVec2, attrs: dict) -> tuple[FVec2, dict]:
        """简化顶点着色器：直接返回位置"""
        attrs["pos"] = pos
        return pos, attrs

    def fragment(self, pos: FVec2, color: FVec4, attrs: dict) -> tuple[FVec4, dict]:
        """简化片段着色器：返回固定颜色"""
        return color, attrs


class Texture:
    def __init__(self, width: int, height: int, data: Optional[bytearray] = None):
        self.width = width
        self.height = height
        self.data = data if data else bytearray(width * height * 4)

    @classmethod
    def from_file(cls, filename: str):
        # 这里需要实现从文件加载纹理的逻辑
        # 可以使用PIL或其他图像库
        from PIL import Image

        img = Image.open(filename).convert("RGBA")
        width, height = img.size
        data = bytearray(img.tobytes())
        return cls(width, height, data)

    def sample(self, uv: FVec2) -> FVec4:
        # 纹理采样
        u = clampf(uv.x, 0.0, 1.0)
        v = clampf(uv.y, 0.0, 1.0)

        # 计算纹理坐标
        x = int(u * (self.width - 1))
        y = int((1.0 - v) * (self.height - 1))  # 翻转Y轴

        index = (y * self.width + x) * 4
        if index + 3 >= len(self.data):
            return FVec4(1, 0, 1, 1)  # 越界返回洋红色

        r = self.data[index] / 255.0
        g = self.data[index + 1] / 255.0
        b = self.data[index + 2] / 255.0
        a = self.data[index + 3] / 255.0

        return FVec4(r, g, b, a)


class Renderer:
    def __init__(self, width: int, height: int) -> None:
        self.width = width
        self.height = height
        self.offset = 4
        self.buffer = bytearray(self.width * self.height * self.offset)
        for i in range(0, len(self.buffer), 4):
            self.buffer[i] = 0x00
            self.buffer[i + 1] = 0x00
            self.buffer[i + 2] = 0x00
            self.buffer[i + 3] = 0x00
            # print(x, y, self)
        self.view = bytearray(self.buffer)
        self.wireframe = False
        self.viewports = [
            Rect(-1.0, -1.0, 1.0, 1.0),  # Full Window
            Rect(-1.0, 0.0, 0.0, 1.0),  # 左上视口
            Rect(0.0, 0.0, 1.0, 1.0),  # 右上视口
            Rect(0.0, -1.0, 1.0, 0.0),  # 右下视口
            Rect(-1.0, -1.0, 0.0, 0.0),  # 左下视口
        ]
        self.current_viewport = 0

    def clear(self):
        self.buffer = bytearray(self.width * self.height * self.offset)

    def swapbuffer(self):
        temp = self.view
        self.view = self.buffer
        self.buffer = temp

    @property
    def length(self):
        return self.width * self.height

    @property
    def cap(self):
        return self.length * self.offset

    @property
    def size(self) -> tuple[int, int]:
        return (self.width, self.height)

    def set_viewport(
        self, index: int, x_min: float, y_min: float, x_max: float, y_max: float
    ):
        """设置NDC坐标下的视口范围 [-1,1]"""
        if index >= len(self.viewports):
            self.viewports.append(Rect(x_min, y_min, x_max, y_max))
        else:
            self.viewports[index] = Rect(x_min, y_min, x_max, y_max)

    def use_viewport(self, index: int):
        """切换到指定视口"""
        if 0 <= index < len(self.viewports):
            self.current_viewport = index

    def get_current_viewport(self) -> Rect:
        """获取当前视口的NDC范围"""
        return self.viewports[self.current_viewport]

    def is_inside_viewport(self, p: FVec2) -> bool:
        """检查NDC坐标点是否在当前视口内"""
        viewport = self.get_current_viewport()
        return viewport.x <= p.x <= viewport.w and viewport.y <= p.y <= viewport.h

    def ndc_to_pixel(self, p: FVec2) -> IVec2:
        """将NDC坐标转换到当前视口的像素坐标（修正Y轴方向）"""
        viewport = self.viewports[self.current_viewport]

        # 1. 将NDC坐标从[-1,1]映射到视口的NDC范围
        # 视口的NDC范围是 viewport.x, viewport.y 到 viewport.w, viewport.h
        # 先归一化到[0,1]范围
        normalized_x = (p.x + 1) * 0.5  # [-1,1] -> [0,1]
        normalized_y = (p.y + 1) * 0.5

        # 2. 计算在视口中的相对位置
        vp_x = viewport.x + normalized_x * (viewport.w - viewport.x)
        vp_y = viewport.y + normalized_y * (viewport.h - viewport.y)

        # 3. 将视口NDC坐标映射到屏幕像素坐标
        # 注意Y轴需要翻转（因为NDC的Y向上，而像素Y向下）
        px = round((vp_x + 1) * 0.5 * (self.width - 1))
        py = round((1 - (vp_y + 1) * 0.5) * (self.height - 1))  # 修正Y轴

        # 4. 确保在屏幕范围内
        px = max(0, min(self.width - 1, px))
        py = max(0, min(self.height - 1, py))

        return IVec2(px, py)

    def pixel_to_ndc(self, p: IVec2) -> FVec2:
        """将像素坐标转换到当前视口的NDC空间（修正Y轴方向）"""
        viewport = self.get_current_viewport()

        # 1. 将像素坐标转换为相对于视口的[0,1]范围
        # 计算视口在屏幕上的像素范围
        screen_min_x = round((viewport.x + 1) * 0.5 * (self.width - 1))
        screen_min_y = round((1 - viewport.h) * 0.5 * (self.height - 1))
        screen_max_x = round((viewport.w + 1) * 0.5 * (self.width - 1))
        screen_max_y = round((1 - viewport.y) * 0.5 * (self.height - 1))

        # 计算视口宽度和高度(像素)
        vp_pixel_width = screen_max_x - screen_min_x
        vp_pixel_height = screen_max_y - screen_min_y

        # 2. 计算在视口中的相对位置[0,1]（Y轴翻转）
        if vp_pixel_width > 0:
            relative_x = (p.x - screen_min_x) / vp_pixel_width
        else:
            relative_x = 0.0

        if vp_pixel_height > 0:
            relative_y = 1.0 - (p.y - screen_min_y) / vp_pixel_height  # 修正Y轴
        else:
            relative_y = 0.0

        # 3. 将视口相对位置映射到视口NDC范围
        ndc_x = viewport.x + relative_x * (viewport.w - viewport.x)
        ndc_y = viewport.y + relative_y * (viewport.h - viewport.y)

        return FVec2(ndc_x, ndc_y)

    def fcolor2icolor(self, fcolor: FVec4) -> IVec4:
        return IVec4(
            int(abs(fcolor.x) * 255),
            int(abs(fcolor.y) * 255),
            int(abs(fcolor.z) * 255),
            int(abs(fcolor.w) * 255),
        )

    def icolor2fcolor(self, vcolor: IVec4) -> FVec4:
        return FVec4(
            vcolor.x / 255,
            vcolor.y / 255,
            vcolor.z / 255,
            vcolor.w / 255,
        )

    def index_float_of(self, p: FVec2) -> int:
        """将NDC坐标[-1,1]转换为缓冲区索引"""
        # 先转换到[0,1]范围
        normalized_x = (p.x + 1) * 0.5
        normalized_y = (p.y + 1) * 0.5
        # 确保在有效范围内
        x = clampf(normalized_x, 0.0, 1.0)
        y = clampf(normalized_y, 0.0, 1.0)
        w, h = self.size
        offset = self.offset
        # 计算索引（注意y轴翻转）
        index = int(x * (w - 1)) * offset + int((h - 1) - y * (h - 1)) * (offset * w)
        return index

    def set_float_pixel(self, p: FVec2, color: FVec4):
        if not self.is_inside_viewport(p):
            return
        index = self.index_float_of(p)
        col = self.fcolor2icolor(color)
        if index + 0 < self.cap:
            self.buffer[index + 0] = col.x
        if index + 1 < self.cap:
            self.buffer[index + 1] = col.y
        if index + 2 < self.cap:
            self.buffer[index + 2] = col.z
        if index + 3 < self.cap:
            self.buffer[index + 3] = col.w

    def get_pixel(self, p: FVec2) -> FVec4:
        index = self.index_float_of(p)
        rgba = [
            self.buffer[index],
            self.buffer[index + 1],
            self.buffer[index + 2],
            self.buffer[index + 3],
        ]
        return self.icolor2fcolor(IVec4(*rgba))

    def __repr__(self) -> str:
        return f"{list(self.buffer)}"

    def draw_fvec2_points(self, points: list[FVec2], color: FVec4):
        l = len(points)
        offset = 1
        for i in range(0, l, offset):
            for d in range(offset):
                if i + d < l:
                    p = points[i + d]
                    self.set_float_pixel(p, color)

    def draw_line(self, p0: FVec2, p1: FVec2, color: FVec4):
        self.fill_line(p0, p1, color)

    def fill_line(self, p0: FVec2, p1: FVec2, color: FVec4):
        v0 = self.ndc_to_pixel(p0)
        v1 = self.ndc_to_pixel(p1)
        x0 = v0.x
        y0 = v0.y
        x1 = v1.x
        y1 = v1.y
        # 处理垂直线
        if x0 == x1:
            y_start, y_end = min(y0, y1), max(y0, y1)
            for y in range(y_start, y_end + 1):
                p = self.pixel_to_ndc(IVec2(x0, y))
                self.set_float_pixel(p, color)
            return []

        # 处理水平线
        if y0 == y1:
            x_start, x_end = min(x0, x1), max(x0, x1)
            for x in range(x_start, x_end + 1):
                p = self.pixel_to_ndc(IVec2(x, y0))
                self.set_float_pixel(p, color)
            return []

        dx = abs(x1 - x0)
        dy = abs(y1 - y0)
        steep = dy > dx

        if steep:
            x0, y0 = y0, x0
            x1, y1 = y1, x1
            dx, dy = dy, dx

        if x0 > x1:
            x0, x1 = x1, x0
            y0, y1 = y1, y0

        error = 2 * dy - dx
        y_step = 1 if y0 < y1 else -1
        y = y0

        for x in range(x0, x1 + 1):
            p = self.pixel_to_ndc(IVec2(y, x) if steep else IVec2(x, y))
            self.set_float_pixel(p, color)
            if error >= 0:
                y += y_step
                error -= 2 * dx
            error += 2 * dy

    def draw_triangle(
        self,
        p0: FVec2,
        p1: FVec2,
        p2: FVec2,
        uv0: FVec2 = FVec2(0, 0),
        uv1: FVec2 = FVec2(0, 0),
        uv2: FVec2 = FVec2(0, 0),
        color0: FVec4 = FVec4(1, 1, 1, 1),
        color1: FVec4 = FVec4(1, 1, 1, 1),
        color2: FVec4 = FVec4(1, 1, 1, 1),
        fill_color: FVec4 = FVec4(1, 1, 1, 1),
        shader: Optional[Shader] = None,
        attrs: dict = {},
    ):
        """使用边方程法填充三角形"""
        if self.wireframe:
            self.draw_line(p0, p1, fill_color)
            self.draw_line(p1, p2, fill_color)
            self.draw_line(p2, p0, fill_color)
            return
        # 先检查点是否在当前视口内
        self.fill_triangle(
            p0,
            p1,
            p2,
            uv0=uv0,
            uv1=uv1,
            uv2=uv2,
            color0=color0,
            color1=color1,
            color2=color2,
            fill_color=fill_color,
            shader=shader,
            attrs=attrs,
        )

    def fill_triangle(
        self,
        p0: FVec2,
        p1: FVec2,
        p2: FVec2,
        uv0: FVec2 = FVec2(0, 0),
        uv1: FVec2 = FVec2(0, 0),
        uv2: FVec2 = FVec2(0, 0),
        color0: FVec4 = FVec4(1, 1, 1, 1),
        color1: FVec4 = FVec4(1, 1, 1, 1),
        color2: FVec4 = FVec4(1, 1, 1, 1),
        fill_color: FVec4 = FVec4(1, 1, 1, 1),
        shader: Optional[Shader] = None,
        attrs: dict = {},
    ):
        # 使用边方程法填充三角形（精确像素级
        # 1. 转换到像素坐标并获取包围盒
        p0, attrs0 = shader.vertex(p0, attrs.copy()) if shader else (p0, attrs.copy())
        p1, attrs1 = shader.vertex(p1, attrs0.copy()) if shader else (p1, attrs.copy())
        p2, attrs2 = shader.vertex(p2, attrs1.copy()) if shader else (p2, attrs.copy())
        v0 = self.ndc_to_pixel(p0)
        v1 = self.ndc_to_pixel(p1)
        v2 = self.ndc_to_pixel(p2)

        # 计算三角形的像素包围盒
        min_x = min(v0.x, v1.x, v2.x)
        max_x = max(v0.x, v1.x, v2.x)
        min_y = min(v0.y, v1.y, v2.y)
        max_y = max(v0.y, v1.y, v2.y)

        # 2. 计算边方程
        def edge_func(a: IVec2, b: IVec2, p: IVec2) -> float:
            # 计算点p在边ab的哪一侧（返回正值表示在内侧）
            return (b.x - a.x) * (p.y - a.y) - (b.y - a.y) * (p.x - a.x)

        # 三角形总面积（用于重心坐标计算）
        area = edge_func(v0, v1, v2)
        if area == 0:  # 退化三角形
            return

        # 3. 遍历包围盒内的每个像素
        for y in range(min_y, max_y + 1):
            for x in range(min_x, max_x + 1):
                p = IVec2(x, y)

                # 计算三个边方程值
                w0 = edge_func(v1, v2, p)
                w1 = edge_func(v2, v0, p)
                w2 = edge_func(v0, v1, p)

                # 判断像素是否在三角形内（包括边）
                if (w0 >= 0 and w1 >= 0 and w2 >= 0) or (
                    w0 <= 0 and w1 <= 0 and w2 <= 0
                ):
                    # 计算重心坐标权重
                    alpha = w0 / area
                    beta = w1 / area
                    gamma = w2 / area

                    # 插值 UV 坐标
                    if shader:
                        # 插值 UV
                        uv = FVec2(
                            alpha * uv0.x + beta * uv1.x + gamma * uv2.x,
                            alpha * uv0.y + beta * uv1.y + gamma * uv2.y,
                        )
                        color = FVec4(
                            alpha * color0.x + beta * color1.x + gamma * color2.x,
                            alpha * color0.y + beta * color1.y + gamma * color2.y,
                            alpha * color0.z + beta * color1.z + gamma * color2.z,
                            alpha * color0.w + beta * color1.w + gamma * color2.w,
                        )
                        attrs2["uv"] = uv
                        attrs2["color"] = color
                    # 片段着色
                    # 转换为NDC坐标并设置像素
                    ndc_p = self.pixel_to_ndc(p)
                    final_color = attrs2.get("color", fill_color)
                    if shader:
                        final_color, attrs = shader.fragment(ndc_p, final_color, attrs2)
                    self.set_float_pixel(ndc_p, final_color)

    def use_shader(self, shader: Shader):
        # 设置当前使用的着色器
        self.current_shader = shader
