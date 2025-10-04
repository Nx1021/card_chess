import numpy as np
import pygame


from typing import Optional
from .gui import ButtonBase, StyleDictParaType, CCGUI, _CCGUIBase, CCGUIManager, RectLike, DraggableButton, CCGUIBBackground
from ..service.chessborad_base import ChessBoardBase, ChessBoardTest, PieceBase
from ..service.camp import CampBase

class ChessBoardBoxButton(ButtonBase["ChessBoardContainer"]):
    def __init__(self, parent: "ChessBoardContainer", rect: pygame.Rect, pos: np.ndarray):
        super().__init__(parent, rect, "")

        self.selected = False  # 是否被选中
        self.pos = pos  # 棋盘上的位置
        self.style = self.ui_manager.get_style("chessboard")  # 使用棋盘样式

    def add_child(self, child: _CCGUIBase) -> None:
        if len(self.sub_ui_elements) == 0:
            super().add_child(child)
        else:
            raise ValueError("CardSlot can only contain one CardUI")

    @property
    def piece_button(self) -> Optional["PieceButton"]:
        if len(self.sub_ui_elements) > 0 and isinstance(self.sub_ui_elements[0], PieceButton):
            return self.sub_ui_elements[0]
        return None

    @property
    def is_odd(self):
        return (self.pos[0] + self.pos[1]) % 2 == 1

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

    def clicked_callback(self, event: pygame.event.Event, delta_time: float):
        self.selected = not self.selected  # 切换选中状态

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
        if self.selected and self.is_enabled():
            self._draw_corner(screen, self.selected_color if self.selected else (0, 0, 0))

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

class PieceButton(DraggableButton[ChessBoardBoxButton]):
    def __init__(self, parent: ChessBoardBoxButton, rect: RectLike):
        super().__init__(parent, rect, "")

        self.piece: PieceBase | None = None  # 该按钮上的棋子
        self.chessboard_container:ChessBoardContainer = self.origin_parent.parent  # 所属的棋盘格子按钮

    def load_icon(self):
        if self.piece is not None:
            self.image = self.ui_manager.load_piece_icon(self.piece.NAME, scale=min(self.rect.width, self.rect.height))
        else:
            self.image = None

    def is_visible(self, relative_to = None):
        return super().is_visible(relative_to) and self.piece is not None    

    def _draw(self, screen):
        return super()._draw(screen)
    
    def release_on_other_callback(self, target: ButtonBase):
        if self.chessboard_container.camp.is_editor_mode():
            if isinstance(target, ChessBoardBoxButton) and self.piece is not None and target in self.chessboard_container.chessboard_box_buttons:
                if self.chessboard_container.chessboard.get_location(target.pos).piece is None:
                    # 目标位置没有棋子，可以放置
                    self.chessboard_container.chessboard.move_piece(self.piece, target.pos)
                else:
                    # 目标位置有棋子，不能放置
                    pass
        else:
            # 要根据棋子走法判定
            pass

    def hovered_on_other_callback(self, target: ButtonBase):
        # 将本棋子的图片以半透明形式显示在目标按钮上
        pass
        # if isinstance(target, ChessBoardBoxButton) and self.piece is not None and target in self.chessboard_container.chessboard_box_buttons:
        #     if self.chessboard_container.chessboard.get_location(target.pos).piece is None:
        #         # 目标位置没有棋子，可以放置
        #         target.set_piece_image(self.piece.get_image(transparent=True))
        #     else:
        #         # 目标位置有棋子，不能放置
        #         target.set_piece_image(None)

class ChessBoardContainer(CCGUIBBackground[CCGUI]):
    def __init__(self, parent:CCGUI, rect:Optional[pygame.Rect], camp:CampBase, chessboard:ChessBoardBase):
        super().__init__(parent, rect)
        self.camp = camp
        self.chessboard = chessboard

        self.init_buttons()
        
        self.chessboard_box_buttons: list[ChessBoardBoxButton] = []
        for pos, pixel_pos in zip(self.all_positions, self.vertices_pixel_positions):
            button = ChessBoardBoxButton(self, rect=pygame.Rect((pixel_pos[0], pixel_pos[1]), (self.cell_size, self.cell_size)), pos=pos)
            piece_button = PieceButton(button, rect=pygame.Rect(0, 0, self.cell_size, self.cell_size))  # 棋子按钮
            self.chessboard_box_buttons.append(button)  # 存储位置和按钮的对应关系

        chessboardgrid_x = min(self.vertices_pixel_positions[:, 0])
        chessboardgrid_y = min(self.vertices_pixel_positions[:, 1])
        chessboardgrid_w = max(self.vertices_pixel_positions[:, 0]) - chessboardgrid_x + self.cell_size
        chessboardgrid_h = max(self.vertices_pixel_positions[:, 1]) - chessboardgrid_y + self.cell_size
        self.chessboardgrid = ChessBoardGrid(self, rect=pygame.Rect((chessboardgrid_x, chessboardgrid_y), (chessboardgrid_w, chessboardgrid_h)))

    def set_piece_to_ui(self):
        # 将棋盘上的棋子放到UI上
        for idx, loc in enumerate(self.all_positions):
            piece_button = self.chessboard_box_buttons[idx].piece_button
            if piece_button:
                piece_button.piece = self.chessboard.get_location(loc).piece
                piece_button.load_icon()

            # if loc.piece is not None:
            #     # 找到对应位置的按钮
            #     for button in self.chessboard_box_buttons:
            #         if np.array_equal(button.pos, loc.position):
            #             # 找到对应位置的按钮
            #             if len(button.child_buttons) > 0 and isinstance(button.child_buttons[0], PieceButton):
            #                 piece_button = button.child_buttons[0]
            #                 piece_button.piece = loc.piece
            #                 piece_button.set_image(loc.piece.get_image())
            #             break

    def init_buttons(self):

        # 获取所有坐标，根据界面尺寸转化为像素坐标
        self.all_positions:np.ndarray = self.chessboard.get_all_positions()

        # 最大宽度：
        margin = np.array([0, 20])  # 边距

        board_width = self.width - 2 * margin[0]
        board_height = self.height - 2 * margin[1]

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
