import pygame
import abc
import enum
from typing import TypedDict, Optional, Union, List, Tuple, Generic, TypeVar
from ..utils.json import load_json
from ..utils.timer import Timer
import os
from pygame.typing import RectLike
import numpy as np
import matplotlib.pyplot as plt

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
    theme_luminance: str  # 主题亮度 'light' 或 'dark'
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

def load_style(style: StyleDictParaType) -> StyleDict:
    if style is None:
        return load_json(r"src\interface\theme\default.json")
    elif isinstance(style, str):
        return load_json(style)
    elif isinstance(style, dict):
        return style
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
            self.screen_size:tuple[int, int] = screen_size

            self.mainscreen:CCGMainScreen = None

            self.tree_inited = False
            self._ui_list:list[_CCGUIBase] = []

            self.all_style:dict[str, StyleDict] = load_style(style)
            self._language = "cn"  # 设置默认语言为中文 'en' 英文 'cn' 中文

            # 管理icons
            self.piece_config = load_json(r"src/service/config/piece.json")
            self.tech_config = load_json(r"src/service/config/tech.json")
            self.piece_icons:dict[str, dict[int, pygame.Surface]] = {}
            self.tech_icons:dict[str, dict[int, pygame.Surface]] = {}
            self.sys_icons:dict[str, dict[int, pygame.Surface]] = {}

            self.last_processing_ui:list[_CCGUIBase] = []

            self.theme_luminance = self.get_style()["theme_luminance"]

            self.__initialized = True

    def set_tree_inited(self):
        self.tree_inited = True
        self.mainscreen = CCGMainScreen()
        self.mainscreen.set_draw_required(find_collide_ui=False)
        for ui in self.tranverse_ui(self.mainscreen):
            if isinstance(ui, CCGUIBBackground):
                ui.exclude_foreground()

    @property
    def ui_list(self):
        if self.mainscreen.check_tree_updated():
            self._ui_list = []
            self._ui_list.extend(self.tranverse_ui(self.mainscreen))
            self._ui_list.sort(key=lambda x: x.ui_depth, reverse=True) # 深度大的在前面
        return self._ui_list

    def tranverse_ui(self, ui: "_CCGUIBase"):
        yield ui
        for sub_ui in ui.sub_ui_elements:
            yield from self.tranverse_ui(sub_ui)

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
    def global_bg(self):
        bg = self.get_style().get("global_bg", None)
        if bg is None:
            return (0, 0, 0)
        elif isinstance(bg, str):
            return pygame.Color(bg)
        else:
            return bg


    def find_ui(self, pos:Tuple[int, int], margin_ratio:float = 0.0, depth_threshold = 100) -> list["_CCGUIBase"]:
        found_ui = []
        for ui in self.ui_list:
            if ui.ui_depth > depth_threshold:
                found_ui.append(ui) # 深度超过阈值直接获取
                continue
            if isinstance(ui, CCGMainScreen):
                continue
            if ui.is_visible() and ui.is_enabled():
                if margin_ratio == 0:
                    rect = ui.get_abs_rect()
                else:
                    rect = ui.get_abs_rect().copy()
                    rect.inflate_ip(margin_ratio * rect.width, margin_ratio * rect.height)
                if rect.collidepoint(pos):
                    found_ui.append(ui)
        return found_ui

    def process_events(self, event:pygame.event.Event, time_delta: float):
        if event.type in [pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION]:
            ui_relevant = self.find_ui(event.pos, margin_ratio=0.0, depth_threshold = 100)  # 预先找到所有相关的UI元素
            if len(ui_relevant) == 0:
                return
        else:
            ui_relevant = [ui for ui in self.ui_list if isinstance(ui, EditableText) and ui.is_visible() and ui.is_enabled()]
        # 根据其深度排序
        max_depth = max([ui.ui_depth for ui in ui_relevant], default=0)
        ui_relevant = [ui for ui in ui_relevant if ui.ui_depth == max_depth]

        ui_relevant_to_check = list(set(ui_relevant).union(self.last_processing_ui))
        for ui in ui_relevant_to_check:
            ui.handle_event(event, time_delta)
        self.last_processing_ui = ui_relevant

    def update(self, time_delta: float):
        for ui in self.ui_list:
            if ui.is_visible() and ui.is_enabled():
                ui.update(time_delta)

    def response_ui_event(self):
        if self.mainscreen is not None:
            self.mainscreen.response_ui_event()

    def draw_ui(self, screen:pygame.Surface):
        self.mainscreen.draw(screen)

    def _load_icon(self, icon_path, size:Optional[tuple[int, int]] = None) -> pygame.Surface:
        if os.path.exists(icon_path) == False:
            icon_path = "assets/piece_icons/default.png"
        icon = pygame.image.load(icon_path).convert_alpha()
        if size is not None:
            icon = pygame.transform.smoothscale(icon, size)
        if self.theme_luminance == "dark":
            arr = pygame.surfarray.pixels3d(icon)
            arr[:] = 255 - arr
            del arr
        return icon    

    def get_piece_text(self, piece_name:str) -> str:
        return self.piece_config.get(piece_name, {}).get("text", {}).get(self.language, "???")

    def load_piece_icon(self, piece_name:str, scale:int = 40) -> pygame.Surface:
        """加载棋子图标"""
        if piece_name in self.piece_icons and scale in self.piece_icons[piece_name]:
            return self.piece_icons[piece_name][scale]

        icon_path = self.piece_config.get(piece_name, {}).get("icon", "assets/piece_icons/default.png")
        self.piece_icons.setdefault(piece_name, {})[scale] = self._load_icon(icon_path, size=(scale, scale))
        return self.piece_icons[piece_name][scale]

    def load_sys_icon(self, icon_name:str, scale:int = 40) -> pygame.Surface:
        """加载系统图标"""
        if icon_name in self.sys_icons and scale in self.sys_icons[icon_name]:
            return self.sys_icons[icon_name][scale]
        icon_path = f"assets/sys_icons/{icon_name}.png"
        self.sys_icons.setdefault(icon_name, {})[scale] = self._load_icon(icon_path, size=(scale, scale))
        return self.sys_icons[icon_name][scale]

