import pygame
import abc
import enum
from typing import Iterator, Literal, TypedDict, Optional, Union, List, Tuple, Generic, TypeVar, Callable, Sequence, Self, cast
from ..utils.json import load_json
from ..utils.timer import Timer
import os
from pygame.typing import RectLike
import numpy as np
import matplotlib.pyplot as plt
import time
import copy
import functools


PARENT_TYPE = TypeVar("PARENT_TYPE", bound="_CCGUIBase")
OPTIONAL_PARENT_TYPE = TypeVar("OPTIONAL_PARENT_TYPE", bound=Optional["_CCGUIBase"])

# 字体设置的 TypedDict
class FontDict(TypedDict, total=False):
    name: str  # 字体名称，例如 'Arial', 'Courier New'
    size: int  # 字体大小
    bold: bool  # 是否加粗
    italic: bool  # 是否斜体
    underline: bool  # 是否带下划线
    strikethrough: bool  # 是否带删除线

# 图像设置的 TypedDict
class ImageDict(TypedDict, total=False):
    normal_image: str  # 普通状态下的图像路径
    hovered_image: str  # 悬停状态下的图像路径
    selected_image: str  # 选中状态下的图像路径
    disabled_image: str  # 禁用状态下的图像路径
    normal_images: List[str]  # 多图像支持
    hovered_images: List[str]  # 多图像支持
    selected_images: List[str]  # 多图像支持
    disabled_images: List[str]  # 多图像支持
    normal_image_positions: List[Tuple[float, float]]  # 图像位置，按比例
    hovered_image_positions: List[Tuple[float, float]]  # 图像位置，按比例
    selected_image_positions: List[Tuple[float, float]]  # 图像位置，按比例
    disabled_image_positions: List[Tuple[float, float]]  # 图像位置，按比例

# 按钮样式的主 TypedDict
class StyleDict(TypedDict, total=False):
    theme_luminance: Optional[str]  # 主题亮度 'light' 或 'dark'
    global_bg: Optional[Union[str, Tuple[int, int, int]]]  # 全局背景颜色
    # 颜色设置
    normal_bg: Union[str, Tuple[int, int, int]]
    hovered_bg: Union[str, Tuple[int, int, int]]
    disabled_bg: Union[str, Tuple[int, int, int]]
    selected_bg: Union[str, Tuple[int, int, int]]
    active_bg: Union[str, Tuple[int, int, int]]
    normal_text: Union[str, Tuple[int, int, int]]
    hovered_text: Union[str, Tuple[int, int, int]]
    disabled_text: Union[str, Tuple[int, int, int]]
    selected_text: Union[str, Tuple[int, int, int]]
    active_text: Union[str, Tuple[int, int, int]]
    normal_border: Union[str, Tuple[int, int, int]]
    hovered_border: Union[str, Tuple[int, int, int]]
    disabled_border: Union[str, Tuple[int, int, int]]
    selected_border: Union[str, Tuple[int, int, int]]
    active_border: Union[str, Tuple[int, int, int]]
    normal_text_shadow: Optional[Union[str, Tuple[int, int, int]]]
    hovered_text_shadow: Optional[Union[str, Tuple[int, int, int]]]
    disabled_text_shadow: Optional[Union[str, Tuple[int, int, int]]]
    selected_text_shadow: Optional[Union[str, Tuple[int, int, int]]]
    active_text_shadow: Optional[Union[str, Tuple[int, int, int]]]

    # 字体设置
    font: Optional[FontDict]  # 字体设置字典，包含 'name', 'size', 'bold', 'italic', 等

    # 图像设置
    images: Optional[ImageDict]  # 图像设置字典，包含 'normal_image', 'hovered_image', 'selected_image', 'disabled_image', 等

    # 其他样式设置
    misc: Optional[dict]  # 包含 'shape', 'shape_corner_radius', 'border_width', 'shadow_width', 'tool_tip_delay', 'text_horiz_alignment', 'text_vert_alignment', 'text_horiz_alignment_padding', 'text_vert_alignment_padding', 'text_shadow_size', 'text_shadow_offset', 'auto_scale_images' 等键

StyleDictParaType = Optional[Union[StyleDict, str]]

def load_style(style_path: Optional[str] = None) -> dict[str, StyleDict]:
    if style_path is None:
        return load_json(r"src\interface\theme\default.json") # pyright: ignore[reportReturnType]
    elif isinstance(style_path, str):
        return load_json(style_path) # pyright: ignore[reportReturnType]
    else:
        raise ValueError("style must be None, str (file path) or dict")

class CCGUIManager:
    # 单例类
    _instance = None
    def __new__(cls, screen_size:Optional[tuple[int, int]] = None, style:Optional[str] = None):
        if cls._instance is None:
            if screen_size is None:
                raise ValueError("First instantiation requires screen_size")
            else:
                cls._instance = super(CCGUIManager, cls).__new__(cls)
                # 在这里初始化任何你想要的属性
                cls._instance.__initialized = False
        return cls._instance

    def __init__(self, screen_size:Optional[tuple[int, int]] = None, style:Optional[str] = None):
        if not self.__initialized:
            assert screen_size is not None, "First instantiation requires screen_size"
            assert style is not None, "First instantiation requires style file path or None"
            self.screen_size:tuple[int, int] = screen_size

            self.mainscreen:CCGMainScreen = None # pyright: ignore[reportAttributeAccessIssue]

            self.tree_inited = False

            self.all_style:dict[str, StyleDict] = load_style(style)
            self._language = "cn"  # 设置默认语言为中文 'en' 英文 'cn' 中文

            # 管理icons
            self.piece_config = load_json(r"src/service/config/piece.json")
            self.tech_config = load_json(r"src/service/config/tech.json")
            self.piece_icons:dict[tuple[str, int, bool], pygame.Surface] = {}
            self.tech_icons:dict[str, dict[int, pygame.Surface]] = {}
            self.sys_icons:dict[str, dict[int, pygame.Surface]] = {}

            self.last_processing_ui:Sequence[_CCGUIBase] = []

            self._last_screen = pygame.Surface(self.screen_size)
            self._current_time = 0.0

            self.theme_luminance = self.get_style()["theme_luminance"]  # pyright: ignore[reportTypedDictNotRequiredAccess]

            self.__initialized = True

    @property
    def current_time(self):
        return self._current_time

    def get_last_screen(self, rect:Optional[pygame.Rect] = None) -> pygame.Surface:
        if rect is not None:
            rect = rect.clip(self._last_screen.get_rect())
            return self._last_screen.subsurface(rect).copy()
        return self._last_screen

    def set_tree_inited(self):
        self.tree_inited = True
        self.mainscreen = CCGMainScreen()
        self.mainscreen.set_draw_required(find_collide_ui=False)
        self.mainscreen.check_tree_updated()
        # self.mainscreen.check_tree_visibility_updated(True)

    # def traverse_ui(self, 
    #                 root: Optional["_CCGUIBase"] = None, 
    #                 ui: Optional["_CCGUIBase"] = None, 
    #                 step_in_condition:Optional[Callable[["_CCGUIBase"], bool]] = None, 
    #                 return_condition:Optional[Callable[["_CCGUIBase"], bool]] = None):
    #     # step_in_condition 步入条件，如果不符合则不遍历子节点
    #     # return_condition 返回条件，如果不符合则不返回
    #     root = self.mainscreen if root is None else root
    #     ui = root if ui is None else ui

    #     if ui.is_visible() and (step_in_condition is None or step_in_condition(ui)):
    #         if return_condition is None or return_condition(ui):
    #             yield ui
    #         for sub_ui in ui._sub_ui_elements:
    #             if sub_ui.get_hide_for_grand_parent() and sub_ui.parent is not root:
    #                 continue # 截断遍历
    #             yield from self.traverse_ui(root, sub_ui, step_in_condition, return_condition)


    def traverse_ui(
        self,
        root: Optional["_CCGUIBase"] = None,
        ui:   Optional["_CCGUIBase"] = None,
        step_in_condition: Optional[Callable[["_CCGUIBase"], bool]] = None,
        return_condition:  Optional[Callable[["_CCGUIBase"], bool]] = None,
    ) -> Iterator["_CCGUIBase"]:
        """
        迭代整个 UI 树（前序），支持“步入条件”和“返回条件”。
        - 非递归，显式栈，减少生成器/递归开销
        - 快路径：无条件判定时更快
        - 按原顺序遍历（parent -> children）
        """
        root = self.mainscreen if root is None else root
        start = root if ui is None else ui

        # 快路径：没有任何条件，直接遍历
        if step_in_condition is None and return_condition is None:
            stack: List["_CCGUIBase"] = [start]
            append = stack.append
            pop    = stack.pop
            root_ref = root
            while stack:
                node = pop()
                yield node
                # children 原顺序从左到右：栈是后进先出 -> 反向入栈
                subs = node._sub_ui_elements
                for i in range(len(subs) - 1, -1, -1):
                    child = subs[i]
                    # 截断：隐藏且祖先不是 root
                    # 注意：方法查找也有成本，做成局部变量更快；这里保持可读性
                    if child.get_hide_for_grand_parent() and child.parent is not root_ref:
                        continue
                    append(child)
            return

        # 通用路径：带条件判定
        stack: List["_CCGUIBase"] = [start]
        append = stack.append
        pop    = stack.pop
        root_ref = root
        step_cond  = step_in_condition
        ret_cond   = return_condition

        while stack:
            node = pop()

            # step_in_condition：是否遍历子节点
            if step_cond is None or step_cond(node):
                # return_condition：是否产出
                if ret_cond is None or ret_cond(node):
                    yield node

                subs = node._sub_ui_elements
                for i in range(len(subs) - 1, -1, -1):
                    child = subs[i]
                    if child.get_hide_for_grand_parent() and child.parent is not root_ref:
                        continue
                    append(child)

    def get_style(self, style_name:str = "default") -> StyleDict:
        default_style = self.all_style["default"].copy()
        default_style.update(self.all_style.get(style_name, {}))  # 覆盖默认样式
        return default_style

    @property
    def language(self):
        return self._language
    
    @language.setter
    def language(self, lang:str):
        if lang not in ["cn", "en"]:
            raise ValueError("Language must be 'cn' or 'en'")
        self._language = lang

    @property
    def global_bg(self) -> tuple[int, int, int] | pygame.Color:
        bg = self.get_style().get("global_bg", None)
        if bg is None:
            return (0, 0, 0)
        elif isinstance(bg, str):
            return pygame.Color(bg)
        else:
            return bg

    def get_under_mouse(self, mouse_pos: tuple[int, int], 
                        additional_condition_list:Optional[Sequence[Callable[["_CCGUIBase"], bool]]] = None) -> list["_CCGUIBase"]:
        def condition(ui:_CCGUIBase, mouse_pos = mouse_pos) -> bool:
            ok =  ui.is_visible() and ui.is_enabled() and ui.get_abs_rect().collidepoint(mouse_pos)
            return ok

        def additional_condition(ui:_CCGUIBase) -> bool:
            if additional_condition_list is None:
                return True
            for cond in additional_condition_list:
                if not cond(ui):
                    return False
            return True

        under_mouse = []
        for ui in self.traverse_ui(step_in_condition=condition, return_condition=additional_condition):
            if isinstance(ui, CCGMainScreen):
                continue
            if isinstance(ui, MouseCursor):
                continue
            under_mouse.append(ui)
        return under_mouse

    def find_ui(self, pos:Tuple[int, int], margin_ratio:float = 0.0, depth_threshold = 100) -> list["_CCGUIBase"]:
        found_ui = []
        
        for ui in self.traverse_ui():
            if ui.ui_depth > depth_threshold:
                found_ui.append(ui) # 深度超过阈值直接获取
                continue

        under_mouse = self.get_under_mouse(pos)
        under_mouse = [x for x in under_mouse if x not in found_ui] # 排除悬浮的

        if len(under_mouse) == 0:
            return found_ui
        
        under_mouse_top = under_mouse[-1]
        found_ui.extend([under_mouse_top] if under_mouse is not None else [])
        return found_ui

    def process_events(self, event:pygame.event.Event, time_delta: float):
        if event.type in [pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION]:
            ui_relevant:Sequence[_CCGUIBase] = self.find_ui(event.pos, margin_ratio=0.0, depth_threshold = 100)  # 预先找到所有相关的UI元素
            if len(ui_relevant) == 0:
                return
        elif event.type in [pygame.KEYDOWN, pygame.KEYUP, pygame.TEXTINPUT]:
            ui_relevant:Sequence[_CCGUIBase] = [ui for ui in self.traverse_ui() if isinstance(ui, EditableText) and ui.is_visible() and ui.is_enabled()]
        else:
            ui_relevant:Sequence[_CCGUIBase] = []
        # 根据其深度排序
        # max_depth = max([ui.ui_depth for ui in ui_relevant], default=0)
        # ui_relevant = [ui for ui in ui_relevant if ui.ui_depth == max_depth]
        # if MouseCursor._instance not in ui_relevant:
        #     ui_relevant.append(MouseCursor._instance)
        ui_relevant_to_check = list(set(ui_relevant).union(self.last_processing_ui))
        binding_ui_to_check = []
        for ui in ui_relevant_to_check:
            for binding_ui in ui.binding_ui_list:
                if binding_ui not in ui_relevant_to_check:
                    binding_ui_to_check.append(binding_ui)
        ui_relevant_to_check.extend(binding_ui_to_check)

        for ui in ui_relevant_to_check:
            if ui.is_visible() and ui.is_enabled():
                ui.handle_event(event, time_delta)
                for binding_ui in ui.binding_ui_list:
                    binding_ui.handle_event(event, time_delta)
        self.last_processing_ui = ui_relevant

    def response_ui_event(self):
        if self.mainscreen is not None:
            self.mainscreen.response_ui_event()

    def draw_ui(self, screen:pygame.Surface):
        self.mainscreen.draw(screen)
        self._last_screen = screen.copy()
    
    def update_ui(self, new_time: float):
        self._current_time = new_time
        self.mainscreen.update(new_time)

    def _load_icon(self, icon_path, size:Optional[tuple[int, int]] = None) -> pygame.Surface:
        def is_gray(color, tolerance=0):
            """
            color: (r, g, b) 或 (r, g, b, a)
            tolerance: 容差，允许分量之间有一点误差（默认0）
            """
            r, g, b = color[:3]
            return abs(r - g) <= tolerance and abs(r - b) <= tolerance and abs(g - b) <= tolerance

        GRAY_TOLERANCE = 5
        
        if os.path.exists(icon_path) == False:
            icon_path = "assets/sys_icons/default.png"
        icon = pygame.image.load(icon_path).convert_alpha()
        if size is not None:
            icon = pygame.transform.smoothscale(icon, size)
        if self.theme_luminance == "dark":
            arr = pygame.surfarray.pixels3d(icon)
            alpha = pygame.surfarray.pixels_alpha(icon)
            colors = (arr[alpha > 0]).astype(np.int32) # [?, 3]
            gray_mask = (np.abs(colors[:, 0] - colors[:, 1]) < GRAY_TOLERANCE) &\
                        (np.abs(colors[:, 0] - colors[:, 2]) < GRAY_TOLERANCE) &\
                        (np.abs(colors[:, 1] - colors[:, 2]) < GRAY_TOLERANCE) # [?]
            if gray_mask.sum() > gray_mask.size * 0.8: # 超过80%是灰色，认为是灰度图
                # 反色
                arr[:] = 255 - arr
            del arr
        return icon    

    def get_piece_text(self, piece_name:str) -> str:
        return self.piece_config.get(piece_name, {}).get("text", {}).get(self.language, "???")

    def load_piece_icon(self, piece_name:str, scale:int = 40, first_mover = True) -> pygame.Surface:
        """加载棋子图标"""
        key = (piece_name, scale, first_mover)
        if key in self.piece_icons:
            return self.piece_icons[key]

        _color = "white" if first_mover else "black"

        icon_path = self.piece_config.get(piece_name, {}).get("icon", "assets/piece_icons/default.png")
        icon_path = icon_path + f"-{_color}.png"
        if os.path.exists(icon_path) == False:
            icon_path = "assets/piece_icons/default-{}.png".format(_color)
            # key = ("default", scale, first_mover)

        self.piece_icons[key] = self._load_icon(icon_path, size=(scale, scale))
        return self.piece_icons[key]

    def load_sys_icon(self, icon_name:str, scale:int = 40) -> pygame.Surface:
        """加载系统图标"""
        if icon_name in self.sys_icons and scale in self.sys_icons[icon_name]:
            return self.sys_icons[icon_name][scale]
        icon_path = f"assets/sys_icons/{icon_name}.png"
        self.sys_icons.setdefault(icon_name, {})[scale] = self._load_icon(icon_path, size=(scale, scale))
        return self.sys_icons[icon_name][scale]


