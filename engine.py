from renderer import (
    Renderer,
    FVec2,
    FVec4,
    Shader,
    Texture,
)

import ctypes
import sdl2

import time


class FPSCounter:
    def __init__(self):
        self.frame_count = 0
        self.last_time = time.time()
        self.fps = 0.0

    def update(self):
        self.frame_count += 1
        current_time = time.time()
        delta = current_time - self.last_time

        # 每秒更新一次 FPS
        if delta >= 1.0:
            self.fps = self.frame_count / delta
            self.frame_count = 0
            self.last_time = current_time
            return self.fps
        return None  # 未满 1 秒时不更新


class SimpleShader(Shader):
    def __init__(self, renderer: Renderer, checker_size: float = 0.1):
        super().__init__(renderer)
        self.texture = Texture.from_file("texture.jpg")

    def vertex(self, pos: FVec2, attrs: dict) -> tuple[FVec2, dict]:
        pos, attrs = super().vertex(pos, attrs)
        return pos, attrs

    def fragment(self, pos: FVec2, color: FVec4, attrs: dict) -> tuple[FVec4, dict]:
        # 如果有插值后的颜色，使用它
        """
        uv = pos
        if "color" in attrs:
            color = attrs["color"]
        if "uv" in attrs:
            uv = attrs["uv"]
        out_color = FVec4(uv.x * color.x, uv.y * color.y, color.z, color.w)
        return out_color, attrs
        """
        if "uv" in attrs and self.texture:
            tex_color = self.texture.sample(attrs["uv"])
            # 混合纹理颜色和顶点颜色
            out_color = FVec4(
                tex_color.x * color.x,
                tex_color.y * color.y,
                tex_color.z * color.z,
                tex_color.w * color.w,
            )
            return out_color, attrs
        return color, attrs