class _CCGUIBase(abc.ABC, Generic[OPTIONAL_PARENT_TYPE]):
    STATE_NORMAL = 0
    STATE_HOVER = 1
    STATE_PRESSED = 2

    instances = {}

    def __new__(cls, *args, **kwargs):
        instance = super(_CCGUIBase, cls).__new__(cls)
        cls.instances.setdefault(cls, []).append(instance)
        instance.ui_name = f"{cls.__name__}_{len(cls.instances[cls])}"
        return instance

    def __init__(self, parent: Optional["_CCGUIBase"], rect: Optional[RectLike]):
        self.ui_name = "" if not hasattr(self, 'ui_name') else self.ui_name

        self.ui_manager = CCGUIManager()

        self.tree_updated = False
        self.tree_visibility_updated = False
        self.sub_ui_elements: list[_CCGUIBase] = []

        if parent is not None and not isinstance(parent, _CCGUIBase):
            raise ValueError("parent must be a _CCGUIBase or None")
        elif parent is None:
            self.parent:OPTIONAL_PARENT_TYPE = None
        else:
            parent.add_child(self)

        if rect is None:
            self.rect = pygame.Rect(0, 0, self.ui_manager.screen_size[0], self.ui_manager.screen_size[1])
        elif isinstance(rect, pygame.Rect):
            self.rect = rect
        elif isinstance(rect, (list, tuple, np.ndarray)):
            assert len(rect) == 4, "rect must be (x, y, width, height)"
            self.rect = pygame.Rect(int(rect[0]), int(rect[1]), int(rect[2]), int(rect[3]))
        else:
            raise ValueError("rect must be pygame.Rect or tuple/list/ndarray")

        self.style:StyleDict = self.ui_manager.get_style()

        self._draw_required = True  # 标记是否需要重新绘制

        self._visible = True  # 是否可见
        self._enabled = True  # 是否可用
        
        self.state = _CCGUIBase.STATE_NORMAL

        self._is_clicked = False

        self._ui_depth = -1

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} name={self.ui_name} parent={self.parent.ui_name if self.parent else 'None'} rect={self.rect}>"

    def add_child(self, child: "_CCGUIBase"):
        if isinstance(child, _CCGUIBase):
            self.sub_ui_elements.append(child)
            child.parent = self
        else:
            raise ValueError("Only CardChessUI or CardChessUIContainer can be added as child")
        self.set_tree_updated()

    def remove_child(self, child: "_CCGUIBase"):
        if child in self.sub_ui_elements:
            self.sub_ui_elements.remove(child)
            child.parent = None
        self.set_tree_updated()

    def move_node_to(self, new_parent: "_CCGUIBase"):
        assert isinstance(new_parent, _CCGUIBase), "new_parent must be a _CCGUIBase"
        self_abs_rect = self.get_abs_rect()
        
        if self.parent is not None:
            self.parent.remove_child(self)
        new_parent.add_child(self)
        self._ui_depth = -1  # 重置深度，重新计算

        # 计算在新父对象内的相对坐标
        new_parent_abs_rect = new_parent.get_abs_rect()
        self.rect.x = self_abs_rect.x - new_parent_abs_rect.x
        self.rect.y = self_abs_rect.y - new_parent_abs_rect.y
        
        self.set_tree_updated()

    def set_tree_updated(self):
        self.tree_updated = True
        if self.parent is not None:
            self.parent.set_tree_updated()

    def clear_tree_updated(self, self_only=False):
        self.tree_updated = False
        if not self_only:
            for ui in self.sub_ui_elements:
                ui.clear_tree_updated(self_only=True)

    def check_tree_updated(self, self_only=False):
        if self.tree_updated:
            self.clear_tree_updated(self_only=self_only)
            return True
        return False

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

    @property
    def x(self) -> int:
        return self.rect.x

    @property
    def y(self) -> int:
        return self.rect.y
        
    @property
    def width(self) -> int:
        return self.rect.width
        
    @property
    def height(self) -> int:
        return self.rect.height
        
    @property
    def left(self):
        return self.x
    
    @property
    def right(self):
        return self.x + self.width
    
    @property
    def top(self):
        return self.y
    
    @property
    def bottom(self):
        return self.y + self.height

    def get_related_rect(self):
        return self.get_abs_rect()

    def set_draw_required(self, recursion=True, find_collide_ui=True):
        if self.ui_manager.tree_inited == False:
            return

        self._draw_required = True
        if recursion:
            for ui in self.sub_ui_elements:
                ui.set_draw_required(recursion, find_collide_ui=find_collide_ui)

        if find_collide_ui:
            # 全局查找与自己的rect重叠的控件
            related_rect = self.get_related_rect()
            related_rect_array = np.zeros((related_rect.width, related_rect.height), dtype=bool)
            to_update_uis: list[_CCGUIBase] = []
            for ui in self.ui_manager.ui_list:
                if ui == self:
                    continue
                if ui.is_visible():
                    ui_abs_rect = ui.get_abs_rect()
                    if related_rect.colliderect(ui_abs_rect):
                        to_update_uis.append(ui)
            
            for ui in to_update_uis:
                ui.set_draw_required(recursion=False, find_collide_ui=False)

    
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
        self._visible = value
        # for ui in self.sub_ui_elements:
        #     ui.set_visible(value)
        self.set_draw_required()
        self.set_tree_visibility_updated()
    
    def set_tree_visibility_updated(self):
        self.tree_visibility_updated = True
        if self.parent is not None:
            self.parent.set_tree_visibility_updated()
    
    def clear_tree_visibility_updated(self, self_only=False):
        self.tree_visibility_updated = False
        if not self_only:
            for ui in self.sub_ui_elements:
                ui.clear_tree_visibility_updated(self_only=True)

    def check_tree_visibility_updated(self, self_only=False):
        if self.tree_visibility_updated:
            self.clear_tree_visibility_updated(self_only=self_only)
            return True
        return False

    def is_enabled(self):
        return self._enabled

    def set_enabled(self, value:bool):
        self._enabled = value
        # for ui in self.sub_ui_elements:
        #     ui.set_enabled(value)
        self.set_draw_required()

    def _handle_event_normal(self, event:pygame.event.Event, delta_time:float):
        new_state  = self.state
        if event.type == pygame.MOUSEMOTION:
            if self.get_abs_rect().collidepoint(event.pos):
                if self.state != _CCGUIBase.STATE_PRESSED:
                    new_state = _CCGUIBase.STATE_HOVER      # 鼠标悬停时状态变为悬停
            else:
                if self.state != _CCGUIBase.STATE_PRESSED:
                    new_state = _CCGUIBase.STATE_NORMAL     # 鼠标离开时状态变为正常状态
        return new_state
        
    def _handle_event_hover(self, event:pygame.event.Event, delta_time:float):
        new_state  = self.state
        if event.type == pygame.MOUSEBUTTONDOWN:
            if self.get_abs_rect().collidepoint(event.pos):
                new_state = _CCGUIBase.STATE_PRESSED          # 按钮点击时状态变为点击状态
        elif event.type == pygame.MOUSEMOTION:
            if not self.get_abs_rect().collidepoint(event.pos):
                if self.state != _CCGUIBase.STATE_PRESSED:
                    new_state = _CCGUIBase.STATE_NORMAL     # 鼠标离开时状态变为正常状态
        return new_state
    
    def _handle_event_pressed(self, event:pygame.event.Event, delta_time:float):
        new_state  = self.state
        if event.type == pygame.MOUSEBUTTONUP:
            if self.get_abs_rect().collidepoint(event.pos):
                new_state = _CCGUIBase.STATE_HOVER   # 按钮释放时，指针还在按钮上，状态变为悬停状态
                self._is_clicked = True
                self.clicked_callback(event, delta_time)
            else:
                new_state = _CCGUIBase.STATE_NORMAL  # 按钮释放时，指针不在按钮上，状态变为正常状态
        return new_state

    def to_normal_callback(self, event:pygame.event.Event, delta_time:float = 0):
        pass

    def to_hovered_callback(self, event:pygame.event.Event, delta_time:float = 0):
        pass

    def to_pressed_callback(self, event:pygame.event.Event, delta_time:float = 0):
        pass

    def clicked_callback(self, event:pygame.event.Event, delta_time:float = 0):
        pass

    def handle_event(self, event, delta_time:float):
        """
        处理按钮的事件，检测是否被点击或悬停
        :param event: 传入的 pygame 事件
        """
        last_state = self.state
        new_state  = self.state
        if self.state == _CCGUIBase.STATE_NORMAL:
            new_state = self._handle_event_normal(event, delta_time)
        elif self.state == _CCGUIBase.STATE_HOVER:
            new_state = self._handle_event_hover(event, delta_time)
        elif self.state == _CCGUIBase.STATE_PRESSED:
            new_state = self._handle_event_pressed(event, delta_time)

        if last_state != new_state:
            self.set_draw_required()
            if new_state == _CCGUIBase.STATE_NORMAL:
                self.to_normal_callback(event, delta_time)
            elif new_state == _CCGUIBase.STATE_HOVER:
                self.to_hovered_callback(event, delta_time)
            elif new_state == _CCGUIBase.STATE_PRESSED:
                self.to_pressed_callback(event, delta_time)
        # self.set_global_updated()

        self.state = new_state

    def _response_ui_event(self):
        pass

    def response_ui_event(self):
        if self.is_visible() and self.is_enabled():
            self._response_ui_event()
        for ui in self.sub_ui_elements:
            ui.response_ui_event()

    @property
    def is_hovered(self):
        return self.state == _CCGUIBase.STATE_HOVER

    @property
    def is_pressed(self):
        return self.state == _CCGUIBase.STATE_PRESSED
    
    def find_ui(self, pos:Tuple[int, int]) -> list["ButtonBase"]:
        found_ui = self.ui_manager.find_ui(pos)
        found_ui = [b for b in found_ui if b != self]
        return found_ui

    def check_clicked(self):
        clicked = self._is_clicked
        self._is_clicked = False
        return clicked

    @abc.abstractmethod
    def _draw(self, screen:pygame.Surface):
        pass

    def draw(self, screen:pygame.Surface):
        if self.draw_required:
            self._draw(screen)
        for ui in self.sub_ui_elements:
            self_range = self.rect.copy()
            self_range.x = 0
            self_range.y = 0
            crop_rect = ui.rect.clip(self_range)
            if crop_rect.width == 0 or crop_rect.height == 0:
                continue
            sub_screen = screen.subsurface(crop_rect)
            if ui.is_visible():
                ui.draw(sub_screen)
        self.clear_draw_required()

    def update(self, delta_time:float):
        pass

    def hide(self):
        self.set_visible(False)

    def show(self):
        self.set_visible(True)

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
            self.__initialized = True

    def _draw(self, screen: pygame.Surface):
        pass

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

    def exclude_foreground(self):
        """将其他可见 UI 的区域挖空（设为透明 alpha=0）"""
        # 正确的形状： (height, width, 4)
        w, h = self.rect.width, self.rect.height

        self.back_ground_array = np.zeros((h, w, 4), dtype=np.uint8)

        # 先填充背景颜色 + 默认不透明（或看你需要）
        bg = np.array(list(self.ui_manager.global_bg) + [255], dtype=np.uint8)
        self.back_ground_array[:, :] = bg

        # 每次重算前，先恢复为不透明背景
        bg_rgb = np.array(list(self.ui_manager.global_bg), dtype=np.uint8)
        self.back_ground_array[:, :, :3] = bg_rgb
        self.back_ground_array[:, :, 3] = 255

        for ui in self.ui_manager.tranverse_ui(self):
            if ui == self:
                continue
            if not ui.is_visible(self):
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

        self.back_ground_array

    def _draw(self, screen: pygame.Surface):
        if self.check_tree_updated(True) or self.check_tree_visibility_updated(True):
            self.exclude_foreground()

        h, w, _ = self.back_ground_array.shape
        # frombuffer 需要 size=(width, height)，数组必须是 (h, w, 4)
        surf = pygame.image.frombuffer(
            self.back_ground_array.tobytes(),
            (w, h),
            "RGBA"
        ).convert_alpha()

        # 这张背景通常应该先画（在所有前景之下）；
        # 如果你选择最后画，也没问题——因为前景区域 alpha=0 被挖掉了
        screen.blit(surf, (0, 0))