class Animation(Generic[PARENT_TYPE]):
    READY = 0
    RUNNING = 1
    FINISHED = 2
    def __init__(self, ui:PARENT_TYPE, duration:float) -> None:
        self.ui:PARENT_TYPE = ui
        self.duration = duration
        self._state = self.READY

        self.start_time = 0.0
        self.t_since_start = 0.0
        self.t = 0.0

        self.extra_start_callbacks:List[Callable[[Self], None]] = []
        self.extra_finish_callbacks:List[Callable[[Self], None]] = []

        self.superimposed_animations:List[Animation] = []

    def add_extra_start_callback(self, callback:Callable[[Self], None]):
        self.extra_start_callbacks.append(callback)

    def add_extra_finish_callback(self, callback:Callable[[Self], None]):
        self.extra_finish_callbacks.append(callback)

    def add_superimposed_animation(self, anim:"Animation"):
        self.superimposed_animations.append(anim)

    def start(self, time:float):
        if self._state != self.READY:
            return
        self._state = self.RUNNING
        self.start_time = time
        self.start_callback()
        for callback in self.extra_start_callbacks:
            callback(self)

    def update_ui(self, t_since_start:float):
        pass

    @property
    def state(self):
        if self._state == self.READY:
            return self.READY
        else:
            if self.t_since_start >= self.duration:
                self._state = self.FINISHED
            else:
                self._state = self.RUNNING
        return self._state

    def update(self, new_time:float):
        if self.state == self.READY:
            self.start(new_time)
        self.t = new_time
        self.t_since_start = new_time - self.start_time
        if self.state == self.FINISHED:
            # 结束动画
            self.update_ui(self.duration)
            self.ui.set_draw_required(force=True)
            self.finish_callback()
            for callback in self.extra_finish_callbacks:
                callback(self)
        else:
            self.update_ui(self.t_since_start)
            self.ui.set_draw_required(force=True)
        
        for anim in self.superimposed_animations:
            anim.update(new_time)

    def animation_draw(self, screen:pygame.Surface):
        self._animation_draw(screen)
        for anim in self.superimposed_animations:
            anim.animation_draw(screen)

    def _animation_draw(self, screen:pygame.Surface):
        # 直接绘制
        self.ui.static_draw(screen)

    def start_callback(self):
        pass

    def finish_callback(self):
        pass

    @staticmethod
    def overwrite_region_with_color(surface: pygame.Surface, x, y, rgba:np.ndarray):
        """直接覆盖指定区域的像素值"""
        assert surface.get_bitsize() == 32, "必须是 32-bit 带 alpha 的 Surface"
        assert isinstance(rgba, np.ndarray) and rgba.shape[-1] == 4, "rgba 必须是形状为 (..., 4) 的 numpy 数组"
        arr_rgb = pygame.surfarray.pixels3d(surface)     # (W, H, 3)
        arr_alpha = pygame.surfarray.pixels_alpha(surface)  # (W, H)
    
        w = rgba.shape[0]
        h = rgba.shape[1]
        W = surface.get_width()
        H = surface.get_height()
        w = min(w, W - x)
        h = min(h, H - y)

        # ⚠ 注意：surfarray 的 shape 是 [W, H]，不是 [H, W]！
        arr_rgb[x:x+w, y:y+h, :] = rgba[0:w, 0:h, 0:3]  # R,G,B
        arr_alpha[x:x+w, y:y+h] = rgba[0:w, 0:h, 3]  # A

        del arr_rgb, arr_alpha  # 释放锁定状态

class PathAnimation(Animation[PARENT_TYPE], Generic[PARENT_TYPE]):
    ACC_TIME_RATIO = 0.4  # 加速时间占总时间的比例
    DEC_TIME_RATIO = 0.4  # 减速时间占总时间的比例
    TIME_STEP_NUM = 100  # 插补点数量
    def __init__(self, ui: PARENT_TYPE, duration:float, path:np.ndarray|list[np.ndarray]|list[tuple[int, int]]) -> None:
        super().__init__(ui, duration)
        self.path = np.array(path)
        assert self.path.ndim == 2 and self.path.shape[1] == 2, "Path must be a 2D array with shape (N, 2)"

        self.duration = duration

        self.time_interpolation = self.calc_time_interpolation()

    def calc_time_interpolation(self):
        # path: (M, D)
        path = np.asarray(self.path, dtype=float)
        assert path.ndim == 2 and path.shape[0] >= 2, "path 至少包含两个点"

        # ---- 路径几何量（向量化）----
        seg_vecs = path[1:] - path[:-1]                      # (M-1, D)
        seg_len  = np.linalg.norm(seg_vecs, axis=1)          # (M-1,)
        total_len = seg_len.sum()
        if total_len == 0:
            # 路径退化：所有点相同，直接返回重复点
            inter_pos = np.round(np.repeat(path[:1], self.TIME_STEP_NUM + 1, axis=0), 0).astype(int)
            return inter_pos

        cum_len = np.cumsum(seg_len)                         # (M-1,)
        cum_len_prev = np.concatenate([[0.0], cum_len[:-1]]) # (M-1,)

        # ---- 时间轴（向量化）----
        T = float(self.duration)
        acc_time = T * float(self.ACC_TIME_RATIO)
        dec_time = T * float(self.DEC_TIME_RATIO)
        # 避免极端参数导致除零
        acc_time = max(acc_time, 1e-12)
        dec_time = max(dec_time, 1e-12)

        # 最大速度与三段累计弧长
        v_max = total_len / (T - 0.5 * (acc_time + dec_time))
        acc_len = 0.5 * v_max * acc_time
        dec_len = 0.5 * v_max * dec_time
        uni_len = total_len - acc_len - dec_len

        # ---- 计算 s(t)（向量化）----
        t = np.linspace(0.0, T, self.TIME_STEP_NUM + 1)      # (N,)
        mask_acc = t < acc_time
        mask_dec = t > (T - dec_time)
        mask_uni = ~(mask_acc | mask_dec)

        s = np.empty_like(t)
        # 加速段：0.5 * (v_max / acc_time) * t^2
        s[mask_acc] = 0.5 * v_max * (t[mask_acc] ** 2) / acc_time
        # 匀速段：acc_len + v_max * (t - acc_time)
        s[mask_uni] = acc_len + v_max * (t[mask_uni] - acc_time)
        # 减速段：acc_len + uni_len + v_max * t_dec * (1 - 0.5 * t_dec / dec_time)
        t_dec = t[mask_dec] - (T - dec_time)
        s[mask_dec] = acc_len + uni_len + v_max * t_dec * (1.0 - 0.5 * t_dec / dec_time)

        # 数值稳定：落在 [0, total_len]
        s = np.clip(s, 0.0, total_len)

        # ---- s -> 段索引（向量化）----
        # idx in [0, M-2]，右开区间使恰好等于 cum_len 的 s 落到下一段
        idx = np.searchsorted(cum_len, s, side='right')
        idx = np.clip(idx, 0, seg_len.shape[0] - 1)          # (N,)

        # 对应段的累计前缀与长度
        seg_len_idx = seg_len[idx]                           # (N,)
        cum_prev_idx = cum_len_prev[idx]                     # (N,)

        # 段内比例
        with np.errstate(divide='ignore', invalid='ignore'):
            ratio = (s - cum_prev_idx) / np.maximum(seg_len_idx, 1e-12)
        ratio = ratio[:, None]                               # (N,1)

        # ---- 线性插值（向量化）----
        start_pos = path[idx]                                # (N, D)
        end_pos   = path[np.minimum(idx + 1, path.shape[0] - 1)]  # (N, D)
        inter_pos = start_pos + (end_pos - start_pos) * ratio # (N, D)

        # 与原实现一致：四舍五入并转 int
        inter_pos = np.round(inter_pos, 0).astype(int)
        return inter_pos

    def update_ui(self, delta_time:float):
        time_ratio = min(max(delta_time / self.duration, 0), 1)
        index = min(int(time_ratio * self.TIME_STEP_NUM), self.TIME_STEP_NUM - 1)
        pos = self.time_interpolation[index] # 直接取最近的插补点
        
        self.ui.set_pos(pos)

class ChangeVisibilityAnimation(Animation[PARENT_TYPE], Generic[PARENT_TYPE]):
    def __init__(self, ui: PARENT_TYPE, duration: float, disappear: bool = True, auto_change_visibility: bool = True) -> None:
        super().__init__(ui, duration)
        self._source:Optional[pygame.Surface] = None
        self.disappear = disappear
        self.auto_change_visibility = auto_change_visibility
        self.auto_remove = False

    def get_auto_remove(self) -> bool:
        return self.auto_remove

    def set_auto_remove(self, auto_remove:bool = True):
        self.auto_remove = auto_remove

    def get_source(self) -> Optional[pygame.Surface]:
        return self._source

    def set_source(self, screen: pygame.Surface):
        self._source = screen

    def start_callback(self):
        super().start_callback()
        # 可在此做额外初始化
        if not self.disappear:
            # 显示
            if self.auto_change_visibility:
                self.ui.show()
                self.ui.set_draw_required()
        else:
            # 隐藏
            if isinstance(self.ui.parent, CCGUIBBackground):
                self.ui.parent.calc_background(self.ui)

        screen = pygame.Surface(self.ui.rect.size).convert_alpha()
        screen.fill((0, 0, 0, 0))
        self.ui.set_draw_required(force=True)
        self.ui.static_draw(screen)
        self.set_source(screen)
    
    def finish_callback(self):
        if self.auto_remove:
            self.ui.remove()
        else:
            if self.auto_change_visibility and self.disappear:
                self.ui.hide()

            self.ui.set_draw_required()
        return super().finish_callback()

