import numpy as np
import pygame
import time


from typing import Optional
from .gui import CCGUIManager, ButtonBase, StyleDictParaType, CCGUI, _CCGUIBase, CCGUIManager, RectLike, ButtonBase, DraggableButton, DraggableButtonSlot, CCGUIBBackground, \
    Animation, FlashAnimation, PathAnimation, FlashMoveAnimation, DissolveDownAnimation, DraggableButtonPathToSlotAnimation, DraggableButtonFlashToSlotAnimation, surface_to_ndarray
from ..service.cardchess_base import Location, ChessBoardBase, ChessBoardTest, PieceBase, PieceInteraction
from ..service.camp import CampBase
from ..service.battle import Battle

import matplotlib.pyplot as plt



class PieceHurtAnimation(Animation):
    HURT_ICON_1:dict[int, pygame.Surface] = {}
    HURT_ICON_2:dict[int, pygame.Surface] = {}

    HURT1_CACHE:dict[tuple[int, int], pygame.Surface] = {}
    HURT2_CACHE:dict[tuple[int, int], pygame.Surface] = {}

    def __init__(self, ui: "_CCGUIBase", duration: float, type: "PieceInteraction.RESULT") -> None:
        super().__init__(ui, duration)
        self.type = type
        self.size = min(self.ui.rect.width, self.ui.rect.height)

        mgr = CCGUIManager()

        if self.size in PieceHurtAnimation.HURT_ICON_1:
            self.hurt_icon_1 = PieceHurtAnimation.HURT_ICON_1[self.size]
            self.hurt_icon_2 = PieceHurtAnimation.HURT_ICON_2[self.size]
        else:
            self.hurt_icon_1 = mgr.load_sys_icon("hurt1", scale=self.size).convert_alpha()
            self.hurt_icon_2 = mgr.load_sys_icon("hurt2", scale=self.size).convert_alpha()
            PieceHurtAnimation.HURT_ICON_1[self.size] = self.hurt_icon_1
            PieceHurtAnimation.HURT_ICON_2[self.size] = self.hurt_icon_2

        # 预计算图标的绘制位置（使其在 UI 区域中心）
        cx, cy = self.ui.rect.center
        w1, h1 = self.hurt_icon_1.get_size()
        w2, h2 = self.hurt_icon_2.get_size()
        self.icon1_pos = (int(cx - w1 // 2), int(cy - h1 // 2))
        self.icon2_pos = (int(cx - w2 // 2), int(cy - h2 // 2))

        # 时间片比例
        self.icon1_fadein_ratio  = 0.2     # 0.2 * duration
        self.icon2_delay_ratio   = 0.1     # 0.1 * duration delay
        self.icon2_fadein_ratio  = 0.2     # 0.2 * duration fade-in
        self.hold_ratio          = 0.4     # 0.4 * duration hold

    @staticmethod
    def _alpha_piecewise(t: float, start: float, fade_in: float, hold: float, total: float) -> int:
        """
        分段线性包络：从 start 开始，fade_in 时间内 0->255，随后在 (total - (start+fade_in)) 时间线性衰减到 0。
        超界则返回 0。
        """
        if t <= start or t >= total:
            return 0
        x = t - start
        if x <= fade_in:
            a = x / max(fade_in, 1e-12)  # 0..1
            return int(max(0.0, min(1.0, a)) * 255)
        elif x <= fade_in + hold:
            return 255
        else:
            # 衰减阶段
            prev = fade_in + hold
            remain = total - (start + prev)
            if remain <= 0:
                return 0
            d = (x - prev) / remain  # 0..1
            a = 1.0 - max(0.0, min(1.0, d))
            return int(a * 255)

    def _animation_draw(self, screen: pygame.Surface):
        t = self.t_since_start
        T = self.duration

        # icon1：0 -> 0.3T 渐亮，然后衰减
        a1 = self._alpha_piecewise(
            t=t,
            start=0.0,
            fade_in=self.icon1_fadein_ratio * T,
            hold=self.hold_ratio * T,
            total=T
        )

        key1 = (a1, self.size)
        if self.type == PieceInteraction.RESULT_HURT_1:
            if a1 > 0:
                if key1 in PieceHurtAnimation.HURT1_CACHE:
                    s1 = PieceHurtAnimation.HURT1_CACHE[key1]
                else:
                    s1 = self.hurt_icon_1.copy()
                    s1.set_alpha(a1)
                    PieceHurtAnimation.HURT1_CACHE[key1] = s1
                screen.blit(s1, self.icon1_pos)
            return
        elif self.type == PieceInteraction.RESULT_HURT_2:
            # icon1 同 RESULT_HURT_1
            if a1 > 0:
                if key1 in PieceHurtAnimation.HURT1_CACHE:
                    s1 = PieceHurtAnimation.HURT1_CACHE[key1]
                else:
                    s1 = self.hurt_icon_1.copy()
                    s1.set_alpha(a1)
                    PieceHurtAnimation.HURT1_CACHE[key1] = s1
                screen.blit(s1, self.icon1_pos)

            # icon2：延迟 0.2T 开始，0.2T 渐亮，然后到 T 衰减到 0
            a2 = self._alpha_piecewise(
                t=t,
                start=self.icon2_delay_ratio * T,
                fade_in=self.icon2_fadein_ratio * T,
                hold=self.hold_ratio * T,
                total=T
            )
            key2 = (a2, self.size)
            if a2 > 0:
                if key2 in PieceHurtAnimation.HURT2_CACHE:
                    s2 = PieceHurtAnimation.HURT2_CACHE[key2]
                else:
                    s2 = self.hurt_icon_2.copy()
                    s2.set_alpha(a2)
                    PieceHurtAnimation.HURT2_CACHE[key2] = s2
                screen.blit(s2, self.icon2_pos)
            return

class ChessBoardGrid(CCGUI["ChessBoardContainer"]):
    def __init__(self, parent:"ChessBoardContainer", rect:RectLike):
        super().__init__(parent, rect)

        self.style = self.ui_manager.get_style("chessboard")  # 使用棋盘样式
        
        self.init_edges()

    @property
    def line_color(self):
        return self.style.get("line_color", (157, 157, 157))

    @property
    def odd_box_color(self):
        return self.style.get("odd_box_color", (55, 55, 55))

    @property
    def even_box_color(self):
        return self.style.get("even_box_color", (31, 31, 31))

    @property
    def board(self):
        return self.parent.chessboard
    
    @property
    def cell_size(self):
        return self.parent.cell_size

    def init_edges(self):
        assert self.board is not None, "ChessBoardGrid: board is not set"

        vertices_num = self.board.size[0] * self.board.size[1]
        self.edges:np.ndarray = np.zeros((vertices_num, vertices_num), dtype=np.int32)
        self.vertices:np.ndarray = np.zeros((vertices_num, 2), dtype=np.int32)  # 每个顶点的像素坐标

        for loc in self.board.location_list:
            for direc, edge in loc.edges.items():
                start_idx = self.board.xy2ind(edge.start.position)
                end_idx = self.board.xy2ind(edge.end.position)
                self.edges[start_idx, end_idx] = 1  # 有向边
            self.vertices[self.board.xy2ind(loc.position)] = loc.position  # 位置

    def handle_event(self, event, delta_time:float):
        pass


    def _draw(self, screen: pygame.Surface):
        line_color = self.line_color

        # # 画格子
        # for pos, pixel_pos in zip(self.parent.all_positions, self.parent.vertices_pixel_positions):
        #     box_colors = self.odd_box_color if pos[0] % 2 == pos[1] % 2 else self.even_box_color
        #     pygame.draw.rect(screen, box_colors, pygame.Rect((int(pixel_pos[0]), int(pixel_pos[1])), (self.parent.cell_size, self.parent.cell_size)))

        # 画网格线
        line_width = 2
        for i in range(self.edges.shape[0]):
            for j in range(i+1, self.edges.shape[1]):
                # 判断是直线还是斜线
                is_straight = self.vertices[i, 0] == self.vertices[j, 0] or self.vertices[i, 1] == self.vertices[j, 1]

                if self.edges[i, j] == 1 and self.edges[j, i] == 1:
                    if is_straight:
                        # 直线、双向，画直线（背景反色）
                        start_pos = self.parent.rel_vertices_pixel_positions[i] + np.array([self.parent.cell_size//2, self.parent.cell_size//2])
                        end_pos = self.parent.rel_vertices_pixel_positions[j] + np.array([self.parent.cell_size//2, self.parent.cell_size//2])
                        pygame.draw.line(screen, line_color, start_pos, end_pos, width=line_width)
                    else:
                        # 斜线、双向，不画
                        pass
                elif self.edges[i, j] == 1 or self.edges[j, i] == 1:
                    if is_straight:
                        # 直线、单向，画箭头
                        start_pos = self.parent.rel_vertices_pixel_positions[i] + np.array([self.parent.cell_size//2, self.parent.cell_size//2])
                        end_pos = self.parent.rel_vertices_pixel_positions[j] + np.array([self.parent.cell_size//2, self.parent.cell_size//2])
                        pygame.draw.line(screen, line_color, start_pos, end_pos, width=line_width)
                        # 画箭头头部(三角形等腰，在线的正中间，对称轴在线上)
                        # 计算箭头的大小
                        arrow_size = 10

                        # 计算箭头方向（单位向量）
                        direction = end_pos - start_pos
                        length = np.linalg.norm(direction)
                        unit_direction = direction / length  # 单位向量

                        # 计算箭头两侧的向量
                        perpendicular = np.array([-unit_direction[1], unit_direction[0]])  # 逆时针旋转90度，得到垂直方向

                        # 箭头的两个顶点
                        arrow_tip = end_pos  # 箭头的尖端，即线段的结束点
                        left_tip = end_pos - arrow_size * unit_direction + arrow_size * perpendicular
                        right_tip = end_pos - arrow_size * unit_direction - arrow_size * perpendicular

                        # 绘制箭头的三角形（顶点：箭头头部的三角形）
                        pygame.draw.polygon(screen, (200, 200, 200), [left_tip, right_tip, arrow_tip])
                else:
                    # 没有边，不画
                    pass

class ChessBoardBoxButton(DraggableButtonSlot["ChessBoardContainer", "PieceButton"]):
    def __init__(self, parent: "ChessBoardContainer", rect: pygame.Rect, pos_in_board: np.ndarray):
        super().__init__(parent, rect, "")

        self._selected = False  # 是否被选中
        self._pos_in_board = pos_in_board  # 棋盘上的位置
        self.style = self.ui_manager.get_style("chessboard")  # 使用棋盘样式
        
        self.bg_bliter.set_bg_color("normal",  self.box_color)
        self.bg_bliter.set_bg_color("hovered",  self.box_color)
        self.bg_bliter.set_bg_color("pressed",  self.box_color)
        self.set_no_border()

    @property
    def piece_button(self) -> Optional["PieceButton"]:
        return self.child

    @property
    def pos_in_board(self) -> np.ndarray:
        return self._pos_in_board

    @property
    def is_odd(self):
        return (self._pos_in_board[0] + self._pos_in_board[1]) % 2 == 1

    @property
    def box_color(self):
        return self.style.get("odd_box_color", (55, 55, 55)) if self.is_odd else self.style.get("even_box_color", (31, 31, 31))

    @property
    def hovered_color(self):
        return self.style.get("hovered_border", (97, 97, 97))
    
    @property
    def pressed_color(self):
        return self.style.get("pressed_border", (0, 78, 212))
    
    @property
    def selected_color(self):
        return self.style.get("active_border", (140, 220, 240))

    def is_enabled(self, relative_to: _CCGUIBase | None = None) -> bool:
        return super().is_enabled(relative_to) and \
            (self.parent.selected_piece_button is None or self.child == self.parent.selected_piece_button)

    def clicked_callback(self, event: pygame.event.Event, delta_time: float):
        if self._selected:
            self.parent.deselect_location()
        else:
            self.parent.select_location(self._pos_in_board)

    def set_selected(self):
        self._selected = True
        
        for sibling in self.parent.chessboard_box_buttons:
            if sibling != self:
                sibling.clear_selected() # 取消其他按钮的选中状态

        self.set_draw_required()

    def clear_selected(self):
        self._selected = False
        self.set_draw_required()

    def _draw_corner(self, screen:pygame.Surface, color):
        # 绘制角落
        screen_rect = screen.get_rect()
        corner_length = min(screen_rect.width, screen_rect.height) // 4
        line_width = 4
        pygame.draw.rect(screen, color, (screen_rect.left, screen_rect.top, corner_length, line_width))  # 左上水平线
        pygame.draw.rect(screen, color, (screen_rect.left, screen_rect.top, line_width, corner_length))  # 左上垂直线
        pygame.draw.rect(screen, color, (screen_rect.right - corner_length, screen_rect.top, corner_length, line_width))  # 右上水平线
        pygame.draw.rect(screen, color, (screen_rect.right - line_width, screen_rect.top, line_width, corner_length))  # 右上垂直线
        pygame.draw.rect(screen, color, (screen_rect.left, screen_rect.bottom - line_width, corner_length, line_width))  # 左下水平线
        pygame.draw.rect(screen, color, (screen_rect.left, screen_rect.bottom - corner_length, line_width, corner_length))  # 左下垂直线
        pygame.draw.rect(screen, color, (screen_rect.right - corner_length, screen_rect.bottom - line_width, corner_length, line_width))  # 右下水平线
        pygame.draw.rect(screen, color, (screen_rect.right - line_width, screen_rect.bottom - corner_length, line_width, corner_length))  # 右下垂直线

    def draw_normal(self, screen:pygame.Surface):
        pygame.draw.rect(screen, self.box_color, screen.get_rect())
        if self._selected and self.is_enabled():
            self._draw_corner(screen, self.selected_color if self._selected else (0, 0, 0))

    def draw_hovered(self, screen:pygame.Surface):
        pygame.draw.rect(screen, self.box_color, screen.get_rect())
        if not self.is_enabled():
            pass # 不可用时，不画边框
        else:
            self._draw_corner(screen, self.hovered_color)

    def draw_pressed(self, screen:pygame.Surface):
        pygame.draw.rect(screen, self.box_color, screen.get_rect())
        if not self.is_enabled():
            pass # 不可用时，不画边框
        else:
            self._draw_corner(screen, self.pressed_color)

    def _draw(self, screen: pygame.Surface):
        super()._draw(screen)
        if self.get_state() == self.STATE_NORMAL:
            self.draw_normal(screen)
        elif self.get_state() == self.STATE_HOVERED:
            self.draw_hovered(screen)
        elif self.get_state() == self.STATE_PRESSED:
            self.draw_pressed(screen)
        elif self.get_state() == self.STATE_DISABLED:
            self.draw_normal(screen)
        else:
            raise ValueError(f"Unknown state: {self.get_state()}")

class PieceButton(DraggableButton[ChessBoardBoxButton]):
    def __init__(self, parent: ChessBoardBoxButton, rect: RectLike, piece:PieceBase|str|np.ndarray):
        super().__init__(parent, rect, "")

        self.set_no_border()
        self.set_no_background()

        self.chessboard_container:ChessBoardContainer = self.origin_parent.parent  # 所属的棋盘格子按钮

        # self.lift_to = self.chessboard_container  # 拖动时提升到的层级
        self.set_piece(piece) 
        self._selected = False

    @property
    def binding_ui_list(self):
        if isinstance(self.parent, ChessBoardBoxButton):
            return [self.parent]
        return []

    @property
    def interactable_ui_list(self):
        # 可交互的UI列表，用于拖拽时检测碰撞
        return self.chessboard_container.chessboard_box_buttons + self.chessboard_container.chessboard_movement_buttons

    def set_piece(self, piece: PieceBase|str|np.ndarray):
        if isinstance(piece, PieceBase):
            self._piece_name = piece.obj_id_name
        else:
            self._piece_name = piece
        self.load_icon()

    def get_piece(self) -> PieceBase|None:
        if isinstance(self._piece_name, np.ndarray):
            # lazy输入，获取指定位置上的棋子
            piece = self.chessboard_container.chessboard.get_location(self._piece_name).piece
            if piece is None:
                return None
            else:
                self._piece_name = piece.obj_id_name  # 替换为名称，避免重复查询
        else:
            piece = self.chessboard_container.chessboard.get_piece(self._piece_name)
        return piece

    def load_icon(self):
        piece = self.get_piece()
        if piece is not None:
            self.bg_bliter.image = self.ui_manager.load_piece_icon(piece.NAME, scale=min(self.rect.width, self.rect.height), 
                                                         first_mover=piece.camp_index == Battle.CAMP_INDEX_FIRST_MOVER)
        else:
            self.bg_bliter.image = None

        self.set_draw_required()

    # def is_visible(self, relative_to = None):
    #     return super().is_visible(relative_to) and self._piece is not None    

    def _draw(self, screen):
        piece = self.get_piece()
        if piece is None:
            return  # 不绘制
        else:
            if piece.is_entitized():
                # 绘制棋子图标
                self.bg_bliter.set_image_transparency(255)  # 半透明
            else:
                # 绘制棋子半透明图标
                self.bg_bliter.set_image_transparency(128)  # 半透明
            return super()._draw(screen)

    def _select(self, value:Optional[bool] = None, assign:bool = False):
        if value is not None:
            pass
        else:
            value = not self._selected
        if value:
            self.chessboard_container.set_selected_piece_button(self)
        else:
            self.chessboard_container.clear_selected_piece_button()
        if assign:
            self._selected = value

    def dragging_start_callback(self):
        super().dragging_start_callback()
        self._select(True, True)

    def clicked_callback(self, event: pygame.Event, delta_time: float = 0):
        super().clicked_callback(event, delta_time)
        self._select(assign = True)

    def dragging_release_callback(self):
        super().dragging_release_callback()
        # self.chessboard_container._selected_piece_button = None
    
    def dragging_release_on_irrelative_callback(self):
        # 放下时如果没有放在有效其他按钮上，则回到原位置
        # self.chessboard_container.put_down_card(self, self.origin_parent, change_target=False)
        anim = DraggableButtonPathToSlotAnimation(self, 0.3, self.origin_parent)
        self.add_animation(anim)
        self._select(False, True)
    
    def dragging_release_on_other_callback(self, target: ButtonBase):
        # 分两种情况：编辑器模式下，可以拖拽到任意无棋子位置；
        # 正常模式下，拖拽（按下时）和点击时计算可移动位置，可移动位置的slot额外显示一个标记。
        # 拖到这些slot上时，在后端查询激活棋子的交互，后端执行，返回三种类型：1移动，使用pathmove动画，2吃子，自身pathmove，目标溶解消失。
        # 3进入，部分操作是进入建筑内部，该棋子消失，在容器类棋子按钮的右上角渲染原棋子

        result = False
        if self.chessboard_container.battle.is_edit_mode():
            piece = self.get_piece()
            if isinstance(target, ChessBoardBoxButton) and \
                    piece is not None and\
                    target in self.chessboard_container.chessboard_box_buttons:
                if self.chessboard_container.chessboard.get_location(target.pos_in_board).piece is None:
                    # 目标位置没有棋子，可以放置
                    self.chessboard_container.chessboard.move_piece(piece, target.pos_in_board)

                    # 添加移动动画
                    self.chessboard_container.editor_move_piece(self, target)
                    result = True
                else:
                    # 目标位置有棋子，不能放置
                    pass
        else:
            # 要根据棋子走法判定
            if isinstance(target, MovementButton) and\
                target in self.chessboard_container.chessboard_movement_buttons and\
                target.is_visible():
                target.clicked_callback(pygame.event.Event(pygame.MOUSEBUTTONDOWN, {'button':1}), 0)
                result = True

        if not result:
            self.dragging_release_on_irrelative_callback() # 成功放置，回到原位置

    def dragging_hovered_on_other_callback(self, target: ButtonBase):
        # 将本棋子的图片以半透明形式显示在目标按钮上
        pass
        # if isinstance(target, ChessBoardBoxButton) and self.piece is not None and target in self.chessboard_container.chessboard_box_buttons:
        #     if self.chessboard_container.chessboard.get_location(target.pos).piece is None:
        #         # 目标位置没有棋子，可以放置
        #         target.set_piece_image(self.piece.get_image(transparent=True))
        #     else:
        #         # 目标位置有棋子，不能放置
        #         target.set_piece_image(None)

class MovementButton(ButtonBase["ChessBoardContainer"]):
    def __init__(self, parent, rect:RectLike, slot:ChessBoardBoxButton):
        super().__init__(parent, rect, "")

        self.style = self.ui_manager.get_style("chessboard_movement")  # 使用棋盘样式
        self.circle_ratio = 0.3

        self._slot:ChessBoardBoxButton = slot

        self._interaction:PieceInteraction|None = None  # 该按钮对应的交互

        self.set_no_border()
        self.set_no_background()

    @property
    def ui_depth(self):
        if self.is_visible():
            return super().ui_depth + 100  # 显示时提升一层
        else:
            return super().ui_depth

    def set_interaction(self, interaction:PieceInteraction|None):
        self._interaction = interaction

    def clicked_callback(self, event: pygame.Event, delta_time: float = 0):
        # 执行移动
        start = time.time()
        super().clicked_callback(event, delta_time)
        if self._interaction is not None:
            # 后端直接执行
            result:tuple[PieceInteraction.RESULT, PieceInteraction.RESULT] = self._interaction.excute()
            print(f"MovementButton: clicked_callback time: {time.time() - start:.4f}s")

            # 前端显示动画
            piece_ui = self.parent.selected_piece_button
            target_piece_ui = self._slot.piece_button
            assert piece_ui is not None, "MovementButton: piece_ui is None"
            piece_ui._select(False, True)  # 取消选中状态

            if result[0] == PieceInteraction.RESULT_MOVE and result[1] == PieceInteraction.RESULT_MOVE:
                # 移动动画
                anim = DraggableButtonPathToSlotAnimation(piece_ui, self.parent.path_animation_duration, self._slot)
                piece_ui.add_animation(anim)
            else:
                move_duration = self.parent.path_animation_duration * 2
                # 主动棋子移动动画
                move_anim = DraggableButtonPathToSlotAnimation(piece_ui, move_duration, self._slot)
                # 根据棋子受伤程度绘制不同的动画
                if result[0] == PieceInteraction.RESULT_MOVE:
                    pass # 不受伤，不显示动画
                elif result[0] == PieceInteraction.RESULT_HURT_1:
                    hurt_anim = PieceHurtAnimation(piece_ui, move_duration, PieceInteraction.RESULT_HURT_1)
                    move_anim.add_superimposed_animation(hurt_anim)
                elif result[0] == PieceInteraction.RESULT_HURT_2:
                    hurt_anim = PieceHurtAnimation(piece_ui, move_duration, PieceInteraction.RESULT_HURT_2)
                    move_anim.add_superimposed_animation(hurt_anim)
                elif result[0] == PieceInteraction.RESULT_KILLED:
                    hurt_anim = PieceHurtAnimation(piece_ui, move_duration, PieceInteraction.RESULT_HURT_2)
                    killed_anim = DissolveDownAnimation(piece_ui, move_duration)
                    move_anim.add_superimposed_animation(hurt_anim)
                    move_anim.add_superimposed_animation(killed_anim)
                    move_anim.set_not_move_node_when_finish(True)  # 死亡后不移动节点
                    def src_move_finish_callback(obj, container = self.parent, piece_ui=piece_ui):
                        container.remove_piece_button(piece_ui)
                    move_anim.add_extra_finish_callback(src_move_finish_callback)
                piece_ui.add_animation(move_anim)

                print(f"MovementButton: clicked_callback time: {time.time() - start:.4f}s")


                # 被动棋子消失动画
                assert target_piece_ui is not None, "MovementButton: target_piece_ui is None"
                if result[1] == PieceInteraction.RESULT_HURT_1:
                    hurt_anim = PieceHurtAnimation(target_piece_ui, move_duration, PieceInteraction.RESULT_HURT_1)
                    anim = hurt_anim
                elif result[1] == PieceInteraction.RESULT_HURT_2:
                    hurt_anim = PieceHurtAnimation(target_piece_ui, move_duration, PieceInteraction.RESULT_HURT_2)
                    anim = hurt_anim
                elif result[1] == PieceInteraction.RESULT_KILLED:
                    killed_anim = DissolveDownAnimation(target_piece_ui, move_duration*0.8, cell_size=10, N=2)
                    hurt_anim = PieceHurtAnimation(target_piece_ui, move_duration*0.8, PieceInteraction.RESULT_HURT_2)
                    killed_anim.add_superimposed_animation(hurt_anim)
                    target_piece_ui.add_animation(killed_anim)
                    def finish_callback(obj, container = self.parent, target_piece_ui = target_piece_ui):
                        container.remove_piece_button(target_piece_ui, with_animation=False)
                    killed_anim.add_extra_finish_callback(finish_callback)
                    anim = killed_anim
                target_piece_ui.add_animation(anim)

                print(f"MovementButton: clicked_callback time: {time.time() - start:.4f}s")


            self.parent.clear_selected_piece_button()   
        end = time.time()
        print(f"MovementButton: clicked_callback time: {end - start:.4f}s")             

    def set_visible(self, value: bool):
        super().set_visible(value)
        if not value:
            self._interaction = None

    def _draw_circle(self, screen: pygame.Surface, color, alpha=128):
        screen_rect = screen.get_rect()
        radius = int(round(min(screen_rect.width, screen_rect.height) * self.circle_ratio / 2))

        # 1. 创建一个和 screen 一样大的透明 Surface
        temp = pygame.Surface(screen.get_size(), pygame.SRCALPHA)

        # 2. 画一个不透明的圆
        # color 是 (R,G,B) 或 (R,G,B,A) 都可以，这里我们统一用 RGB 再设置 alpha
        pygame.draw.circle(temp, (*color[:3], alpha), screen_rect.center, radius)

        # 3. 使用 blit 叠加到原屏幕
        screen.blit(temp, (0, 0))

    def _draw(self, screen: pygame.Surface):
        super()._draw(screen)
        if self.get_state() == self.STATE_NORMAL:
            self.draw_normal(screen)
        elif self.get_state() == self.STATE_HOVERED:
            self.draw_hovered(screen)
        elif self.get_state() == self.STATE_PRESSED:
            self.draw_pressed(screen)

    def draw_normal(self, screen):
        color_bg = self.style.get("normal_bg")
        self._draw_circle(screen, color_bg)

    def draw_hovered(self, screen:pygame.Surface):
        color_bg = self.style.get("hovered_bg")
        self._draw_circle(screen, color_bg)

    def draw_pressed(self, screen:pygame.Surface):
        color_bg = self.style.get("pressed_bg")
        self._draw_circle(screen, color_bg)

class ChessBoardContainer(CCGUIBBackground[CCGUIBBackground]):
    path_animation_duration = 0.5
    flash_animation_duration = 0.8

    def __init__(self, parent:CCGUIBBackground, rect:Optional[pygame.Rect], battle:Battle):
        super().__init__(parent, rect)
        self._battle = battle
        self.init_buttons()
        
        self.chessboard_movement_buttons: list[MovementButton] = []  # 棋盘上的移动按钮
        self.chessboard_box_buttons: list[ChessBoardBoxButton] = []

        _movement_offset = (self.cell_size - self.movement_button_size) // 2
        for pos, pixel_pos in zip(self.all_positions, self.vertices_pixel_positions):
            box_button = ChessBoardBoxButton(self, rect=pygame.Rect((pixel_pos[0], pixel_pos[1]), (self.cell_size, self.cell_size)), pos_in_board=pos)
            # piece_button = PieceButton(button, rect=pygame.Rect(0, 0, self.cell_size, self.cell_size))  # 棋子按钮
            self.chessboard_box_buttons.append(box_button)  # 存储位置和按钮的对应关系

            movement_button = MovementButton(self, rect=pygame.Rect((pixel_pos[0] + _movement_offset, pixel_pos[1] + _movement_offset), 
                                                                    (self.movement_button_size, self.movement_button_size)),
                                                                    slot=box_button)  # 移动按钮
            movement_button.set_visible(False)
            self.chessboard_movement_buttons.append(movement_button)

        chessboardgrid_x = min(self.vertices_pixel_positions[:, 0])
        chessboardgrid_y = min(self.vertices_pixel_positions[:, 1])
        chessboardgrid_w = max(self.vertices_pixel_positions[:, 0]) - chessboardgrid_x + self.cell_size
        chessboardgrid_h = max(self.vertices_pixel_positions[:, 1]) - chessboardgrid_y + self.cell_size
        # self.chessboardgrid = ChessBoardGrid(self, rect=pygame.Rect((chessboardgrid_x, chessboardgrid_y), (chessboardgrid_w, chessboardgrid_h)))

        self._selected_box_button_locked = False
        self._selected_box_button:Optional[ChessBoardBoxButton] = None  # 当前选中的棋子按钮
        self._selected_piece_button:Optional[PieceButton] = None  # 当前选中的棋子按钮
        self._actived_movement_buttons: list[MovementButton] = []  # 当前激活的移动按钮
        
        from .player_container import ConsolePanel
        self._console_panel:Optional[ConsolePanel] = None  # 信息面板，后续实现

    def get_console_panel(self):
        return self._console_panel
    
    def set_console_panel(self, panel):
        from .player_container import ConsolePanel
        assert isinstance(panel, ConsolePanel)
        self._console_panel = panel
        panel.set_chessboard_container(self)

    def get_selected_location(self) -> Optional[Location]:
        return self.chessboard.get_selected_location()

    def select_location(self, pos:np.ndarray):
        if self._selected_box_button_locked: # and (self._selected_box_button.pos_in_board != pos).any():
            return # 位置锁定时不允许取消选中
        self.chessboard.select_location(pos)
        ind = self.chessboard.xy2ind(pos)
        # if self.chessboard.selected_piece is not None:
        #     self._selected_piece_button = self.chessboard_box_buttons[ind].child
        # else:
        #     self._selected_piece_button = None
        self._selected_box_button = self.chessboard_box_buttons[ind]
        self._selected_box_button.set_selected()
        
        # 将loc对象给到 console
        loc = self.get_selected_location()
        console_panel = self.get_console_panel()
        assert console_panel is not None, "ChessBoardBoxButton: console_panel is not set"
        console_panel.get_info_panel().set_current_location(loc)
    

    def deselect_location(self):
        if self._selected_box_button_locked:
            return # 位置锁定时不允许取消选中
        self.chessboard.deselect_location()
        if self._selected_box_button is not None:
            self._selected_box_button.clear_selected()
        self._selected_box_button = None
        # self._selected_piece_button = None

    def lock_location(self):
        if self._selected_box_button is None:
            raise ValueError("ChessBoardContainer: cannot lock location when no location is selected")
        self._selected_box_button_locked = True
        
    def unlock_location(self):
        if self._selected_box_button is None:
            raise ValueError("ChessBoardContainer: cannot unlock location when no location is selected")
        self._selected_box_button_locked = False

    def set_selected_piece_button(self, piece_button:PieceButton):
        if self.battle.is_edit_mode():
            return  # 编辑模式下不处理选中

        assert isinstance(piece_button, PieceButton)
        if self._selected_piece_button is not None:
            if self._selected_piece_button == piece_button:
                return  # 已经选中
            else:
                self.clear_selected_piece_button()  # 清除之前的选中状态
                self._selected_piece_button = piece_button
        else:
            self._selected_piece_button = piece_button

        # 显示可移动按钮
        piece = piece_button.get_piece()
        assert piece is not None, "ChessBoardContainer: selected piece is None"
        interaction_list = piece.request()
        for interaction in interaction_list:
            ind = self.chessboard.xy2ind(interaction.position) 
            btn = self.chessboard_movement_buttons[ind]
            btn.show()  # 显示可移动按钮
            btn.set_interaction(interaction)
            self._actived_movement_buttons.append(btn)
        
        # # 禁用所有棋子和格子按钮
        # for btn in self.chessboard_box_buttons:
        #     if btn.child == piece_button:
        #         continue
        #     btn.set_enabled(False)
        #     if btn.child is not None:
        #         btn.child.set_enabled(False)

    def clear_selected_piece_button(self):
        # if self._selected_piece_button is not None:
        #     self._selected_piece_button.get_piece().clear_interaction_list()  # 清空缓存
        self._selected_piece_button = None
        for btn in self._actived_movement_buttons:
            btn.set_interaction(None)
            btn.hide()
        self._actived_movement_buttons.clear()

        # # 启用所有棋子和格子按钮
        # for btn in self.chessboard_box_buttons:
        #     btn.set_enabled(True)
        #     if btn.child is not None:
        #         btn.child.set_enabled(True)

    @property
    def selected_box_button(self) -> Optional[ChessBoardBoxButton]:
        return self._selected_box_button
    
    @property
    def selected_piece_button(self) -> Optional[PieceButton]:
        return self._selected_piece_button

    def set_battle(self, battle:Battle):
        self._battle = battle
        self.set_piece_to_ui()

    @property
    def battle(self) -> Battle:
        return self._battle

    @property
    def camp(self) -> CampBase:
        return self._battle.get_current_player().get_active_camp()

    @property
    def chessboard(self) -> ChessBoardBase:
        return self.battle.chessboard

    def create_piece_button_at(self, box:ChessBoardBoxButton) -> PieceButton:
        piece_button = PieceButton(box, 
                                   rect=pygame.Rect(0, 0, self.cell_size, self.cell_size), 
                                   piece=box.pos_in_board)  # 棋子按钮

        anim = FlashAnimation(piece_button, duration=self.flash_animation_duration, disappear=False)
        piece_button.add_animation(anim)
        return piece_button

    def editor_move_piece(self, piece_button:PieceButton, target_box:ChessBoardBoxButton):
        board = self.chessboard
        piece = piece_button.get_piece()
        assert piece is not None, "ChessBoardContainer: piece is None"
        # 后端逻辑
        board.move_piece(piece, target_box._pos_in_board)

        anim = DraggableButtonPathToSlotAnimation(piece_button, self.path_animation_duration, target_box)
        piece_button.add_animation(anim)

    def remove_piece_button(self, piece_button:PieceButton, with_animation:bool=True):
        if with_animation:
            def remove_when_finished(obj:FlashAnimation[PieceButton]):
                obj.ui.parent.remove_child(obj.ui) # 从UI上移除
            anim = FlashAnimation(piece_button, duration=self.flash_animation_duration, disappear=True)
            anim.add_extra_finish_callback(remove_when_finished)
            piece_button.add_animation(anim)
        else:
            piece_button.parent.remove_child(piece_button) # 直接从UI上移除

    def reload_piece_to_buttons(self, piece:PieceBase, piece_button:PieceButton):
        # 先消失
        anim_disappear = FlashAnimation(piece_button, duration=self.flash_animation_duration, disappear=True, auto_change_visibility=False)
        def finish_callback(obj:FlashAnimation[PieceButton]):
            obj.ui.set_piece(piece)
        anim_disappear.add_extra_finish_callback(finish_callback)
        piece_button.add_animation(anim_disappear)
        # 再出现
        anim_appear = FlashAnimation(piece_button, duration=self.flash_animation_duration, disappear=False)
        piece_button.add_animation(anim_appear)

    def set_piece_to_ui(self):
        # 将棋盘上的棋子放到UI上
        for idx, loc in enumerate(self.all_positions):
            piece_button = self.chessboard_box_buttons[idx].child
            if piece_button is not None:
                piece = self.chessboard.get_location(loc).piece
                if piece is None:
                    # 移除棋子
                    self.remove_piece_button(piece_button)
                else:
                    self.reload_piece_to_buttons(piece, piece_button)
            else:
                piece = self.chessboard.get_location(loc).piece
                if piece is not None:
                    # 创建新的PieceButton
                    self.create_piece_button_at(self.chessboard_box_buttons[idx])
                else:
                    pass

        self.set_draw_required(force=True)

    def init_buttons(self):
        # 获取所有坐标，根据界面尺寸转化为像素坐标
        self.all_positions:np.ndarray = self.chessboard.get_all_positions()

        # 最大宽度：
        margin = np.array([0, 20])  # 边距

        board_width = self.rect.width - 2 * margin[0]
        board_height = self.rect.height - 2 * margin[1]

        if (board_width / self.chessboard.size[0]) > (board_height / self.chessboard.size[1]):
            # 高度受限
            cell_size = board_height / self.chessboard.size[1]
            self.x_offset = (board_width - cell_size * self.chessboard.size[0]) / 2
            self.y_offset = 0
        else:
            # 宽度受限
            cell_size = board_width / self.chessboard.size[0]
            self.x_offset = 0
            self.y_offset = (board_height - cell_size * self.chessboard.size[1]) / 2

        self.cell_size = int(cell_size)
        self.movement_button_size = int(round(self.cell_size * 1.0))
        if (self.cell_size - self.movement_button_size) % 2 == 1:
            self.movement_button_size += 1  # 保证差值为偶数，好居中

        self.rel_vertices_pixel_positions = self.all_positions * self.cell_size
        self.vertices_pixel_positions = self.rel_vertices_pixel_positions + margin + np.array([self.x_offset, self.y_offset])

    def _response_ui_event(self):
        for pos, button in zip(self.all_positions, self.chessboard_box_buttons):
            if button.check_clicked():
                location = self.chessboard.get_location(pos)
                piece = location.piece
                if piece is not None:
                    print(f"Piece at {pos}: {piece}")
                else:
                    print(f"No piece at {pos}")