class CCGUI(_CCGUIBase[PARENT_TYPE], Generic[PARENT_TYPE]):
    def __init__(self, parent: Union["CCGUI", CCGUIBBackground, CCGMainScreen], rect: Optional[RectLike], text:str|dict = ""):
        super().__init__(parent, rect)

        self.set_text(text)

        # 检查rect是否在父元素内
        parent_rect = parent.rect.copy()
        parent_rect.x = 0
        parent_rect.y = 0
        if not parent_rect.contains(self.rect):
            raise ValueError("Child rect is out of bounds")

    @property
    def font_size(self):
        return self.style["font"]["size"]

    @property
    def font(self):
        return pygame.font.SysFont(self.style["font"]["name"], self.font_size)

    def set_text(self, text:str|dict):
        if isinstance(text, str):
            self.text = {"cn": text, "en": text}
        elif isinstance(text, dict):
            assert "cn" in text and "en" in text, "Text dict must contain 'cn' and 'en' keys"
            self.text = text

    def get_current_text(self) -> str:
        return self.text[self.ui_manager.language]

    def _draw(self, screen: pygame.Surface):
        pass

class ButtonBase(CCGUI[PARENT_TYPE], Generic[PARENT_TYPE]):
    def __init__(self, parent:PARENT_TYPE, rect:RectLike, text:str|dict):
        super().__init__(parent, rect, text)

        self.image:Optional[pygame.Surface] = None
        self.normal_image:Optional[pygame.Surface] = None
        self.hovered_image:Optional[pygame.Surface] = None
        self.selected_image:Optional[pygame.Surface] = None
        self.disabled_image:Optional[pygame.Surface] = None

    def clear_last_blited(self, screen):
        pygame.draw.rect(screen, self.ui_manager.global_bg, screen.get_rect())

    def draw_normal(self, screen):
        pass

    def draw_hovered(self, screen):
        pass

    def draw_pressed(self, screen):
        pass

    def _blit_image(self, screen:pygame.Surface, image:pygame.Surface):
        rect = screen.get_rect()
        scaled_image = pygame.transform.scale(image, rect.size)
        screen.blit(scaled_image, rect)

    def _draw(self, screen):
        """
        绘制按钮到屏幕上
        :param screen: 游戏的屏幕 surface
        """
        # 绘制当前按钮区域内的背景
            # self.clear_last_blited(screen)

        # 根据当前按钮状态选择颜色
        if self.state == _CCGUIBase.STATE_NORMAL:
            self.draw_normal(screen)
            image = self.image if self.image else self.normal_image
            if image:
                self._blit_image(screen, image)
        elif self.state == _CCGUIBase.STATE_HOVER:
            self.draw_hovered(screen)
            image = self.image if self.image else self.hovered_image
            if image:
                self._blit_image(screen, image)
        elif self.state == _CCGUIBase.STATE_PRESSED:
            self.draw_pressed(screen)
            image = self.image if self.image else self.selected_image
            if image:
                self._blit_image(screen, image)

        # 绘制文本
        text_str = self.get_current_text()
        if text_str != "":
            text_surface = self.font.render(text_str, True, self.style.get("normal_text", (255, 255, 255)))  # 白色文本
            text_rect = text_surface.get_rect(center=screen.get_rect().center)
            screen.blit(text_surface, text_rect)            