class EngineEventProcessor:
    def __init__(self, renderer: Renderer) -> None:
        self.fps_counter = FPSCounter()
        self.renderer = renderer
        self.simple_shader = SimpleShader(self.renderer)

    def init(self):
        sdl2.SDL_Init(sdl2.SDL_INIT_VIDEO)
        w, h = self.renderer.size
        self.m_window = sdl2.SDL_CreateWindow(
            b"Engine",
            sdl2.SDL_WINDOWPOS_CENTERED,
            sdl2.SDL_WINDOWPOS_CENTERED,
            w,
            h,
            sdl2.SDL_WINDOW_SHOWN,
        )
        self.m_event = sdl2.SDL_Event()
        self.m_running = True

        self.m_renderer = sdl2.SDL_CreateRenderer(
            self.m_window, -1, sdl2.SDL_RENDERER_ACCELERATED
        )
        self.m_tex = sdl2.SDL_CreateTexture(
            self.m_renderer,
            sdl2.SDL_PIXELFORMAT_ABGR8888,
            sdl2.SDL_TEXTUREACCESS_STREAMING,
            w,
            h,
        )

    def refresh(self):
        pixels = ctypes.c_void_p()
        pitch = ctypes.c_int()
        sdl2.SDL_LockTexture(
            self.m_tex, None, ctypes.byref(pixels), ctypes.byref(pitch)
        )
        buffer = bytes(self.renderer.buffer)
        ctypes.memmove(pixels, buffer, len(buffer))
        sdl2.SDL_UnlockTexture(self.m_tex)
        sdl2.SDL_RenderClear(self.m_renderer)
        dst_rect = sdl2.SDL_Rect(0, 0, self.renderer.width, self.renderer.height)
        sdl2.SDL_RenderCopy(self.m_renderer, self.m_tex, None, ctypes.byref(dst_rect))
        sdl2.SDL_RenderPresent(self.m_renderer)

    def run(self):
        self.init()
        deltaY = 0
        deltaX = 0
        white_color = FVec4(1.0, 1.0, 1.0, 1.0)
        red_color = FVec4(1.0, 0.0, 0.0, 1.0)
        green_color = FVec4(0.0, 1.0, 0.0, 1.0)
        blue_color = FVec4(0.0, 0.0, 1.0, 1.0)
        while self.m_running:
            x = ctypes.c_int(0)
            y = ctypes.c_int(0)
            mouse_state = sdl2.SDL_GetMouseState(ctypes.byref(x), ctypes.byref(y))
            print(mouse_state)
            self.renderer.clear()
            scalar = 0.2
            # viepport
            self.renderer.use_viewport(0)
            self.renderer.draw_line(FVec2(-1.0, -1.0), FVec2(1.0, 1.0), red_color)
            # 左上视口 (1) - 红色直角三角形
            self.renderer.use_viewport(1)

            self.renderer.draw_triangle(
                FVec2(-0.5, -0.5),  # UV: (0, 0) 左下
                FVec2(-0.5, 0.5),  # UV: (0, 1)  左上
                FVec2(0.5, 0.5),  # UV: (1, 1)   右上
                uv0=FVec2(0.0, 0.0),  # 左下角
                uv1=FVec2(0.0, 1.0),  # 左下角
                uv2=FVec2(1.0, 1.0),  # 右上角
                color0=red_color,
                color1=white_color,
                color2=blue_color,
                fill_color=white_color,
                shader=self.simple_shader,
                attrs={},
            )
            # 第二个三角形（左下、右下、右上）
            self.renderer.draw_triangle(
                FVec2(-0.5, -0.5),  # UV: (0, 0) 左下
                FVec2(0.5, -0.5),  # UV: (1, 0)  右下
                FVec2(0.5, 0.5),  # UV: (1, 1)   右上
                uv0=FVec2(0.0, 0.0),  # 左下角
                uv1=FVec2(1.0, 0.0),  # 右下角
                uv2=FVec2(1.0, 1.0),  # 右上角
                color0=red_color,
                color1=green_color,
                color2=blue_color,
                fill_color=white_color,
                shader=self.simple_shader,
                attrs={},
            )
            # 右上视口 (2) - 蓝色直角梯形
            self.renderer.use_viewport(2)
            blue = FVec4(0.0, 0.0, 1.0, 1.0)
            self.renderer.draw_triangle(
                FVec2(-1.0 * scalar, -1.0 * scalar),
                FVec2(1.0 * scalar, -1.0 * scalar),
                FVec2(1.0 * scalar, 1.0 * scalar),
                fill_color=white_color,
            )
            # 右下视口 (3) - 绿色直角三角形
            self.renderer.use_viewport(3)
            green = FVec4(0.0, 1.0, 0.0, 1.0)
            self.renderer.draw_triangle(
                FVec2(-1.0 * scalar, -1.0 * scalar),
                FVec2(1.0 * scalar, -1.0 * scalar),
                FVec2(1.0 * scalar, 1.0 * scalar),
                fill_color=white_color,
            )

            # 左下视口 (4) - 保持黑色背景
            self.renderer.use_viewport(4)
            self.renderer.draw_triangle(
                FVec2(-1.0 * scalar, -1.0 * scalar),
                FVec2(1.0 * scalar, -1.0 * scalar),
                FVec2(1.0 * scalar, 1.0 * scalar),
                fill_color=white_color,
            )

            self.renderer.swapbuffer()
            self.fps_counter.update()

            self.refresh()
            print(self.fps_counter.fps)
            keyboard_state = sdl2.SDL_GetKeyboardState(None)
            while sdl2.SDL_PollEvent(ctypes.byref(self.m_event), 1) != 0:
                if self.m_event.type == sdl2.SDL_QUIT:
                    self.m_running = False
                    break
                if self.m_event.type == sdl2.SDL_MOUSEBUTTONDOWN:
                    if self.m_event.button.button == sdl2.SDL_BUTTON_LEFT:
                        print(
                            f"鼠标左键点击在: ({self.m_event.button.x}, {self.m_event.button.y})"
                        )
                        self.renderer.wireframe = not self.renderer.wireframe
            if keyboard_state[sdl2.SDL_SCANCODE_W]:
                print("[w]")
                deltaY += 0.01
            if keyboard_state[sdl2.SDL_SCANCODE_S]:
                print("[s]")
                deltaY -= 0.01
            if keyboard_state[sdl2.SDL_SCANCODE_A]:
                print("[a]")
                deltaX -= 0.01
            if keyboard_state[sdl2.SDL_SCANCODE_D]:
                print("[d]")
                deltaX += 0.01
            # sdl2.timer.SDL_Delay(5)
        sdl2.SDL_DestroyTexture(self.m_tex)
        sdl2.SDL_DestroyRenderer(self.m_renderer)
        sdl2.SDL_DestroyWindow(self.m_window)
        sdl2.SDL_Quit()


def main():
    size = (1024, 768)
    renderer = Renderer(*size)
    processor = EngineEventProcessor(renderer)
    processor.run()


if __name__ == "__main__":
    main()