# 溶解消失/出现动画
class DissolveDownAnimation(ChangeVisibilityAnimation[PARENT_TYPE], Generic[PARENT_TYPE]):
    stage_2_cache = {}
    
    def __init__(
        self,
        ui: PARENT_TYPE,
        duration: float,
        cell_size: int = 40,
        N: int = 5,  # 梯级跨度参数
        disappear: bool = True,
        auto_change_visibility: bool = True,
    ) -> None:
        super().__init__(ui, duration, disappear, auto_change_visibility)
        self.top_left = (0, 0)
        self.cell_size = cell_size
        self.N = max(1, int(N))

        last_surface = ui.ui_manager.get_last_screen(ui.get_abs_rect())
        self.set_source(last_surface)

    # ---- 生命周期回调 ----
    def start_callback(self):
        super().start_callback()
        source = self.get_source()
        assert source is not None
        self._ensure_precomputed()
        # self._build_grid(source)

    def finish_callback(self):
        # 结束时可回调
        super().finish_callback()

    # ---- 基类每帧调用：记录当前已过时间（相对动画起点）----
    def update_ui(self, delta_time: float):
        self.ui.set_draw_required()

    def set_source(self, surface: pygame.Surface):
        """设置源图，并把像素转成 (H,W,...) 存到 numpy 中。"""
        super().set_source(surface)

        self._source = surface.convert_alpha()
        H, W = self._source.get_height(), self._source.get_width()
        self.H, self.W = H, W
        self.HN = (H + self.cell_size - 1) // self.cell_size
        self.WN = (W + self.cell_size - 1) // self.cell_size

        # 拿像素：注意 surfarray 的维度是 (W,H,...)，统一转为 (H,W,...)
        rgb_wh3 = pygame.surfarray.pixels3d(self._source).copy()          # (W,H,3)
        a_wh   = pygame.surfarray.pixels_alpha(self._source).copy()       # (W,H)
        self.rgb_source   = rgb_wh3.swapaxes(0, 1)                         # (H,W,3)
        self.alpha_source = a_wh.swapaxes(0, 1)                            # (H,W)
        self.rgba_source  = np.dstack([self.rgb_source, self.alpha_source])# (H,W,4)

        self._precomputed_ready = False  # 尺寸可能变更，需要重建

    def get_source(self) -> Optional[pygame.Surface]:
        return self._source

    def _build_grid(self, source: pygame.Surface):
        """计算每行的起始偏移 & t_cell"""
        pass

    def _ensure_precomputed(self):
        if self._precomputed_ready:
            return

        HN = self.HN
        self.t_cell = self.duration / (max(1, HN) + self.N) * self.N
        self.row_offsets = np.array([r * (self.t_cell / self.N) for r in range(HN)], dtype=np.float32)

        H, W, cs = self.H, self.W, self.cell_size
        HN, WN = self.HN, self.WN

        # 行/列索引 & 单格内局部坐标 (用于广播)
        ys = np.arange(H, dtype=np.int32)
        xs = np.arange(W, dtype=np.int32)
        self.row_idx_y = np.minimum(ys // cs, HN - 1)        # (H,)
        self.col_idx_x = np.minimum(xs // cs, WN - 1)        # (W,)
        self.local_y   = ys % cs                              # (H,)
        self.local_x   = xs % cs                              # (W,)

        # 单格模板（0..1）：中心→边的归一化半径
        if cs % 2 == 0:
            _seq = np.concatenate([np.arange(cs//2), np.arange(cs//2)[::-1]])  # (cs,)
        else:
            _seq = np.concatenate([np.arange(cs//2+1), np.arange(cs//2)[::-1]])  # (cs,)
        yy, xx = np.meshgrid(_seq, _seq, indexing='ij')
        # cy, cx = (cs - 1) / 2.0, (cs - 1) / 2.0
        # dist_template = np.sqrt((yy - cy)**2 + (xx - cx)**2)
        dist_template = np.minimum(yy, xx).astype(np.float32)  # (cs, cs)
        dist_template = (dist_template / (dist_template.max() + 1e-12))

        # 映射为整图 (H,W)
        self.dist_map = dist_template[self.local_y[:, None], self.local_x[None, :]]  # (H,W), float32

        # 预分配缓冲 (H,W,..)
        self.not_started_mask = np.zeros((H, W), dtype=bool)
        self.stage1_mask  = np.zeros((H, W), dtype=bool)
        self.stage2_mask  = np.zeros((H, W), dtype=bool)
        self.alpha_buf    = np.zeros((H, W), dtype=np.uint8)
        self.rgba_anim    = np.zeros((H, W, 4), dtype=np.uint8)
        self.rgba_src_msk = np.zeros((H, W, 4), dtype=np.uint8)
        self.rgba_out     = np.zeros((H, W, 4), dtype=np.uint8)
        self.tmp16        = np.zeros((H, W, 4), dtype=np.uint16)

        # 固定的离屏 Surface（不获取像素视图！）
        self.blit_surface = pygame.Surface((W, H), flags=pygame.SRCALPHA, depth=32)

        self._precomputed_ready = True

    def _draw_numpy(self, screen: pygame.Surface, tau_row_clamped: np.ndarray, t_cell: float, fade_ratio=0.5):
        """
        按“网格行”分块计算并逐行 blit。
        所有 numpy 缓冲仍保持 (H, W, ...)；这里只对 y0:y1 做切片。
        """
        H, W, cs = self.H, self.W, self.cell_size
        HN = self.HN
        fade_end_ratio = float(fade_ratio)  # 阶段一占比（相对于 t_cell），你上面传的是 0.5

        # 可选：专用一个行缓冲，最大高度为 cell_size，最后一行可能更短，使用 [:h_row] 片段即可
        row_rgba = np.zeros((cs, W, 4), dtype=np.uint8)

        # 行循环（每个网格行 r 的时间相位一致）
        for r in range(HN):
            y0 = r * cs
            y1 = min((r + 1) * cs, H)
            h_row = y1 - y0
            if h_row <= 0:
                continue

            # 当前行的 tau / 归一化
            tau = float(tau_row_clamped[r])              # [0, t_cell]
            if tau <= 0.0:
                # 尚未开始 → 直接 blit 原图这一行
                # 直接从 self.rgba_source 切出行片段 (h_row, W, 4)
                rgba_row = self.rgba_source[y0:y1, :, :]
                # 写入一张行 surface → 立刻 blit
                row_surf = pygame.Surface((W, h_row), flags=pygame.SRCALPHA, depth=32)
                # 写视图（注意 surfarray 是 (W,H,...)）
                rgb_view = pygame.surfarray.pixels3d(row_surf)
                a_view   = pygame.surfarray.pixels_alpha(row_surf)
                try:
                    rgb_view[:, :, 0] = rgba_row[..., 0].T
                    rgb_view[:, :, 1] = rgba_row[..., 1].T
                    rgb_view[:, :, 2] = rgba_row[..., 2].T
                    a_view[:, :]      = rgba_row[..., 3].T
                finally:
                    del rgb_view, a_view
                screen.blit(row_surf, (0, y0))
                continue
            if tau >= t_cell:
                continue  # 已结束，跳过

            # 行级归一化
            tau_norm = tau / t_cell                                     # 0..1
            stage1   = (tau_norm < fade_end_ratio)                      # bool
            # 注意：not_started 已被 tau<=0 捕获，这里就不单独处理了

            # 取出当前行的各种切片
            alpha_src_row = self.alpha_source[y0:y1, :]                  # (h_row, W)  uint8
            rgba_src_row  = self.rgba_source[y0:y1, :, :]                # (h_row, W, 4)
            dist_row      = self.dist_map[y0:y1, :]                      # (h_row, W)  float32

            if stage1:
                # -------- 阶段一：白色叠加在原图上（整行） --------
                # alpha = min(alpha_source, alpha_stage1_const)
                alpha_stage1 = int(np.clip((tau_norm / max(fade_end_ratio, 1e-12)) * 255.0, 0.0, 255.0))
                # 生成 anim 行（白色 + alpha）
                row_rgba[:h_row, :, :3].fill(255)
                # min(alpha_src_row, alpha_stage1) → 写到 anim alpha
                row_rgba[:h_row, :, 3] = np.minimum(alpha_src_row, alpha_stage1, out=row_rgba[:h_row, :, 3])

                # 与原图做 alpha blend（仅本行）
                # fg = anim 行，bg = 原图行
                fg = row_rgba[:h_row, :, :]            # (h_row, W, 4)
                bg = rgba_src_row
                # —— 快速 alpha blend（Porter–Duff over）
                fg_f = fg.astype(np.float32, copy=False)
                bg_f = bg.astype(np.float32, copy=False)
                a_f  = fg_f[..., 3:4] * (1.0 / 255.0)
                a_b  = bg_f[..., 3:4] * (1.0 / 255.0)
                out_a = a_f + a_b * (1.0 - a_f)
                num   = fg_f[..., :3] * a_f + bg_f[..., :3] * a_b * (1.0 - a_f)

                # 安全除法
                mask = out_a > 1e-6
                out_rgb = np.zeros_like(fg_f[..., :3])
                m3 = np.repeat(mask, 3, axis=2)
                out_rgb[m3] = num[m3] / out_a[mask].repeat(3)

                row_rgba[:h_row, :, :3] = np.clip(out_rgb, 0.0, 255).astype(np.uint8)
                row_rgba[:h_row, :, 3]  = np.clip(out_a[..., 0] * 255.0, 0.0, 255.0).astype(np.uint8)

            else:
                # -------- 阶段二：白色动画（中心不透明，向外透明边，或根据阈值） --------
                # 归一化到阶段二的 0..1
                stage2_norm = (tau_norm - fade_end_ratio) / max(1.0 - fade_end_ratio, 1e-12)
                k = (int(stage2_norm / 0.01), alpha_src_row.shape[0], W)
                if k in self.stage_2_cache:
                    cached = self.stage_2_cache[k]          # (h_row, W, 4) 或 (cs, W, 4)
                    # row_rgba[:h_row, :, :] = cached[:h_row]  # 拷贝到行缓冲，后续怎么改都不会影响缓存
                    alpha_row = cached[:h_row]
                else:
                    # 透明边框参数
                    transparent_border_ratio = 0.2
                    reserve_dist_map = dist_row * (1 - transparent_border_ratio)

                    alpha_row = np.minimum(reserve_dist_map, stage2_norm)
                    alpha_row = np.maximum(alpha_row, stage2_norm - transparent_border_ratio)
                    alpha_row = (alpha_row - (stage2_norm - transparent_border_ratio)) / (transparent_border_ratio) # 归一化到 0..1
                    alpha_row = np.clip(alpha_row * 255.0, 0.0, 255.0).astype(np.uint8, copy=False)  # (h_row, W)

                    self.stage_2_cache[k] = alpha_row.copy()

                # # 生成 anim 行（白 + alpha=min(alpha_src_row, alpha_row)）
                row_rgba[:h_row, :, :3].fill(255)
                row_rgba[:h_row, :, 3] = np.minimum(alpha_src_row, alpha_row, out=row_rgba[:h_row, :, 3])


                # 缓存


            # —— 把 row_rgba[:h_row] 写入一张行 surface 并 blit —— #
            row_surf = pygame.Surface((W, h_row), flags=pygame.SRCALPHA, depth=32)
            rgb_view = pygame.surfarray.pixels3d(row_surf)
            a_view   = pygame.surfarray.pixels_alpha(row_surf)
            try:
                rgb_view[:, :, 0] = row_rgba[:h_row, :, 0].T
                rgb_view[:, :, 1] = row_rgba[:h_row, :, 1].T
                rgb_view[:, :, 2] = row_rgba[:h_row, :, 2].T
                a_view[:, :]      = row_rgba[:h_row, :, 3].T
            finally:
                del rgb_view, a_view
            screen.blit(row_surf, (0, y0))

    # ---------------- 对外绘制入口（供引擎调用） ----------------
    def animation_draw(self, screen: pygame.Surface):
        if self.state == self.READY:
            return

        src = self.get_source()
        if src is None:
            return

        t = self.t_since_start
        t_cell = self.t_cell

        # 行时序（上到下阶梯推进）
        if self.disappear:
            tau_row = t - self.row_offsets        # (HN,)
        else:
            tau_row = (self.duration - t) - self.row_offsets

        # tau_row_clamped = np.clip(tau_row, 0.0, t_cell).astype(np.float32, copy=False)
        # start = time.perf_counter()
        self._draw_numpy(screen, tau_row, t_cell, fade_ratio=0.3)
        # print(f"DissolveDownAnimation _draw_numpy time: {time.perf_counter() - start:.4f} s")

class DissolveSwicthAnimation(ChangeVisibilityAnimation[PARENT_TYPE], Generic[PARENT_TYPE]):
    pass

# 闪烁消失/出现动画
class FlashAnimation(ChangeVisibilityAnimation[PARENT_TYPE], Generic[PARENT_TYPE]):
    """
    Flash 动画：
    - 0%~20%：原图上白色叠加，从 0 -> 255 alpha。
    - 20%~60%：透明底 + 居中白色矩形，水平收缩到 10%W。
    - 60%~100%：透明底 + 居中白色矩形，竖直收缩到 0（完全透明）。
    """
    def __init__(
        self,
        ui: PARENT_TYPE,
        duration: float,
        disappear: bool = True,  # True 消失，False 出现
        auto_change_visibility: bool = True,
    ) -> None:
        super().__init__(ui, duration, disappear, auto_change_visibility)
        
        last_surface = ui.ui_manager.get_last_screen(ui.get_abs_rect())
        self.color = (255 - self.ui.ui_manager.global_bg[0], 
                      255 - self.ui.ui_manager.global_bg[1], 
                      255 - self.ui.ui_manager.global_bg[2])
        self.disappear = disappear

        self.set_source(last_surface)
        self.min_width = 10
        self.min_width_ratio = self.min_width / max(1, self.ui.rect.width)
        self.min_width_ratio = min(0.01, self.min_width / max(1, self.ui.rect.width))

        # 三段时长
        self.t1 = 0.4 * duration
        self.t2 = 0.3 * duration
        self.t3 = 0.3 * duration

    def set_source(self, source:pygame.Surface):
        super().set_source(source)
        self._source = source.convert_alpha()
        self.w, self.h = self._source.get_size()
        self.work = pygame.Surface((self.w, self.h), flags=pygame.SRCALPHA)
        self.work.fill((0, 0, 0, 0))  # 全透明
        self._white_full = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        self._white_full.fill((*self.color, 255))

        _source_alpha = pygame.surfarray.pixels_alpha(self._source)
        self._source_alpha = _source_alpha.copy().T
        del _source_alpha  # 释放锁定

        _source_rgb = pygame.surfarray.pixels3d(self._source)
        self._source_rgb = _source_rgb.copy().T
        del _source_rgb  # 释放锁定

    def update_ui(self, delta_time: float):
        self.ui.set_draw_required()

    def _draw_white_rect_centered(self, surface: pygame.Surface, w_draw: int, h_draw: int):
        """在 surface(透明底) 中心绘制指定尺寸的不透明白色矩形。"""
        if w_draw <= 0 or h_draw <= 0:
            return
        x0 = (self.w - w_draw) // 2
        y0 = (self.h - h_draw) // 2

        wsurf_array = np.zeros((self.h, self.w, 4), dtype=np.uint8)  # 全透明
        wsurf_array[y0:y0+h_draw, x0:x0+w_draw, :] = [*self.color, 255]  # 不透明白

        wsurf_array[..., 3] = np.min(np.stack([self._source_alpha, wsurf_array[..., 3]]), axis = 0)  # 保留原图的 alpha 通道

        wsurf = pygame.image.frombuffer(wsurf_array.tobytes(), (self.w, self.h), "RGBA").convert_alpha()
        surface.blit(wsurf, (0, 0))

    # 放在类里（方法上面任意位置）
    @staticmethod
    def _ease_out_quad(u: float) -> float:
        # clamp 到 [0,1] 并做二次 ease-out：先快后慢
        if u <= 0.0: return 0.0
        if u >= 1.0: return 1.0
        return 1.0 - (1.0 - u) * (1.0 - u)

    def _animation_draw(self, screen: pygame.Surface):
        source = self.get_source()
        if self.state == self.READY or source is None:
            return
        
        if self.disappear:
            t = self.t_since_start
        else:
            t = self.duration - self.t_since_start
        # 阶段 1：0 ~ t1 渐白（叠加在原图上）
        if t <= self.t1:
            p = 0.0 if self.t1 <= 0 else (t / self.t1)  # 0..1
            # 先画原图
            screen.blit(source, (0, 0))
            # 再叠加白色
            wsurf_array = np.zeros((self.h, self.w, 4), dtype=np.uint8)  # 全透明
            wsurf_array[..., :3] = 255
            wsurf_array[..., 3] = np.min(np.stack([self._source_alpha, np.clip(wsurf_array[..., 3], int(p * 255), 255)]), axis = 0)  # 保留原图的 alpha 通道
            wsurf = pygame.image.frombuffer(wsurf_array.tobytes(), (self.w, self.h), "RGBA").convert_alpha()

            # tmp = self._white_full.copy()
            # tmp.set_alpha(int(p * 255))
            screen.blit(wsurf, (0, 0))
            return

        # 阶段 2：t1 ~ t1+t2 水平收缩（覆盖：透明底 + 居中白块）
        if t <= self.t1 + self.t2:
            lin_q = (t - self.t1) / self.t2            # 线性 0..1
            q = self._ease_out_quad(lin_q)             # 二次 ease-out 0..1

            # 宽度从 W 逐渐收缩到 min_width_ratio * W，使用 q 做插值（先快后慢）
            target_ratio = self.min_width_ratio        # 例如 0.10
            cur_ratio = 1.0 - (1.0 - target_ratio) * q # 1 -> target_ratio
            w_draw = max(1, int(round(self.w * cur_ratio)))
            h_draw = self.h

            # 透明底+中心白块（覆盖，不画原图）
            self.work.fill((0, 0, 0, 0))
            # _source = self.get_source().copy() # type: ignore[reportOptionalMemberAccess]
            self._draw_white_rect_centered(self.work, w_draw, h_draw)
            screen.blit(self.work, (0, 0))
            return

        # —— 阶段 3：t1+t2 ~ 总时长 竖直收缩到 0（覆盖：透明底 + 居中白块）
        lin_r = (t - (self.t1 + self.t2)) / max(self.t3, 1e-12)  # 线性 0..1
        r = self._ease_out_quad(lin_r)                           # 二次 ease-out 0..1

        w_draw = max(1, int(round(self.w * self.min_width_ratio)))   # 固定为最小宽度
        # 高度从 H -> 0，用 r 控制（先快后慢）
        h_draw = max(1, int(round(self.h * (1.0 - r))))              # 1 -> 0

        if h_draw == 0:
            return

        self.work.fill((0, 0, 0, 0))
        self._draw_white_rect_centered(self.work, w_draw, h_draw)
        screen.blit(self.work, (0, 0))

class FlashMoveAnimation(Animation[PARENT_TYPE], Generic[PARENT_TYPE]):
    def __init__(self, ui: PARENT_TYPE, duration:float, dest:np.ndarray|tuple[int, int]) -> None:
        super().__init__(ui, duration)
        self.dest = np.squeeze(np.array(dest))
        assert self.dest.ndim == 1 and self.dest.shape[0] == 2, "Dest must be a 1D array with shape (2,)"

        self.duration = duration

        self.disappear_duration = duration * 0.5
        self.disappear_duration = duration * 0.5

        self.flash_disappear = FlashAnimation(ui, self.disappear_duration, disappear=True)
        self.flash_appear = FlashAnimation(ui, self.disappear_duration, disappear=False)

        # self.flash_disappear.finish_callback = lambda : self.ui.set_pos(self.dest)
        self.to_reset_appear_source = False

    def update_ui(self, delta_time: float):
        self.ui.set_draw_required()

    def start(self, time: float = 0):
        super().start(time)
        self.flash_disappear.start(time)

    def finish_callback(self):
        super().finish_callback()

    def _animation_draw(self, screen: pygame.Surface):
        if self.t_since_start <= self.disappear_duration:
            # 只画消失动画
            self.flash_disappear.update(self.t)
            self.flash_disappear._animation_draw(screen)
            return
        elif self.t_since_start >= self.disappear_duration:
            # 只画出现动画
            # if self.to_reset_appear_source:
            #     self.ui.set_state(self.ui.STATE_NORMAL, recursion=True)
            #     self.ui.static_draw(screen)
            #     self.flash_appear.set_source(screen)
            #     self.to_reset_appear_source = False
            # if self.flash_appear.state == FlashAnimation.READY:
            # self.ui.set_pos(self.dest)
            # self.to_reset_appear_source = True
            # self.flash_appear.update(self.t)
            # self.flash_appear.animation_draw(screen)
            if self.flash_appear.state == FlashAnimation.READY:
                self.ui.set_pos(self.dest)
            else:
                self.flash_appear._animation_draw(screen)

            self.flash_appear.update(self.t)

            return


class _CCGUIBase(abc.ABC, Generic[OPTIONAL_PARENT_TYPE]):
    STATE_DISABLED = -1
    STATE_NORMAL = 0
    STATE_HOVERED = 1
    STATE_PRESSED = 2

    instances_by_class:dict[type["_CCGUIBase"], dict[str, "_CCGUIBase"]] = {}
    instances_by_class_count:dict[type["_CCGUIBase"], int] = {}

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)

        orig_init = cls.__init__

        # 避免重复包装（比如被多次继承/多次进入）
        if getattr(orig_init, "__wrapped_postinit__", False):
            return

        @functools.wraps(orig_init)
        def _init_wrapper(self, *args, **kw):
            # 进入一层 __init__
            depth = getattr(self, "_postinit_depth", 0)
            setattr(self, "_postinit_depth", depth + 1)
            try:
                orig_init(self, *args, **kw)
            finally:
                # 退出一层 __init__
                depth = getattr(self, "_postinit_depth", 1) - 1
                setattr(self, "_postinit_depth", depth)
                # 所有 __init__ 都结束时只调用一次
                if depth == 0:
                    # 可选：清理这个属性
                    try:
                        delattr(self, "_postinit_depth")
                    except Exception:
                        pass
                    self._post_init()

        _init_wrapper.__wrapped_postinit__ = True # type: ignore 
        cls.__init__ = _init_wrapper

    def _post_init(self):
        """基类钩子：子类可覆盖。整个 __init__ 链完成后只调用一次。"""
        self._inited = True

    @property
    def inited(self) -> bool:
        return getattr(self, "_inited", False)

    def __new__(cls, *args, **kwargs):
        instance = super(_CCGUIBase, cls).__new__(cls)
        if cls not in cls.instances_by_class:
            cls.instances_by_class[cls] = {}
            cls.instances_by_class_count[cls] = 0

        if hasattr(instance, "ui_name"):
            delattr(instance, "ui_name")
        instance.ui_name = f"{cls.__name__}_{cls.instances_by_class_count[cls]}"

        assert instance.ui_name not in cls.instances_by_class[cls], f"UI name conflict: {instance.ui_name}"
        cls.instances_by_class[cls].update({instance.ui_name: instance})
        cls.instances_by_class_count[cls] += 1

        # 清理已删除的实例
        if CCGUIManager().tree_inited:
            to_remove = []
            for ck, istc_dict in cls.instances_by_class.items():
                for n, v in istc_dict.items():
                    if v == instance:
                        continue # 不考虑正在创建的示例
                    if v.parent is None and not isinstance(v, CCGMainScreen):
                        to_remove.append((ck, n))
            for ck, n in to_remove:
                del cls.instances_by_class[ck][n]

        instance._inited = False

        return instance

    @classmethod
    def _reset_ui_name(cls, type:type["_CCGUIBase"]):
        for k, v in cls.instances_by_class[type].items():
            if hasattr(v, "ui_name"):
                delattr(v, "ui_name")
            v.ui_name = k

    def __setattr__(self, name: str, value) -> None:
        if name == "ui_name":
            if hasattr(self, 'ui_name') and self.ui_name != "":
                # print("ui_name is read-only after initialization")
                pass
                return
        return super().__setattr__(name, value)

    def copy(self) -> Self:
        assert not isinstance(self, CCGMainScreen), "Cannot copy the main screen"   
        assert self.parent is not None, "Cannot copy a UI element without a parent"
            
        cls = self.__class__
        new_instance = cls.__new__(cls)
        cls.__init__(new_instance, self.parent, self.rect.copy())

        return new_instance

    def __init__(self, parent: Optional["_CCGUIBase"], rect: Optional[RectLike]):
        self.ui_name = "" if not hasattr(self, 'ui_name') else self.ui_name

        self.ui_manager = CCGUIManager()

        if rect is None:
            self.rect = pygame.Rect(0, 0, self.ui_manager.screen_size[0], self.ui_manager.screen_size[1])
        elif isinstance(rect, pygame.Rect):
            self.rect = rect
        elif isinstance(rect, (list, tuple, np.ndarray)):
            assert len(rect) == 4, "rect must be (x, y, width, height)"
            rect_list:Sequence[int|float] = list(rect) # type: ignore[reportGeneralTypeIssues]
            self.rect = pygame.Rect(int(rect_list[0]), int(rect_list[1]), int(rect_list[2]), int(rect_list[3]))
        else:
            raise ValueError("rect must be pygame.Rect or tuple/list/ndarray")

        self._last_related_rect:Optional[pygame.Rect] = None
        self._last_collide_ui_list:list[_CCGUIBase] = []

        self.tree_updated = True
        self.tree_visibility_updated = True
        self._sub_ui_elements: list[_CCGUIBase] = []
        self._binding_ui_list: list[tuple[type[_CCGUIBase], str]] = []

        if parent is not None and not isinstance(parent, _CCGUIBase):
            raise ValueError("parent must be a _CCGUIBase or None")
        elif parent is None:
            self.parent:OPTIONAL_PARENT_TYPE = None # type: ignore[reportOptionalMemberAccess]
        else:
            parent.add_child(self)

        self._hide_for_grand_parent = False

        self.style:StyleDict = self.ui_manager.get_style()

        self._draw_required = True  # 标记是否需要重新绘制

        self._visible = True  # 是否可见
        self._enabled = True  # 是否可用
        
        self._state = _CCGUIBase.STATE_NORMAL

        self._is_clicked = False

        self._animation_list: list[Animation] = []

        self._ui_depth = -1

    @property
    def language(self) -> str:
        return self.ui_manager.language

    def __repr__(self) -> str:
        parent_name = self.parent.ui_name if self.parent is not None else 'None'
        return f"<{self.__class__.__name__} name={self.ui_name} parent={parent_name} rect={self.rect}>"

    @property
    def children(self) -> List["_CCGUIBase"]:
        return self._sub_ui_elements

    @property
    def binding_ui_list(self) -> List["_CCGUIBase"]:
        _list = []
        for k in self._binding_ui_list:
            _cls, name = k
            assert _cls in self.instances_by_class and name in self.instances_by_class[_cls], f"Binding UI not found: {_cls.__name__} {name}"
            _list.append(self.instances_by_class[_cls][name])
        return _list

    def set_hide_for_grand_parent(self, hide_for_grand_parent: bool):
        self._hide_for_grand_parent = hide_for_grand_parent

    def get_hide_for_grand_parent(self) -> bool:
        return self._hide_for_grand_parent

    def add_child(self, child: "_CCGUIBase"):
        if isinstance(child, _CCGUIBase):
            self._sub_ui_elements.append(child)
            child.parent = self
        else:
            raise ValueError("Only CardChessUI or CardChessUIContainer can be added as child")
        self.set_tree_updated()

    def remove_child(self, child: "_CCGUIBase"):
        if child in self._sub_ui_elements:
            self._sub_ui_elements.remove(child)
            child.parent = None
        self.set_tree_updated()

    def _calc_child_pos(self, orig_child_abs_rect: pygame.Rect) -> Tuple[int, int]:
        parent_abs_rect = self.get_abs_rect()
        rel_x = orig_child_abs_rect.x - parent_abs_rect.x
        rel_y = orig_child_abs_rect.y - parent_abs_rect.y
        return (rel_x, rel_y)

    def remove(self):
        self.set_draw_required()
        if self.parent is not None:
            self.parent.remove_child(self)
            if self.__class__ in self.instances_by_class and self.ui_name in self.instances_by_class[self.__class__]:
                del self.instances_by_class[self.__class__][self.ui_name]
        for child in self._sub_ui_elements[:]:
            child.remove()
        self.set_tree_updated()

    def move_node_to(self, new_parent: "_CCGUIBase"):
        assert isinstance(new_parent, _CCGUIBase), "new_parent must be a _CCGUIBase"
        self_abs_rect = self.get_abs_rect()
        
        if self.parent is not None:
            self.parent.remove_child(self)
        new_parent.add_child(self)
        self._ui_depth = -1  # 重置深度，重新计算

        # 计算在新父对象内的相对坐标
        new_pos = new_parent._calc_child_pos(self_abs_rect)
        self.set_pos(new_pos)

        self.set_tree_updated()

    def move_sub_node_to_bottom(self, sub_node: "_CCGUIBase"):
        assert sub_node in self._sub_ui_elements, "sub_node must be a child of this node"
        self._sub_ui_elements.remove(sub_node)
        self._sub_ui_elements.insert(0, sub_node)

    def move_sub_node_to_top(self, sub_node: "_CCGUIBase"):
        assert sub_node in self._sub_ui_elements, "sub_node must be a child of this node"
        self._sub_ui_elements.remove(sub_node)
        self._sub_ui_elements.append(sub_node)

    def set_tree_updated(self):
        self.tree_updated = True
        if self.parent is not None:
            self.parent.set_tree_updated()

    def clear_tree_updated(self, self_only=False):
        self.tree_updated = False
        if not self_only:
            for ui in self._sub_ui_elements:
                ui.clear_tree_updated(self_only=True)

    def check_tree_updated(self, self_only=False):
        if self.tree_updated:
            self.clear_tree_updated(self_only=True)
            self.tree_updated_callback()
            self.check_tree_visibility_updated(self_only=True)
            if not self_only:
                for ui in self._sub_ui_elements:
                    ui.check_tree_updated(self_only=False)
            return True
        return False
    
    def tree_updated_callback(self):
        pass

    @property
    def ui_depth(self):
        additional_depth = 100 if self.is_pressed else 0

        if self._ui_depth >= 0:
            pass
        else:
            if self.parent is None:
                self._ui_depth = 0
            else:
                self._ui_depth = self.parent.ui_depth + 1

        return self._ui_depth + additional_depth

    @property
    def draw_required(self):
        if self._hide_for_grand_parent:
            return True # 隐藏时，是否重绘仅取决于父节点
        return self._draw_required
    
    def get_abs_rect(self) -> pygame.Rect:
        if self.parent is None:
            return self.rect
        else:
            parent_abs_rect = self.parent.get_abs_rect()
            abs_rect = self.rect.move(parent_abs_rect.topleft)
            return abs_rect

    def get_rel_rect(self, ref:Optional["_CCGUIBase"] = None) -> pygame.Rect:
        if ref is None:
            return pygame.Rect(0, 0, self.rect.width, self.rect.height)
        else:
            abs_rect = self.get_abs_rect()
            ref_abs_rect = ref.get_abs_rect()
            abs_rect.x -= ref_abs_rect.x
            abs_rect.y -= ref_abs_rect.y
            return abs_rect
        
    def set_pos(self, new_pos:np.ndarray|Tuple[int, int]):
        self.rect.x = new_pos[0]
        self.rect.y = new_pos[1]
        self.set_draw_required()

    def adjust_size_to_min(self):
        w_max = 0
        h_max = 0
        for ui in self._sub_ui_elements:
            w_max = max(w_max, ui.rect.right)
            h_max = max(h_max, ui.rect.bottom)
        self.rect.width = w_max
        self.rect.height = h_max

    @property
    def is_animating(self):
        return ((len(self._animation_list) > 0) and (self._animation_list[0].state == Animation.RUNNING)) or any([ui.is_animating for ui in self._sub_ui_elements])

    @property
    def animation(self) -> Optional[Animation]:
        if len(self._animation_list) > 0:
            return self._animation_list[0]
        else:
            return None

    def add_animation(self, animation:Animation):
        self._animation_list.append(animation)

    def clear_animation(self):
        for anim in self._animation_list:
            anim.finish_callback()
        self._animation_list.clear()

    # def get_under_mouse(self, mouse_pos, condition:Optional[Callable] = None) -> Optional["_CCGUIBase"]:
    #     is_self_under = self.is_visible() and self.is_enabled() and\
    #         self.get_abs_rect().collidepoint(mouse_pos)

    #     if is_self_under:
    #         child_ui_under_list = []
    #         for ui in self._sub_ui_elements:
    #             ui_under = ui.get_under_mouse(mouse_pos, condition)
    #             if ui_under:
    #                 child_ui_under_list.append(ui_under)
    #             else:
    #                 continue
    #         for ui in child_ui_under_list + [self]:
    #             if condition is None or condition(ui):
    #                 return ui
    #     else:
    #         return None

    def get_related_rect(self):
        return self.get_abs_rect()

    def set_draw_required_trace_back(self):
        if self.ui_manager.tree_inited == False:
            return

        self._draw_required = True
        if self.parent is not None:
            self.parent.set_draw_required_trace_back()

    def set_draw_required(self, recursion=True, find_collide_ui=True, force = False):
        if self.ui_manager.tree_inited == False:
            return

        self._draw_required = True
        if recursion and (not isinstance(self, CCGUIBBackground) or force):
            for ui in self.ui_manager.traverse_ui(self):
                # self._sub_ui_elements:
                ui.set_draw_required(False, find_collide_ui=False, force=force)

        if find_collide_ui and (not isinstance(self, CCGUIBBackground) or force):
            # 全局查找与自己的rect重叠的控件
            related_rect = self.get_related_rect()
            # if self._last_related_rect is not None and self._last_related_rect == related_rect:
            #     for ui in self._last_collide_ui_list:
            #         if ui.is_visible():
            #             ui.set_draw_required(recursion=False, find_collide_ui=False)
            # else:
            #     # related_rect_array = np.zeros((related_rect.width, related_rect.height), dtype=bool)
            to_update_uis: list[_CCGUIBase] = []

            def condition(ui:_CCGUIBase, related_rect = related_rect, visitor = self):
                if ui == visitor:
                    return False
                # if not ui.is_visible():
                #     return False
                ui_abs_rect = ui.get_abs_rect()
                if related_rect.colliderect(ui_abs_rect):
                    return True
                return False

            for ui in self.ui_manager.traverse_ui(step_in_condition=condition):
                to_update_uis.append(ui)
            
            for ui in to_update_uis:
                if ui.is_visible():
                    ui.set_draw_required(recursion=False, find_collide_ui=False)

            self._last_collide_ui_list.clear()
            self._last_collide_ui_list.extend(to_update_uis)

            self._last_related_rect = related_rect
    
    def clear_draw_required(self):
        self._draw_required = False

    def is_visible(self, relative_to: Optional["_CCGUIBase"] = None) -> bool:
        if self.parent is None:
            return self._visible
        else:
            if relative_to is not None:
                if self == relative_to:
                    return self._visible
                else:
                    return self._visible and (self.parent is relative_to or self.parent.is_visible(relative_to))
            else:
                return self._visible and self.parent.is_visible()

    def set_visible(self, value:bool):
        if value != self._visible:
            self._visible = value
            # for ui in self.sub_ui_elements:
            #     ui.set_visible(value)
            self.set_state(_CCGUIBase.STATE_NORMAL, recursion=True)
            self.set_draw_required(force = True)
            self.set_tree_visibility_updated()
    
    def set_tree_visibility_updated(self):
        self.tree_visibility_updated = True
        if self.parent is not None:
            # self.parent.set_tree_visibility_updated()
            self.parent.tree_visibility_updated = True # 避免递归调用栈过深
    
    def clear_tree_visibility_updated(self, self_only=False):
        self.tree_visibility_updated = False
        if not self_only:
            for ui in self._sub_ui_elements:
                ui.clear_tree_visibility_updated(self_only=True)

    def check_tree_visibility_updated(self, self_only=False):
        if self.tree_visibility_updated:
            self.clear_tree_visibility_updated(self_only=True)
            self.tree_visibility_updated_callback()
            if not self_only:
                for ui in self._sub_ui_elements:
                    ui.check_tree_visibility_updated(self_only=False)
            return True
        return False
    
    def tree_visibility_updated_callback(self):
        pass

    def is_enabled(self, relative_to: Optional["_CCGUIBase"] = None) -> bool:
        if self.parent is None:
            return self._enabled
        else:
            if relative_to is not None:
                if self == relative_to:
                    return self._enabled
                else:
                    return self._enabled and (self.parent is relative_to or self.parent.is_enabled(relative_to))
            else:
                return self._enabled and self.parent.is_enabled()

    def set_enabled(self, value:bool):
        self._enabled = value
        self.set_state(_CCGUIBase.STATE_NORMAL, recursion=True)
        # for ui in self.sub_ui_elements:
        #     ui.set_enabled(value)
        self.set_draw_required()

    def _handle_event_normal(self, event:pygame.event.Event, delta_time:float) -> int:
        new_state  = self.get_state()
        if event.type == pygame.MOUSEMOTION:
            if self.get_abs_rect().collidepoint(event.pos):
                if self.get_state() != _CCGUIBase.STATE_PRESSED:
                    new_state = _CCGUIBase.STATE_HOVERED      # 鼠标悬停时状态变为悬停
            else:
                if self.get_state() != _CCGUIBase.STATE_PRESSED:
                    new_state = _CCGUIBase.STATE_NORMAL     # 鼠标离开时状态变为正常状态
        return new_state
        
    def _handle_event_hover(self, event:pygame.event.Event, delta_time:float) -> int:
        new_state  = self.get_state()
        if event.type == pygame.MOUSEBUTTONDOWN:
            if self.get_abs_rect().collidepoint(event.pos):
                new_state = _CCGUIBase.STATE_PRESSED          # 按钮点击时状态变为点击状态
        elif event.type == pygame.MOUSEMOTION:
            if not self.get_abs_rect().collidepoint(event.pos):
                if self.get_state != _CCGUIBase.STATE_PRESSED:
                    new_state = _CCGUIBase.STATE_NORMAL     # 鼠标离开时状态变为正常状态
        return new_state
    
    def _handle_event_pressed(self, event:pygame.event.Event, delta_time:float) -> int:
        new_state  = self.get_state()
        if event.type == pygame.MOUSEBUTTONUP:
            if self.get_abs_rect().collidepoint(event.pos):
                new_state = _CCGUIBase.STATE_HOVERED   # 按钮释放时，指针还在按钮上，状态变为悬停状态
                self._is_clicked = True
            else:
                new_state = _CCGUIBase.STATE_NORMAL  # 按钮释放时，指针不在按钮上，状态变为正常状态
        return new_state

    def to_normal_callback(self, event:pygame.event.Event, delta_time:float = 0):
        pass

    def to_hovered_callback(self, event:pygame.event.Event, delta_time:float = 0):
        pass

    def to_pressed_callback(self, event:pygame.event.Event, delta_time:float = 0):
        pass

    def exit_normal_callback(self, event:pygame.event.Event, delta_time:float = 0):
        pass

    def exit_hovered_callback(self, event:pygame.event.Event, delta_time:float = 0):
        pass

    def exit_pressed_callback(self, event:pygame.event.Event, delta_time:float = 0):
        pass

    def clicked_callback(self, event:pygame.event.Event, delta_time:float = 0):
        pass

    def set_state(self, state:int, recursion:bool=False):
        if state not in [_CCGUIBase.STATE_NORMAL, _CCGUIBase.STATE_HOVERED, _CCGUIBase.STATE_PRESSED]:
            raise ValueError("state must be STATE_NORMAL, STATE_HOVER or STATE_PRESSED")
        if self.get_state() != state:
            self.set_draw_required()
        self._state = state
        if recursion:
            for ui in self._sub_ui_elements:
                ui.set_state(state, recursion=True)

    def get_state(self) -> int:
        if not self.is_enabled():
            return _CCGUIBase.STATE_DISABLED
        return self._state

    def handle_event(self, event, delta_time:float):
        """
        处理按钮的事件，检测是否被点击或悬停
        :param event: 传入的 pygame 事件
        """
        last_state = self.get_state()
        new_state  = self.get_state()
        if self.get_state() == _CCGUIBase.STATE_NORMAL:
            new_state = self._handle_event_normal(event, delta_time)
            assert new_state in [_CCGUIBase.STATE_NORMAL, _CCGUIBase.STATE_HOVERED, _CCGUIBase.STATE_PRESSED], f"Invalid state {new_state} returned from _handle_event_normal"
        elif self.get_state() == _CCGUIBase.STATE_HOVERED:
            new_state = self._handle_event_hover(event, delta_time)
            assert new_state in [_CCGUIBase.STATE_NORMAL, _CCGUIBase.STATE_HOVERED, _CCGUIBase.STATE_PRESSED], f"Invalid state {new_state} returned from _handle_event_hover"
        elif self.get_state() == _CCGUIBase.STATE_PRESSED:
            new_state = self._handle_event_pressed(event, delta_time)
            assert new_state in [_CCGUIBase.STATE_NORMAL, _CCGUIBase.STATE_HOVERED, _CCGUIBase.STATE_PRESSED], f"Invalid state {new_state} returned from _handle_event_pressed"

        if last_state != new_state:
            self.set_draw_required()
            self.set_draw_required_trace_back()
            if new_state == _CCGUIBase.STATE_NORMAL:
                self.to_normal_callback(event, delta_time)
            elif new_state == _CCGUIBase.STATE_HOVERED:
                self.to_hovered_callback(event, delta_time)
            elif new_state == _CCGUIBase.STATE_PRESSED:
                self.to_pressed_callback(event, delta_time)

            if last_state == _CCGUIBase.STATE_NORMAL:
                self.exit_normal_callback(event, delta_time)
            elif last_state == _CCGUIBase.STATE_HOVERED:
                self.exit_hovered_callback(event, delta_time)
            elif last_state == _CCGUIBase.STATE_PRESSED:
                self.exit_pressed_callback(event, delta_time)

            if self._is_clicked and last_state == _CCGUIBase.STATE_PRESSED:
                self.clicked_callback(event, delta_time)
                # self._is_clicked = False
        # self.set_global_updated()

        self.set_state(new_state)

    def _response_ui_event(self):
        pass

    def response_ui_event(self):
        if self.is_visible() and self.is_enabled():
            self._response_ui_event()
        for ui in self._sub_ui_elements:
            ui.response_ui_event()

    @property
    def is_hovered(self):
        return self.get_state() == _CCGUIBase.STATE_HOVERED

    @property
    def is_pressed(self):
        return self.get_state() == _CCGUIBase.STATE_PRESSED

    def check_clicked(self):
        clicked = self._is_clicked
        self._is_clicked = False
        return clicked

    @abc.abstractmethod
    def _draw(self, screen:pygame.Surface):
        pass

    @staticmethod
    def _draw_child_ui(screen:pygame.Surface, ui:Union["_CCGUIBase", pygame.Surface], rect:pygame.Rect):
        crop_rect = rect.clip(screen.get_rect())
        if crop_rect.width == 0 or crop_rect.height == 0:
            return
        sub_screen = screen.subsurface(crop_rect)
        if isinstance(ui, _CCGUIBase):
            ui.draw(sub_screen)
        elif isinstance(ui, pygame.Surface):
            surf = ui
            sub_screen.blit(surf, (0, 0))
            
    def static_draw(self, screen:pygame.Surface):
        if self.is_visible():
            self._draw(screen)
            for ui in self._sub_ui_elements:
                self._draw_child_ui(screen, ui, ui.rect)

    def draw(self, screen:pygame.Surface):
        if self.draw_required or self == self.ui_manager.mainscreen:
            if self.animation:
                self.animation.start(self.ui_manager.current_time)
                if self.is_visible():
                    self.animation.animation_draw(screen)
            else:
                self.static_draw(screen)
            self.clear_draw_required()

    def _update(self,  new_time: float):
        if len(self._animation_list) == 0:
            return
        else:
            # if not self.is_visible():
            #     self._animation_list.clear()
            #     return
            anim = self._animation_list[0]
            anim.update(new_time)
            if anim.state == Animation.FINISHED:
                self._animation_list.pop(0)

    def update(self, new_time: float):
        if self.is_visible() or self.is_enabled():
            self._update(new_time)
            for ui in self._sub_ui_elements:
                ui.update(new_time)
        # if len(self.animation_list) == 0:
        #     return
        # else:
        #     anim = self.animation_list[0]
        #     anim.update(new_time)
        #     if anim.state == Animation.FINISHED:
        #         self.animation_list.pop(0)

    def hide(self):
        self.set_visible(False)

    def show(self):
        self.set_visible(True)


def surface_to_ndarray(surf: pygame.Surface, with_alpha: bool = True) -> np.ndarray:
    """
    Convert a pygame Surface to a numpy array in (H, W, C) format.
    
    Args:
        surf (pygame.Surface): The source surface.
        with_alpha (bool): Whether to include the alpha channel.

    Returns:
        np.ndarray: The resulting numpy array.
    """
    if with_alpha:
        # Ensure alpha exists
        surf = surf.convert_alpha()

        rgb = pygame.surfarray.pixels3d(surf)      # (W, H, 3), shared memory
        alpha = pygame.surfarray.pixels_alpha(surf)  # (W, H), shared memory

        # Stack and transpose to (H, W, 4)
        arr = np.dstack((rgb, alpha))              # (W, H, 4)
        return np.transpose(arr, (1, 0, 2)).copy()  # make copy to detach
    else:
        surf = surf.convert(24)

        arr = pygame.surfarray.array3d(surf)       # (W, H, 3), copy
        return np.transpose(arr, (1, 0, 2))        # -> (H, W, 3)

class CCGMainScreen(_CCGUIBase[None]):
    # 单例类
    _instance = None
    def __new__(cls, rect:Optional[RectLike] = None):
        if cls._instance is None:
            cls._instance = super(CCGMainScreen, cls).__new__(cls)
            # 在这里初始化任何你想要的属性
            cls._instance.__initialized = False
        return cls._instance

    def __init__(self, rect: Optional[RectLike] = None):
        if not self.__initialized:
            super().__init__(parent=None, rect=rect)
            self.cursor = MouseCursor(self)
            self.__initialized = True

    def add_child(self, child: _CCGUIBase):
        super().add_child(child)
        if hasattr(self, 'cursor') and child != self.cursor:
            self.move_sub_node_to_top(self.cursor)

    def move_sub_node_to_top(self, sub_node: "_CCGUIBase"):
        # 确保光标总是在最顶层
        super().move_sub_node_to_top(sub_node)
        if hasattr(self, 'cursor') and sub_node != self.cursor:
            super().move_sub_node_to_top(self.cursor)

    def _draw(self, screen: pygame.Surface):
        pass
    
    def copy(self) -> Self:
        raise RuntimeError("Cannot copy the main screen")

class MouseCursor(_CCGUIBase[CCGMainScreen]):
    _instance = None
    def __new__(cls, parent: CCGMainScreen):
        if cls._instance is None:
            cls._instance = super(MouseCursor, cls).__new__(cls)
            cls._instance.__initialized = False
        return cls._instance

    def __init__(self, parent: CCGMainScreen):
        if not self.__initialized:
            self.cursor_scale = 32
            super().__init__(parent=parent, rect=pygame.Rect(0, 0, self.cursor_scale, self.cursor_scale))
            self.cursor_normal_surf = self.ui_manager.load_sys_icon("cursor_normal", self.cursor_scale)
            self.cursor_pressed_surf = self.ui_manager.load_sys_icon("cursor_pressed", self.cursor_scale)
            self._last_rect = self.get_abs_rect().copy()  # 上次绘制时的矩形区域

            # pygame.mouse.set_visible(False)

            self.__initialized = True

    @property
    def draw_required(self):
        return True  # 鼠标光标始终需要重绘

    @property
    def ui_depth(self):
        return 10000  # 始终在最顶层

    def set_pos(self, new_pos:Tuple[int, int]):
        self._last_rect = self.get_abs_rect().copy()
        super().set_pos(new_pos)

    def get_related_rect(self):
        return self.get_abs_rect().union(self._last_rect)

    def handle_event(self, event, delta_time:float):
        """
        处理按钮的事件，检测是否被点击或悬停
        :param event: 传入的 pygame 事件
        """
        if event.type == pygame.MOUSEMOTION:
            self.set_pos(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                self.set_state(_CCGUIBase.STATE_PRESSED)
                self.set_draw_required()
        elif event.type == pygame.MOUSEBUTTONUP:
            if event.button == 1:
                self.set_state(_CCGUIBase.STATE_NORMAL)
                self.set_draw_required()
 
    def _draw(self, screen: pygame.Surface):
        if self.get_state() == _CCGUIBase.STATE_PRESSED:
            screen.blit(self.cursor_pressed_surf, (0, 0))
        else:
            screen.blit(self.cursor_normal_surf, (0, 0))

    def copy(self) -> Self:
        raise RuntimeError("Cannot copy the mouse cursor")

# class CCGUIBBackground(_CCGUIBase[PARENT_TYPE], Generic[PARENT_TYPE]):
#     def __init__(self, parent: Union["CCGUI", CCGMainScreen], rect: Optional[RectLike]):
#         super().__init__(parent, rect)
#         self.back_ground_array = np.zeros((self.rect.width, self.rect.height, 4), dtype=np.uint8)
#         self.back_ground_array[:, :] = np.array(list(self.ui_manager.global_bg) + [255,], dtype=np.uint8) # 初始透明度：0

#     def exclude_foreground(self):
#         for ui in self.ui_manager.tranverse_ui(self):
#             if ui == self:
#                 continue
#             ui_rel_rect = ui.get_rel_rect(self)
#             if ui.is_visible():
#                 x1 = max(ui_rel_rect.x, 0)
#                 y1 = max(ui_rel_rect.y, 0)
#                 x2 = min(ui_rel_rect.x + ui_rel_rect.width, self.rect.width)
#                 y2 = min(ui_rel_rect.y + ui_rel_rect.height, self.rect.height)
#                 self.back_ground_array[x1:x2, y1:y2, 3] = 0 # 前景区域透明度：255
                
#     def _draw(self, screen: pygame.Surface):
#         if self.check_tree_updated():
#             self.exclude_foreground()
#         surf = pygame.image.frombuffer(self.back_ground_array.tobytes(), self.back_ground_array.shape[:-1], "RGBA").convert_alpha()
#         screen.blit(surf, (0, 0))
        # pygame.display.flip()
        # pygame.surfarray.blit_array(screen, self.back_ground_array)

class CCGUIBBackground(_CCGUIBase[PARENT_TYPE], Generic[PARENT_TYPE]):
    def __init__(self, parent: Union["CCGUIBBackground", CCGMainScreen], rect: Optional[RectLike]):
        super().__init__(parent, rect)

    @property
    def background_color(self):
        return self.ui_manager.global_bg

    def calc_background(self, *exclude:_CCGUIBase):
        """将其他可见 UI 的区域挖空（设为透明 alpha=0）"""
        # 正确的形状： (height, width, 4)
        w, h = self.rect.width, self.rect.height

        self.back_ground_array = np.zeros((h, w, 4), dtype=np.uint8)

        # 先填充背景颜色 + 默认不透明（或看你需要）
        bg = np.array(list(self.background_color) + [255], dtype=np.uint8)
        self.back_ground_array[:, :] = bg

        # 每次重算前，先恢复为不透明背景
        bg_rgb = np.array(list(self.background_color), dtype=np.uint8)
        self.back_ground_array[:, :, :3] = bg_rgb
        self.back_ground_array[:, :, 3] = 255

        # for ui in self.ui_manager.tranverse_ui(self):
        for ui in self._sub_ui_elements:
            if ui == self:
                continue
            if not ui.is_visible(self):
                continue
            if ui in exclude:
                continue

            ui_rel_rect = ui.get_rel_rect(self)

            # 裁剪到本背景区域内
            x1 = max(ui_rel_rect.x, 0)
            y1 = max(ui_rel_rect.y, 0)
            x2 = min(ui_rel_rect.x + ui_rel_rect.width,  w)
            y2 = min(ui_rel_rect.y + ui_rel_rect.height, h)
            if x1 >= x2 or y1 >= y2:
                continue

            # 注意：数组切片顺序是 [y, x]，前景区域挖空 -> alpha = 0
            self.back_ground_array[y1:y2, x1:x2, 3] = 0

        h, w, _ = self.back_ground_array.shape
        # frombuffer 需要 size=(width, height)，数组必须是 (h, w, 4)
        self.surf = pygame.image.frombuffer(
            self.back_ground_array.tobytes(),
            (w, h),
            "RGBA"
        ).convert_alpha()

    def tree_visibility_updated_callback(self):
        self.calc_background()

    def tree_updated_callback(self):
        self.calc_background()

    def _draw(self, screen: pygame.Surface):
        self.check_tree_updated(True)
        self.check_tree_visibility_updated(True)

        # 这张背景通常应该先画（在所有前景之下）；
        # 如果你选择最后画，也没问题——因为前景区域 alpha=0 被挖掉了
        screen.blit(self.surf, (0, 0))

CCGUITYPE = TypeVar("CCGUITYPE", bound="CCGUI")
class TextBliter(Generic[CCGUITYPE]):
    def __init__(self, ui: CCGUITYPE):
        self.ui: CCGUITYPE = ui
        self._font_size = -1  # 使用样式中的字体大小

        # 对齐
        self.align = "center"   # left / center / right
        self.valign = "center"  # top / center / bottom

        # 样式（可从 style 里覆盖）
        self.padding = self._get_padding_from_style(self.ui.style.get("padding", (0, 0, 0, 0)))  # (l,t,r,b)
        self.line_spacing = int(self.ui.style.get("line_spacing", 0))  # 行距（像素）
        self.max_lines: Optional[int] = self.ui.style.get("max_lines", None)  # 限制最大行数
        self.ellipsis = bool(self.ui.style.get("ellipsis", True))  # 超出时最后一行用省略号

    @property
    def font_size(self):
        if self._font_size > 0:
            return self._font_size
        else:
            return self.ui.style["font"]["size"] # pyright: ignore[reportOptionalSubscript, reportTypedDictNotRequiredAccess]

    def set_font_size(self, size:int):
        if size <= 0:
            self._font_size = -1
        else:
            self._font_size = size

    @property
    def font(self):
        return pygame.font.SysFont(self.ui.style["font"]["name"], self.font_size) # pyright: ignore[reportTypedDictNotRequiredAccess, reportOptionalSubscript]

    # 可选：运行时更新对齐
    def set_align(self, align: str = "center", valign: str = "center"):
        self.align = align
        self.valign = valign
        self.ui.set_draw_required()

    def _draw_text(self, screen: pygame.Surface):
        # text_surface = self.font.render("1111", True, (255, 255, 255))
        # screen.blit(text_surface, (0, 0))

        screen_rect = screen.get_rect()
        # 颜色
        txt_color = self.ui.style.get("normal_text", (255, 255, 255))

        text_str = self.ui.get_current_text()

        # 文本
        if not text_str:
            return

        # 计算可用绘制区域（扣掉 padding）
        inner_left = self.padding[0]
        inner_top  = self.padding[1]
        inner_w    = screen_rect.width  - (self.padding[0] + self.padding[2])
        inner_h    = screen_rect.height - (self.padding[1] + self.padding[3])

        # 自动换行 -> 拆成多行
        lines = self._wrap_text(text_str, inner_w)

        # 限制行数并处理省略号
        if self.max_lines is not None and len(lines) > self.max_lines:
            lines = lines[:self.max_lines]
            if self.ellipsis and lines:
                lines[-1] = self._fit_with_ellipsis(lines[-1], inner_w)

        # 计算全部行的高度总和（用于垂直对齐）
        line_metrics = [self.font.size(line) for line in lines]  # [(w,h),...]
        total_h = sum(h for _, h in line_metrics) + self.line_spacing * max(len(lines)-1, 0)

        # 垂直对齐起点
        if self.valign == "top":
            cur_y = inner_top
        elif self.valign == "bottom":
            cur_y = inner_top + max(0, inner_h - total_h)
        else:  # center
            cur_y = inner_top + max(0, (inner_h - total_h) // 2)

        # 逐行渲染
        for (line, (w, h)) in zip(lines, line_metrics):
            # 水平对齐 x
            if self.align == "left":
                x = inner_left
            elif self.align == "right":
                x = inner_left + max(0, inner_w - w)
            else:  # center
                x = inner_left + max(0, (inner_w - w) // 2)

            # 主文本
            text_surface = self.font.render(line, True, txt_color)
            screen.blit(text_surface, (x, cur_y))

            cur_y += h + self.line_spacing
            if cur_y > screen_rect.bottom:  # 超出裁剪区则提前终止
                break

    # ------------------ 帮助函数 ------------------

    @staticmethod
    def _get_padding_from_style(p):
        """支持 2/3/4 种写法：int, (h,v), (l,t,r,b)"""
        if isinstance(p, int):
            return (p, p, p, p)
        if isinstance(p, (list, tuple)):
            if len(p) == 2:  # (x, y)
                return (p[0], p[1], p[0], p[1])
            if len(p) == 4:
                return tuple(p)
        return (6, 4, 6, 4)

    def _wrap_text(self, text: str, max_width: int):
        """英文按词优先，CJK 无空格时按字符回退。返回行列表。"""
        if max_width <= 0:
            return [text] if text else [""]

        out_lines = []
        raw_lines = text.splitlines() or [""]

        def flush(cur):
            if cur is not None and cur != "":
                out_lines.append(cur)

        for raw in raw_lines:
            if raw == "":
                out_lines.append("")
                continue

            has_space = (" " in raw) or ("\t" in raw)
            tokens = raw.split() if has_space else list(raw)  # 英文用词，CJK/无空格用字符

            cur = ""
            for tk in tokens:
                sep = (" " if (has_space and cur) else "")
                candidate = cur + sep + tk  # 关键：无空格时也要拼接成 cur+tk 再测宽
                w, _ = self.font.size(candidate)

                if w <= max_width:
                    cur = candidate
                    continue

                # 放不下：若是词模式，退化为“把 tk 按字符塞”
                if has_space:
                    for ch in tk:
                        cand2 = (cur + (" " if cur else "") + ch) if cur else ch
                        w2, _ = self.font.size(cand2)
                        if w2 <= max_width:
                            cur = cand2
                        else:
                            flush(cur)
                            cur = ch  # 新行从 ch 开始
                    continue

                # 字符模式：当前字符放不下就换行
                # （注意：这里的 tk 就是一个字符，能到这里说明 candidate=cur+tk 超宽）
                flush(cur)
                cur = tk  # 新行从这个字符开始

            flush(cur)  # 收尾

        return out_lines
    

    def _fit_with_ellipsis(self, line: str, max_width: int) -> str:
        """将最后一行用 ... 截断以适应最大宽度"""
        ell = "..."
        ell_w, _ = self.font.size(ell)
        # 已经能放下
        if self.font.size(line)[0] <= max_width:
            return line
        # 不够放下 ellipsis，自行退化
        if ell_w > max_width:
            # 退化为裁剪最后一个可显示字符
            s = ""
            for ch in line:
                if self.font.size(s + ch)[0] <= max_width:
                    s += ch
                else:
                    break
            return s
        # 常规：从后往前裁，保证“内容 + ...”能放下
        s = line
        while s and self.font.size(s + ell)[0] > max_width:
            s = s[:-1]
        return (s + ell) if s else ell

class BackgroundBliter(Generic[CCGUITYPE]):
    def __init__(self, ui: CCGUITYPE): 
        super().__init__()
        self.ui: CCGUITYPE = ui

        self.blit_bg = True
        self.blit_border = True
        self.blit_image = True

        self.normal_bg = None
        self.hovered_bg = None
        self.pressed_bg = None
        self.active_bg = None
        self.disabled_bg = None

        self.normal_border = None
        self.hovered_border = None
        self.pressed_border = None
        self.active_border = None
        self.disabled_border = None

        self.image = None
        self.normal_image = None
        self.hovered_image = None
        self.pressed_image = None
        self.active_image = None
        self.disabled_image = None
        
        self.image_transparency = 255  # 0~255

    def set_blit_bg(self, value:bool):
        self.blit_bg = value

    def set_blit_border(self, value:bool):
        self.blit_border = value

    def set_blit_image(self, value:bool):
        self.blit_image = value

    def get_blit_bg(self):
        return self.blit_bg

    def get_blit_border(self):
        return self.blit_border
    
    def get_blit_image(self):
        return self.blit_image

    def _check_color(self, color: Optional[list[int] | Tuple[int, int, int] | pygame.Color]) -> Optional[pygame.Color]:
        if color is not None:
            if isinstance(color, (tuple, list)) and len(color) == 3:
                if any(not (0 <= c <= 255) for c in color):
                    return None
                return pygame.Color(*color)
            if isinstance(color, np.ndarray) and len(color) == 3:
                if any(not (0 <= c <= 255) for c in color):
                    return None
                return pygame.Color(int(color[0]), int(color[1]), int(color[2]))
            elif isinstance(color, pygame.Color):
                return color
            else:
                raise ValueError("Color must be a tuple of 3 integers or a pygame.Color")
        return None

    def _get_bg_color(self, state:Literal["normal", "hovered", "pressed", "active", "disabled"]):
        if state == "normal":
            color = self.normal_bg if self.normal_bg is not None else self.ui.style.get("normal_bg", self.ui.ui_manager.global_bg)
        elif state == "hovered":
            color = self.hovered_bg if self.hovered_bg is not None else self.ui.style.get("hovered_bg", self.ui.ui_manager.global_bg)
        elif state == "pressed":
            color = self.pressed_bg if self.pressed_bg is not None else self.ui.style.get("pressed_bg", self.ui.ui_manager.global_bg)
        elif state == "active":
            color = self.active_bg if self.active_bg is not None else self.ui.style.get("active_bg", self.ui.ui_manager.global_bg)
        elif state == "disabled":
            color = self.disabled_bg if self.disabled_bg is not None else self.ui.style.get("disabled_bg", self.ui.ui_manager.global_bg)
        else:
            color = None
        color = self._check_color(color) # type: ignore
        return color
        
    def _get_border_color(self, state:Literal["normal", "hovered", "pressed", "active", "disabled"]):
        if state == "normal":
            color = self.normal_border if self.normal_border is not None else self.ui.style.get("normal_border", (0, 0, 0))
        elif state == "hovered":
            color = self.hovered_border if self.hovered_border is not None else self.ui.style.get("hovered_border", (0, 0, 0))
        elif state == "pressed":
            color = self.pressed_border if self.pressed_border is not None else self.ui.style.get("pressed_border", (0, 0, 0))
        elif state == "active":
            color = self.active_border if self.active_border is not None else self.ui.style.get("active_border", (0, 0, 0))
        elif state == "disabled":
            color = self.disabled_border if self.disabled_border is not None else self.ui.style.get("disabled_border", (0, 0, 0))
        else:
            color = None

        color = self._check_color(color) # type: ignore
        return color  
        
    def _get_image(self, state:Literal["normal", "hovered", "pressed", "active", "disabled"]):
        if state == "normal":
            image = self.normal_image if self.normal_image is not None else self.image
        elif state == "hovered":
            image = self.hovered_image if self.hovered_image is not None else self.image
        elif state == "pressed":
            image = self.pressed_image if self.pressed_image is not None else self.image
        elif state == "active":
            image = self.active_image if self.active_image is not None else self.image
        elif state == "disabled":
            image = self.disabled_image if self.disabled_image is not None else self.image
        else:
            image = None
        
        return image

    def set_bg_color(self, state:Literal["normal", "hovered", "pressed", "active", "disabled"], color:Optional[tuple[int, int, int] | pygame.Color]):
        if state == "normal":
            self.normal_bg = color
        elif state == "hovered":
            self.hovered_bg = color
        elif state == "pressed":
            self.pressed_bg = color
        elif state == "active":
            self.active_bg = color
        elif state == "disabled":
            self.disabled_bg = color
        else:
            raise ValueError("state must be 'normal', 'hovered', 'pressed', 'active' or 'disabled'")

    def set_border_color(self, state:Literal["normal", "hovered", "pressed", "active", "disabled"], color:Optional[tuple[int, int, int] | pygame.Color]):
        if state == "normal":
            self.normal_border = color
        elif state == "hovered":
            self.hovered_border = color
        elif state == "pressed":
            self.pressed_border = color
        elif state == "active":
            self.active_border = color
        elif state == "disabled":
            self.disabled_border = color
        else:
            raise ValueError("state must be 'normal', 'hovered', 'pressed', 'active' or 'disabled'")
        
    def set_image(self, state:Literal["general", "normal", "hovered", "pressed", "active", "disabled"] = "general", image:Optional[pygame.Surface] = None):
        if state == "general":
            self.image = image
        elif state == "normal":
            self.normal_image = image
        elif state == "hovered":
            self.hovered_image = image
        elif state == "pressed":
            self.pressed_image = image
        elif state == "active":
            self.active_image = image
        elif state == "disabled":
            self.disabled_image = image
        else:
            raise ValueError("state must be 'normal', 'hovered', 'pressed', 'active' or 'disabled'")
        
    def set_image_transparency(self, alpha:int):
        if not (0 <= alpha <= 255):
            raise ValueError("alpha must be between 0 and 255")
        self.image_transparency = alpha

    def get_image_transparency(self) -> int:
        return self.image_transparency
        
    def _draw_bg(self, screen:pygame.Surface):
        # 绘制背景、边框
        state = "normal"
        if not self.ui.is_enabled():
            state = "disabled"
        elif self.ui.is_pressed:
            state = "pressed"
        elif self.ui.is_hovered:
            state = "hovered"
        
        bg_color = self._get_bg_color(state)
        border_color = self._get_border_color(state)

        if bg_color and self.get_blit_bg():
            pygame.draw.rect(screen, bg_color, screen.get_rect())
        if border_color and self.get_blit_border():
            pygame.draw.rect(screen, border_color, screen.get_rect(), 2)

        image = self.image if self.image else self._get_image(state)
        if image and self.get_blit_image():
            rect = screen.get_rect()
            scaled_image = pygame.transform.scale(image, rect.size)
            scaled_image.set_alpha(self.image_transparency)
            screen.blit(scaled_image, rect)

class CCGUI(_CCGUIBase[PARENT_TYPE], Generic[PARENT_TYPE]):
    def __init__(self, parent: Union["CCGUI", CCGUIBBackground, CCGMainScreen], rect: Optional[RectLike], text:str|dict = ""):
        super().__init__(parent, rect)

        self._text_bliter = TextBliter(self)
        self._bg_bliter = BackgroundBliter(self)

        self._use_blit_cache = False
        self._last_blit_screen_size = {}
        self._blit_cache = {}
        self.set_text(text)

        # # 检查rect是否在父元素内
        # parent_rect = parent.rect.copy()
        # parent_rect.x = 0
        # parent_rect.y = 0
        # if not parent_rect.contains(self.rect):
        #     raise ValueError("Child rect is out of bounds")

    @property
    def use_blit_cache(self) -> bool:
        return self._use_blit_cache

    @property
    def _has_blit_cache(self) -> bool:
        return self.use_blit_cache and self.get_state() in self._blit_cache

    def set_use_blit_cache(self, value:bool):
        self._use_blit_cache = value
        if not value:
            self._blit_cache.clear()
    
    def clear_blit_cache(self):
        self._blit_cache.clear()

    @property
    def text_bliter(self) -> TextBliter[Self]:
        return self._text_bliter
    
    @property
    def bg_bliter(self) -> BackgroundBliter[Self]:
        return self._bg_bliter

    def copy(self) -> Self:
        new_instance: CCGUI = super().copy()
        new_instance.set_text(self.text)
        
        new_instance._text_bliter = TextBliter(new_instance)
        new_instance._bg_bliter = BackgroundBliter(new_instance)
        new_instance._blit_cache = {}

        return new_instance

    def set_text(self, text:str|dict):
        if isinstance(text, str):
            self.text = {"cn": text, "en": text}
        elif isinstance(text, dict):
            assert "cn" in text and "en" in text, "Text dict must contain 'cn' and 'en' keys"
            self.text = text

    def get_current_text(self) -> str:
        return self.text[self.ui_manager.language]

    def static_draw(self, screen: pygame.Surface):
        if not self._has_blit_cache or self._last_blit_screen_size[self.get_state()] != screen.get_size():
            super().static_draw(screen)
            self._last_blit_screen_size[self.get_state()] = screen.get_size()
            if self.use_blit_cache:
                self._blit_cache[self.get_state()] = screen.copy()
        else:
            screen.blit(self._blit_cache[self.get_state()], (0, 0))

    def _draw_bg(self, screen: pygame.Surface):
        self._bg_bliter._draw_bg(screen)

    def _draw_text(self, screen: pygame.Surface):
        self._text_bliter._draw_text(screen)

    def _draw(self, screen: pygame.Surface):
        # 绘制背景、边框
        self._draw_bg(screen)
        # 绘制文本
        self._draw_text(screen)

    def set_no_border(self):
        self.bg_bliter.set_blit_border(False)

    def set_no_background(self):
        self.bg_bliter.set_blit_bg(False)

class ButtonBase(CCGUI[PARENT_TYPE], Generic[PARENT_TYPE]):
    def __init__(self, parent, rect:RectLike, text:str|dict):
        super().__init__(parent, rect, text)

DRAGGABLEBUTTON = TypeVar("DRAGGABLEBUTTON", bound="DraggableButton")
DRAGGABLEBUTTONSLOT = TypeVar("DRAGGABLEBUTTONSLOT", bound="DraggableButtonSlot")

class DraggableButton(ButtonBase[Union[DRAGGABLEBUTTONSLOT, CCGMainScreen]], Generic[DRAGGABLEBUTTONSLOT]):
    _HOVERED_ON_OTHER_TIME_THRESHOLD = 1.0
    # 可拖动按钮
    def __init__(self, parent, rect:RectLike, text:str|dict):
        super().__init__(parent, rect, text)
        self._last_mouse_pos = (0, 0)  # 按下时鼠标相对于按钮左上角的位置
        self._drag_cum_pos = (0, 0)  # 累计拖动的距离
        self._last_rect = self.get_abs_rect().copy()  # 上次绘制时的矩形区域
        self._last_parent = parent  # 上次的父元素

        self.last_hovered_on_other:Optional[_CCGUIBase] = None  # 上次悬停在其他按钮上
        self.hovered_on_other_timer = Timer(1)  # 悬停在其他按钮上的时间

        self.origin_abs_rect = self.get_abs_rect()
        self.origin_rel_rect = self.rect.copy()
        self.origin_parent:DRAGGABLEBUTTONSLOT = parent  # 初始父元素 # type: ignore[reportOptionalMemberAccess]
        
        self.draggable = True  # 是否可拖动

        self.lift_to = CCGMainScreen()  # 拖动时提升到的父元素

        self._interactable_ui_list: list[CCGUI] = []  # 可交互的UI列表

    def copy(self) -> Self:
        new_instance: DraggableButton = super().copy()
        new_instance._last_mouse_pos = copy.deepcopy(self._last_mouse_pos)
        new_instance._drag_cum_pos = copy.deepcopy(self._drag_cum_pos)
        new_instance._last_rect = self._last_rect.copy()
        
        new_instance.last_hovered_on_other = self.last_hovered_on_other
        new_instance.hovered_on_other_timer = Timer(1) # 悬停在其他按钮上的时间, 重置
        new_instance.origin_abs_rect = self.origin_abs_rect.copy()
        new_instance.origin_rel_rect = self.origin_rel_rect.copy()

        new_instance._interactable_ui_list = self._interactable_ui_list.copy()
        
        return new_instance

    def _draw(self, screen):
        return super()._draw(screen)

    @property
    def is_dragging(self):
        return self.get_state() == _CCGUIBase.STATE_PRESSED and (self._drag_cum_pos[0] > 0 or self._drag_cum_pos[1] > 0)

    @property
    def interactable_ui_list(self) -> Sequence[CCGUI]:
        return self._interactable_ui_list

    @property
    def ui_depth(self):
        additional_depth = 100 if self.is_animating else 0
        return super().ui_depth + additional_depth

    def handle_event(self, event:pygame.event.Event, delta_time:float):
        super().handle_event(event, delta_time)
        # if not self.is_animating:
        #     if self.get_state() == _CCGUIBase.STATE_PRESSED and event.type == pygame.MOUSEBUTTONDOWN:
        #         self.last_press_pos = event.pos

    def to_pressed_callback(self, event:pygame.event.Event, delta_time:float = 0):
        if self.is_animating:
            return
        if event is not None and event.type == pygame.MOUSEBUTTONDOWN:
            self._last_mouse_pos = (event.pos[0], event.pos[1])
            self._drag_cum_pos = (0, 0)

    def inc_pos(self, delta_pos:Tuple[int, int]):
        new_pos = (self.rect.x + delta_pos[0], self.rect.y + delta_pos[1])
        self.set_pos(new_pos)

    def set_pos(self, new_pos:Tuple[int, int]):
        if self._last_parent == self.parent:
            self._last_rect = self.get_abs_rect().copy()
            super().set_pos(new_pos)
        else:
            super().set_pos(new_pos)
            self._last_rect = self.get_abs_rect().copy()
        self._last_parent = self.parent  # 更新父元素

    def _handle_event_pressed(self, event:pygame.event.Event, delta_time:float):
        def in_interactable_ui_list(ui:_CCGUIBase) -> bool:
            return ui in self.interactable_ui_list

        new_state  = self.get_state()
        if event.type == pygame.MOUSEBUTTONUP:
            new_state = super()._handle_event_pressed(event, delta_time)
            
            if not self.is_animating:
                if self.is_dragging:
                    self._is_clicked = False  # 避免重复点击
                    dest_button_list = self.ui_manager.get_under_mouse(event.pos, [in_interactable_ui_list])
                    dest_button = dest_button_list[-1] if len(dest_button_list) > 0 else None

                    if dest_button is not None and dest_button.is_enabled() and dest_button.is_visible():
                        self.dragging_release_on_other_callback(dest_button)
                    else:
                        self.dragging_release_on_irrelative_callback()
                    self.dragging_release_callback()
                else:
                    # 认为没有拖动，只是点击
                    pass

        elif event.type == pygame.MOUSEMOTION:
            if not self.is_animating:
                is_dragging = self.is_dragging
                move_to_pos = (event.pos[0] - self._last_mouse_pos[0], event.pos[1] - self._last_mouse_pos[1])
                self._drag_cum_pos = (self._drag_cum_pos[0] + abs(move_to_pos[0]), self._drag_cum_pos[1] + abs(move_to_pos[1]))
                self._last_mouse_pos = event.pos 
                self.inc_pos(move_to_pos)
                self.set_draw_required()

                if not is_dragging and self.is_dragging:
                    # 开始拖动
                    self.dragging_start_callback()

                # 检测是否悬停在其他按钮上
                dest_button_list = self.ui_manager.get_under_mouse(event.pos, [in_interactable_ui_list])
                dest_button = dest_button_list[-1] if len(dest_button_list) > 0 else None

                if not dest_button:
                    self.last_hovered_on_other = None
                    self.hovered_on_other_timer.reset()
                else:
                    if dest_button != self.last_hovered_on_other:
                        self.hovered_on_other_timer.restart()
                        self.last_hovered_on_other = dest_button
                    else:
                        if self.hovered_on_other_timer.if_overflow():  # 悬停超过1秒触发
                            self.hovered_on_other_timer.restart()
                            self.dragging_hovered_on_other_callback(dest_button)
        return new_state

    def get_related_rect(self):
        return self.get_abs_rect().union(self._last_rect)

    def dragging_release_on_other_callback(self, target:_CCGUIBase) -> bool:
        return False

    def dragging_release_on_irrelative_callback(self):
        pass

    def dragging_release_callback(self):
        self._last_mouse_pos = (0, 0)
        self._drag_cum_pos = (0, 0)

    def dragging_hovered_on_other_callback(self, target:_CCGUIBase):
        pass
    
    def dragging_start_callback(self):
        if self.is_animating:
            return
        self.origin_parent:DRAGGABLEBUTTONSLOT = self.parent  # 初始父元素 # type: ignore[reportOptionalMemberAccess]
        self.move_node_to(self.lift_to)

    def clicked_callback(self, event: pygame.Event, delta_time: float = 0):
        if self.is_animating:
            return
        super().clicked_callback(event, delta_time)

class DraggableButtonSlot(ButtonBase[PARENT_TYPE], Generic[PARENT_TYPE, DRAGGABLEBUTTON]):
    def __init__(self, parent, rect: RectLike, text: str | dict = ""):
        super().__init__(parent, rect, text)
        self._sub_ui_elements:list[DRAGGABLEBUTTON] = []  # 该卡槽内的卡牌元素

        self.child_offset = (0, 0)  # 子元素相对于卡槽的位置偏移

        self._locked_for: Optional[DRAGGABLEBUTTON] = None

        self._friend_slots: list["DraggableButtonSlot"] = [self]  # 友邻卡槽列表

    def set_locked_for(self, ui:Optional[DRAGGABLEBUTTON]):
        if self._locked_for is not None and ui is not None:
            raise ValueError("Slot is already locked for another UI")
        self._locked_for = ui

    def get_locked_for(self) -> Optional[DRAGGABLEBUTTON]:
        return self._locked_for

    def is_locked(self) -> bool:
        return self._locked_for is not None

    @property
    def child_like(self):
        if self.has_child:
            assert self.child != self._locked_for, "Slot has child but locked_for is not None"
            return self.child
        else:
            return self._locked_for

    @property
    def friend_slots(self) -> Sequence["DraggableButtonSlot"]:
        return self._friend_slots

    def add_friend_slot(self, slot: "DraggableButtonSlot"|Sequence["DraggableButtonSlot"]) -> None:
        if isinstance(slot, Sequence):
            for s in slot:
                self.add_friend_slot(s)
            return
        if slot not in self._friend_slots:
            self._friend_slots.append(slot)
            slot.add_friend_slot(self)

    def add_child(self, child: DRAGGABLEBUTTON) -> None:
        if self.child is None:
            if child not in self._sub_ui_elements:
                if self._locked_for is not None and child == self._locked_for:
                    self._locked_for = None
                super().add_child(child)
            else:
                pass
        else:
            raise ValueError("{} can only contain one sub_ui_element".format(type(self).__name__))
            # self.child.remove()
            # super().add_child(child)

    def _calc_child_pos(self, child:DraggableButton) -> Tuple[int, int]:
        return self.child_offset

    @property
    def has_child(self) -> bool:
        return len(self._sub_ui_elements) > 0
    
    @property
    def has_child_like(self) -> bool:
        return self.has_child or self.is_locked()

    @property
    def child(self) -> Optional[DRAGGABLEBUTTON]:
        return self._sub_ui_elements[0] if self.has_child else None

class DraggableButtonPathToSlotAnimation(PathAnimation[DraggableButton]):
    def __init__(self, ui: "DraggableButton", duration: float, target_slot: "DraggableButtonSlot") -> None:
        start_pos = np.array(ui.get_rel_rect(ui.lift_to).topleft)
        target_pos = np.array(target_slot.get_rel_rect(ui.lift_to).topleft) + np.array(target_slot.child_offset)
        path = [start_pos, target_pos]
        super().__init__(ui, duration, path)

        self.target_slot = target_slot

        self._not_move_node_when_finish = False  # 是否不移动节点到提升层

    def set_not_move_node_when_finish(self, value:bool = True):
        self._not_move_node_when_finish = value

    def start_callback(self):
        if self.ui.parent != self.ui.lift_to:
            self.ui.move_node_to(self.ui.lift_to)
        self.target_slot.set_locked_for(self.ui)

            # self.target_slot._sub_ui_elements.append(self.ui)  # 临时加入目标槽，避免被其他槽检测到
    
    def finish_callback(self):
        super().finish_callback()
        if not self._not_move_node_when_finish:
            self.ui.move_node_to(self.target_slot)

class DraggableButtonFlashToSlotAnimation(FlashMoveAnimation[DraggableButton]):
    def __init__(self, ui: "DraggableButton", duration: float, target_slot: "DraggableButtonSlot") -> None:
        dest = np.array(target_slot.get_abs_rect().topleft) + np.array(target_slot.child_offset)
        super().__init__(ui, duration, dest)

        self.target_slot = target_slot

    def start_callback(self):
        if self.ui.parent != self.ui.lift_to:
            self.target_slot.set_locked_for(self.ui)
            self.ui.move_node_to(self.ui.lift_to)
    
    def finish_callback(self):
        super().finish_callback()
        self.ui.move_node_to(self.target_slot)

class TextLabel(CCGUI[PARENT_TYPE], Generic[PARENT_TYPE]):
    def __init__(self, parent, rect:RectLike, text:str|dict):
        super().__init__(parent, rect, text)
        self.bg_bliter.set_bg_color("normal", self.ui_manager.global_bg)
        self.bg_bliter.set_bg_color("hovered", self.ui_manager.global_bg)
        self.bg_bliter.set_bg_color("pressed", self.ui_manager.global_bg)
        self.bg_bliter.set_border_color("normal",   (-1, -1, -1))
        self.bg_bliter.set_border_color("hovered",  (-1, -1, -1))
        self.bg_bliter.set_border_color("pressed",  (-1, -1, -1))

        self._binding_value_last_time = None

    def _update(self, new_time: float):
        super()._update(new_time)
        current_value = self.get_binding_value()
        if current_value != self._binding_value_last_time and current_value is not None:
            self._binding_value_last_time = current_value
            self.set_text(current_value)
            self.set_draw_required()

    def get_binding_value(self) -> str | None:
        return None

class EditableText(TextLabel[PARENT_TYPE], Generic[PARENT_TYPE]): 
    def __init__(self, parent, rect:RectLike, text:str|dict):

        self._is_editing = False  # 是否处于编辑状态
        self._is_editable = False  # 是否允许编辑
        self._edit_done = False  # 是否完成编辑
        super().__init__(parent, rect, text)

        self.bg_bliter.set_bg_color("normal",  None)
        self.bg_bliter.set_bg_color("hovered", None)
        self.bg_bliter.set_bg_color("pressed", None)
        self.bg_bliter.set_border_color("normal",  None)
        self.bg_bliter.set_border_color("hovered", None)
        self.bg_bliter.set_border_color("pressed", None)


    @property
    def ui_depth(self):
        additional_depth = 100 if self._is_editing else 0
        return super().ui_depth + additional_depth

    def is_editing(self):
        return self._is_editing
    
    def is_editable(self):
        return self._is_editable

    def set_editable(self, value:bool):
        self._is_editable = value
        if not value:
            self._is_editing = False

    def clicked_callback(self, event: pygame.Event, delta_time: float = 0):
        if self.is_editable():
            self._is_editing = True
            self.set_draw_required()

    def set_text(self, text:str|dict, edit_override:bool = False):
        if self._is_editing:
            if edit_override:
                return super().set_text(text)
            else:
                return
        else:
            return super().set_text(text)

    def check_edited(self):
        if self._edit_done:
            self._edit_done = False
            return True
        return False

    def handle_event(self, event:pygame.event.Event, delta_time:float):
        super().handle_event(event, delta_time)
        if self._is_editing:
            # 接受键盘输入
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN:
                    self._is_editing = False
                    self._edit_done = True
                    self.set_draw_required()
                elif event.key == pygame.K_BACKSPACE:
                    current_text = self.get_current_text()
                    if len(current_text) > 0:
                        new_text = current_text[:-1]
                        self.set_text(new_text, edit_override=True)
                        self.set_draw_required()
                else:
                    char = event.unicode
                    if char.isprintable():
                        current_text = self.get_current_text()
                        new_text = current_text + char
                        self.set_text(new_text, edit_override=True)
                        self.set_draw_required()
            if event.type == pygame.MOUSEBUTTONDOWN:
                if not self.get_abs_rect().collidepoint(event.pos):
                    self._is_editing = False
                    self.set_draw_required()

    def _draw_bg(self, screen: pygame.Surface):
        if self._is_editing:
            self.bg_bliter.set_bg_color("normal",  (100, 100, 150))
            self.bg_bliter.set_bg_color("hovered", (100, 100, 150))
            self.bg_bliter.set_bg_color("pressed", (100, 100, 150))
        else:
            self.bg_bliter.set_bg_color("normal",  None)
            self.bg_bliter.set_bg_color("hovered", None)
            self.bg_bliter.set_bg_color("pressed", None)

        return super()._draw_bg(screen)

class TextWithIcon(EditableText[PARENT_TYPE], Generic[PARENT_TYPE]):
    def __init__(self, parent, rect:RectLike, text:str|dict, icon:Optional[pygame.Surface] = None, text_scale_ratio:float = 1.0):
        super().__init__(parent, rect, text)
        self.icon_margin = 0  # 图标边缘间距
        self.text_scale_ratio = text_scale_ratio  # 文本占按钮宽度的比例

        if self.rect.width > self.rect.height:
            text_x = self.rect.height
            text_y = 0
            text_w = self.rect.width - self.rect.height
            text_h = self.rect.height
        else:
            text_x = 0
            text_y = self.rect.width
            text_w = self.rect.width
            text_h = self.rect.height - self.rect.width

        icon = icon if icon is not None else self.ui_manager.load_sys_icon("default", scale=self.icon_scale)
        icon = pygame.transform.smoothscale(icon, (self.icon_scale, self.icon_scale))
        self.icon = icon
        self.icon_rect = pygame.Rect(self.icon_margin, self.icon_margin, self.icon_scale, self.icon_scale)
        self.icon_surf = pygame.Surface(self.icon_rect.size, pygame.SRCALPHA)

        self.text_rect = pygame.Rect(text_x, text_y, text_w, text_h)
        self.text_surf = pygame.Surface(self.text_rect.size, pygame.SRCALPHA)

        self.text_bliter.set_font_size(self.font_size)

        # self = EditableText(self, pygame.Rect(text_x, text_y, text_w, text_h), text)

    def _draw(self, screen: pygame.Surface):
        # super()._draw(screen) # 先绘制背景
        # ui_icon_rect = self.ui_icon_rect.clip(screen.get_rect())
        # icon_sub_screen = screen.subsurface(ui_icon_rect)
        # rect = screen.get_rect()
        # icon_sub_screen.blit(self.icon, rect)
        self.icon_surf.fill((0, 0, 0, 0))
        self._draw_bg(self.icon_surf)
        self.icon_surf.blit(self.icon, (0, 0), self.icon_surf.get_rect())  # 绘制图标
        self._draw_child_ui(screen, self.icon_surf, self.icon_rect)

        self.text_surf.fill((0, 0, 0, 0))
        super()._draw(self.text_surf)
        self._draw_child_ui(screen, self.text_surf, self.text_rect)  # 清空文本区域


    @property
    def icon_scale(self):
        return min(self.rect.width - self.icon_margin * 2, self.rect.height - self.icon_margin * 2)
    
    @property
    def icon_lt(self):
        return (self.icon_margin, self.icon_margin)
    
    @property
    def font_size(self):
        return int(round(self.icon_scale * self.text_scale_ratio * 0.6))