class InterfaceButton(ButtonBase[PARENT_TYPE], Generic[PARENT_TYPE]):
    def _draw_button(self, screen:pygame.Surface, color_bg, color_border):
        # 绘制按钮背景、边框
        pygame.draw.rect(screen, color_bg, screen.get_rect())
        pygame.draw.rect(screen, color_border, screen.get_rect(), 2)

    def draw_normal(self, screen:pygame.Surface):
        color_bg = self.style.get("normal_bg")
        color_border = self.style.get("normal_border")
        self._draw_button(screen, color_bg, color_border)

    def draw_hovered(self, screen:pygame.Surface):
        color_bg = self.style.get("hovered_bg")
        color_border = self.style.get("hovered_border")
        self._draw_button(screen, color_bg, color_border)

    def draw_pressed(self, screen:pygame.Surface):
        color_bg = self.style.get("pressed_bg")
        color_border = self.style.get("pressed_border")
        self._draw_button(screen, color_bg, color_border)

class DraggableButton(ButtonBase[PARENT_TYPE], Generic[PARENT_TYPE]):
    _HOVERED_ON_OTHER_TIME_THRESHOLD = 1.0
    # 可拖动按钮
    def __init__(self, parent:PARENT_TYPE, rect:RectLike, text:str|dict):
        super().__init__(parent, rect, text)
        self._last_rect = self.get_abs_rect().copy()  # 上次绘制时的矩形区域
        self.last_press_pos = (0, 0)  # 上次按下时的鼠标位置

        self.last_hovered_on_other:Optional[ButtonBase] = None  # 上次悬停在其他按钮上
        self.hovered_on_other_timer = Timer(1)  # 悬停在其他按钮上的时间
        self.rect_origin = (self.x, self.y)  # 初始位置

        self.origin_parent:PARENT_TYPE = parent  # 初始父元素

    def handle_event(self, event:pygame.event.Event, delta_time:float):
        super().handle_event(event, delta_time)
        if self.state == _CCGUIBase.STATE_PRESSED and event.type == pygame.MOUSEBUTTONDOWN:
            self.last_press_pos = event.pos

    def to_pressed_callback(self, event:pygame.event.Event, delta_time:float = 0):
        self.move_node_to(self.ui_manager.mainscreen)

    def draging_release_callback(self, event:pygame.event.Event, delta_time:float = 0):
        # 释放时，复位位置
        self.move_node_to(self.origin_parent)
        self.rect.x, self.rect.y = self.rect_origin
        self.last_hovered_on_other = None
        self.hovered_on_other_timer.reset()

    def _handle_event_pressed(self, event:pygame.event.Event, delta_time:float):
        new_state  = self.state
        if event.type == pygame.MOUSEBUTTONUP:
            dest_button = self.find_ui(event.pos)
            for button in dest_button:
                if button != self and button.is_enabled() and button.is_visible():
                    self.release_on_other_callback(button)
                    self._is_clicked = False  # 避免重复点击
            new_state = self.draging_release_callback(event, delta_time)

        elif event.type == pygame.MOUSEMOTION:
            self._last_rect = self.get_abs_rect().copy()
            # 计算鼠标移动的距离
            dx = event.pos[0] - self.last_press_pos[0]
            dy = event.pos[1] - self.last_press_pos[1]
            # 更新按钮位置
            self.rect.x += dx
            self.rect.y += dy
            self.set_draw_required()
            self.last_press_pos = event.pos  # 更新上次按下时的鼠标位置

            # 检测是否悬停在其他按钮上
            dest_button = self.find_ui(event.pos)
            if len(dest_button) == 0:
                self.last_hovered_on_other = None
                self.hovered_on_other_timer.reset()
            else:
                button = dest_button[-1]  # 选择最上层的按钮
                if button != self.last_hovered_on_other:
                    self.hovered_on_other_timer.restart()
                    self.last_hovered_on_other = button
                else:
                    if self.hovered_on_other_timer.if_overflow():  # 悬停超过1秒触发
                        self.hovered_on_other_timer.restart()
                        self.hovered_on_other_callback(button)
        return new_state

    def get_related_rect(self):
        return self.get_abs_rect().union(self._last_rect)

    def release_on_other_callback(self, target:ButtonBase):
        print(f"Released on {target}")

    def hovered_on_other_callback(self, target:ButtonBase):
        print(f"Hovered over {target}")

class EditableText(CCGUI[PARENT_TYPE], Generic[PARENT_TYPE]): 
    def __init__(self, parent:PARENT_TYPE, rect:RectLike, text:str|dict):
        self._is_editing = False  # 是否处于编辑状态
        self._is_editable = False  # 是否允许编辑
        self._edit_done = False  # 是否完成编辑
        super().__init__(parent, rect, text)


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

    def set_text(self, text:str|dict, ignore_editing:bool = False):
        if self._is_editing and not ignore_editing:
            return 
        if isinstance(text, str):
            self.text = {"cn": text, "en": text}
        elif isinstance(text, dict):
            assert "cn" in text and "en" in text, "Text dict must contain 'cn' and 'en' keys"
            self.text = text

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
                        self.set_text(new_text, True)
                        self.set_draw_required()
                else:
                    char = event.unicode
                    if char.isprintable():
                        current_text = self.get_current_text()
                        new_text = current_text + char
                        self.set_text(new_text, True)
                        self.set_draw_required()
            if event.type == pygame.MOUSEBUTTONDOWN:
                if not self.get_abs_rect().collidepoint(event.pos):
                    self._is_editing = False
                    self.set_draw_required()

    def _draw(self, screen: pygame.Surface):
        if self.state == _CCGUIBase.STATE_NORMAL:
            bg_color = self.style.get("normal_bg", (50, 50, 50))
            txt_color = self.style.get("normal_text", (255, 255, 255))
        elif self.state == _CCGUIBase.STATE_HOVER:
            bg_color = self.style.get("hovered_bg", (70, 70, 70))
            txt_color = self.style.get("hovered_text", (255, 255, 255))
        elif self.state == _CCGUIBase.STATE_PRESSED:
            bg_color = self.style.get("pressed_bg", (90, 90, 90))
            txt_color = self.style.get("pressed_text", (255, 255, 255))

        if self._is_editing:
            bg_color = self.style.get("pressed_bg", (100, 100, 150))
            txt_color = self.style.get("pressed_text", (255, 255, 255))

        # 绘制背景
        pygame.draw.rect(screen, bg_color, screen.get_rect())

        # 绘制文本
        text_str = self.get_current_text()
        if text_str != "":
            text_surface = self.font.render(text_str, True, txt_color)  # 白色文本
            text_rect = text_surface.get_rect(center=screen.get_rect().center)
            screen.blit(text_surface, text_rect)    

class TextWithIcon(CCGUI[PARENT_TYPE], Generic[PARENT_TYPE]):
    def __init__(self, parent:PARENT_TYPE, rect:RectLike, text:str|dict, icon:Optional[pygame.Surface] = None, text_scale_ratio:float = 1.0):
        super().__init__(parent, rect, text)
        self.icon_margin = 0  # 图标边缘间距
        self.text_scale_ratio = text_scale_ratio  # 文本占按钮宽度的比例


        if self.width > self.height:
            text_x = self.height
            text_y = 0
            text_w = self.width - self.height
            text_h = self.height
        else:
            text_x = 0
            text_y = self.width
            text_w = self.width
            text_h = self.height - self.width

        self.ui_icon = InterfaceButton(self, pygame.Rect(self.icon_margin, self.icon_margin, self.icon_scale, self.icon_scale), text="")  # 图标按钮
        
        icon = icon if icon is not None else self.ui_manager.load_sys_icon("default", scale=self.icon_scale)
        icon = pygame.transform.smoothscale(icon, (self.icon_scale, self.icon_scale))
        self.ui_icon.image = icon

        self.ui_text = EditableText(self, pygame.Rect(text_x, text_y, text_w, text_h), text)

    @property
    def icon_scale(self):
        return min(self.rect.width - self.icon_margin * 2, self.rect.height - self.icon_margin * 2)
    
    @property
    def icon_lt(self):
        return (self.icon_margin, self.icon_margin)
    
    @property
    def font_size(self):
        return int(round(self.icon_scale * self.text_scale_ratio * 0.6))