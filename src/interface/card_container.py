import numpy as np
import pygame

from src.interface.gui import StyleDict
from typing import Optional
from .gui import ButtonBase, StyleDictParaType, _CCGUIBase, CCGUI, CCGUIManager, \
    InterfaceButton, DraggableButton, RectLike, CCGUIBBackground, EditableText
from .chessboard_container import ChessBoardBoxButton
from ..service.piece_base import PieceBase, Card
from ..service.camp import CampBase


class CardSlot(InterfaceButton["CardContainer"]):
    def __init__(self, parent: "CardContainer", rect: RectLike):
        super().__init__(parent, rect, "")
        self.style = self.ui_manager.get_style("card")  # 使用卡牌样式
        self.sub_ui_elements:list[CardUI] = []  # 该卡槽内的卡牌元素

    def add_child(self, child: _CCGUIBase) -> None:
        if len(self.sub_ui_elements) == 0:
            super().add_child(child)
        else:
            raise ValueError("CardSlot can only contain one CardUI")

    @property
    def has_card(self) -> bool:
        return self.sub_ui_elements[0].card is not None

    def any_card_pressed(self) -> bool:
        all_card_containter = [ui for ui in self.ui_manager.ui_list if isinstance(ui, CardContainer)]
        all_card_slot:list[CardSlot] = []
        for container in all_card_containter:
            all_card_slot.extend(container.card_slots)
        for slot in all_card_slot:
            if len(slot.sub_ui_elements) == 0:
                return True
        return False
    
    def draw_normal(self, screen: pygame.Surface):
        if self.any_card_pressed():
            # 有卡牌被按下时，不绘制背景
            color_bg = self.style.get("global_bg")
            color_border = self.style.get("hovered_border")
            self._draw_button(screen, color_bg, color_border)
        else:
            super().draw_normal(screen)


class CardUI(InterfaceButton[CardSlot], DraggableButton[CardSlot]):
    def __init__(self, parent: CardSlot, rect: RectLike):
        super().__init__(parent, rect, "")
        self.style = self.ui_manager.get_style("card")  # 使用卡牌样式

        self.card: Card | None = None  # 关联的卡牌对象
        self.card_container: CardContainer = self.origin_parent.parent
        self.setup_layout()

    @property
    def font_size(self):
        return self.sys_icon_scale // 2

    def setup_layout(self):
        # 按长宽300，220  排版
        self.card_width = self.width
        self.card_height = self.height

        self.sys_icon_scale   = self.card_width // 6
        self.margin = (self.card_height - 3*self.sys_icon_scale) // 4

        self.piece_icon_scale = 2 * self.sys_icon_scale + self.margin

        self.x1 = self.margin
        self.x2 = self.card_width // 2
        self.y1 = self.margin
        self.y2 = self.margin + self.sys_icon_scale + self.margin
        self.y3 = self.margin + 2 * (self.sys_icon_scale + self.margin)

    def is_visible(self, relative_to = None):
        return super().is_visible(relative_to) and self.card is not None    

    def draw_info(self, screen: pygame.Surface):
        x1 = self.x1
        x2 = self.x2
        y1 = self.y1 
        y2 = self.y2 
        y3 = self.y3 
        screen_rect = screen.get_rect()

        # 绘制卡牌的信息
        if self.card is None:
            return
        cost = self.card.cost
        hp   = self.card.hp
        attack = self.card.attack

        piece_icon = self.ui_manager.load_piece_icon(self.card.name, self.piece_icon_scale)

        mineral_icon = self.ui_manager.load_sys_icon("mineral", self.sys_icon_scale)
        gas_icon = self.ui_manager.load_sys_icon("gas", self.sys_icon_scale)
        hp_icon = self.ui_manager.load_sys_icon("hp", self.sys_icon_scale)
        attack_icon = self.ui_manager.load_sys_icon("attack", self.sys_icon_scale)

        # 晶矿消耗图标和文字
        screen.blit(mineral_icon, (x1, y1))
        screen.blit(self.font.render(str(cost.mineral), True, (255, 255, 255)), (x1 + self.sys_icon_scale + self.margin, y1))

        # 气体消耗图标和文字
        screen.blit(gas_icon, (x2, y1))
        screen.blit(self.font.render(str(cost.gas), True, (255, 255, 255)), (x2 + self.sys_icon_scale + self.margin, y1))

        # 生命值图标和文字
        screen.blit(hp_icon, (x1, y2))
        screen.blit(self.font.render(str(hp), True, (255, 255, 255)), (x1 + self.margin + self.sys_icon_scale, y2))

        # 攻击力图标和文字
        screen.blit(attack_icon, (x1, y3))
        screen.blit(self.font.render(str(attack), True, (255, 255, 255)), (x1 + self.margin + self.sys_icon_scale, y3))

        # 绘制卡牌图标
        screen.blit(piece_icon, (x2, y2))

        if self.is_hovered:
            piece_text = self.ui_manager.get_piece_text(self.card.name)
            # 正上方显示卡牌名称
            # 先绘制一个背景框
            name_surf = self.font.render(piece_text, True, (255, 255, 255))
            name_rect = name_surf.get_rect(center=(screen_rect.centerx, screen_rect.top + self.margin))
            bg_rect = name_rect.inflate(self.margin, self.margin // 2)
            pygame.draw.rect(screen, (0, 0, 0), bg_rect)
            screen.blit(name_surf, name_rect)

    def _draw(self, screen):
        super()._draw(screen)
        self.draw_info(screen)

    def to_pressed_callback(self, event:pygame.event.Event, delta_time:float = 0):
        super().to_pressed_callback(event, delta_time)
        # 按下时提升层级
        self._orig_page = self.card_container.current_page

        for ui in self.ui_manager.ui_list:
            if isinstance(ui, CardSlot):
                ui.set_draw_required()

    def draging_release_callback(self, event: pygame.Event, delta_time: float = 0):
        super().draging_release_callback(event, delta_time)

    def release_on_other_callback(self, target: ButtonBase):
        if isinstance(target, CardSlot) and self.card is not None:
            self_idx = self.card_container.card_slots.index(self.origin_parent) + \
                self._orig_page * self.card_container.num_per_page
            if target in self.card_container.card_slots:
                # 换位
                target_idx = self.card_container.card_slots.index(target) + \
                    self.card_container.current_page * self.card_container.num_per_page
                
                self.card_container.camp.move_card(self_idx, target_idx)
                self.card_container.set_cards_to_ui()  # 更新显示
            else:
                target_camp = target.parent.camp

                self_card = self.card_container.camp.take_out_card(self_idx)
                target_camp.take_in_card(self_card)

                target_idx = target.parent.card_slots.index(target) + \
                    target.parent.current_page * target.parent.num_per_page
                target_camp.move_card(len(target_camp.card_list)-1, target_idx)
                target.parent.set_cards_to_ui()

        elif isinstance(target, ChessBoardBoxButton):
            # 放置在棋盘上
            if self.card is None:
                return
            
            camp = self.card_container.camp
            camp.place_card(self.card, target.pos)
            target.parent.set_piece_to_ui()

    def hovered_on_other_callback(self, target: ButtonBase):
        if target in [self.card_container.prev_button, self.card_container.next_button]:
            # 翻页
            if target == self.card_container.prev_button:
                self.card_container._prev_page()
            elif target == self.card_container.next_button:
                self.card_container._next_page()

    def draging_release_callback(self, event:pygame.event.Event, delta_time:float = 0):
        # 放下时如果没有放在其他按钮上，则回到原位置
        super().draging_release_callback(event, delta_time)
        self.card_container.set_cards_to_ui()

        for ui in self.ui_manager.ui_list:
            if isinstance(ui, CardSlot):
                ui.set_draw_required()

        slot_rect = self.origin_parent.get_abs_rect()
        if slot_rect.collidepoint(event.pos):
            new_state = _CCGUIBase.STATE_HOVER   # 按钮释放时，指针还在按钮上，状态变为悬停状态
        else:
            new_state = _CCGUIBase.STATE_NORMAL  # 按钮释放时，指针不在按钮上，状态变为正常状态
        return new_state

class CardContainer(CCGUIBBackground):
    CARD_WIDTH = 144
    CARD_HEIGHT = 108
    CARD_MARGIN = 10
    PAGE_BUTTON_SIZE = 30

    def __init__(self, parent: Optional[_CCGUIBase], rect: RectLike, camp: CampBase, layout: tuple[int, int]):
        super().__init__(parent, rect)

        self.camp = camp
        self.layout = layout  # (列, 行)

        button_w            = CardContainer.CARD_WIDTH
        button_h            = CardContainer.CARD_HEIGHT
        intersection        = CardContainer.CARD_MARGIN
        page_button_size    = CardContainer.PAGE_BUTTON_SIZE

        self.rect.height = layout[1] * button_h + (layout[1] + 1) * intersection + page_button_size
        self.rect.width = layout[0] * button_w + (layout[0] + 1) * intersection

        self.card_slots: list[CardSlot] = []
        self.card_buttons: list[CardUI] = []
        for y in range(layout[1]):
            for x in range(layout[0]):
                pos_x = x * (button_w + intersection) + intersection
                pos_y = y * (button_h + intersection) + intersection
                card_slot = CardSlot(self, rect=pygame.Rect((pos_x, pos_y), (button_w, button_h)))
                self.card_slots.append(card_slot)

                card = CardUI(card_slot, rect=card_slot.get_rel_rect())
                self.card_buttons.append(card)

        # for card in self.card_slots:
        #     card = CardUI(self, rect=card.rect.copy())
        #     self.card_buttons.append(card)

        # 创建翻页按钮
        page_operatior_y = layout[1] * (button_h + intersection) + intersection
        self.prev_button = InterfaceButton(self, rect=pygame.Rect((intersection, page_operatior_y), 
                                                                  (page_button_size, page_button_size)),
                                           text="")
        self.prev_button.ui_name = f"{self.ui_name}_prev_button"
        # self.prev_button = InterfaceButton(rect=pygame.Rect((0, 0), (30, 30)),
                                        #    text="")
        self.prev_button.image = self.ui_manager.load_sys_icon("left")

        self.next_button = InterfaceButton(self, rect=pygame.Rect((layout[0] * (button_w + intersection) - page_button_size, page_operatior_y), 
                                                                   (page_button_size, page_button_size)),
                                             text="")
        self.next_button.ui_name = f"{self.ui_name}_next_button"
        self.next_button.image = self.ui_manager.load_sys_icon("right")

        # 创建页码显示
        page_text_width = 60
        page_text_height = page_button_size
        self.page_text = EditableText(self, pygame.Rect((self.rect.width // 2 - page_text_width // 2, page_operatior_y), 
                                                        (page_text_width, page_text_height)), text="")

        self._page = 0

        self.set_cards_to_ui()

    def _draw(self, screen: pygame.Surface):
        self.page_text.set_text(f"{self.current_page + 1} / {self.max_page + 1}")
        return super()._draw(screen)

    @property
    def current_page(self):
        return self._page

    @property
    def num_per_page(self):
        return self.layout[0] * self.layout[1]

    @property
    def max_page(self):
        if self.camp is None:
            return 0
        total_cards = len(self.camp.card_list)
        cards_per_page = self.layout[0] * self.layout[1]
        return (total_cards - 1) // cards_per_page

    def set_cards_to_ui(self):
        showing_pieces = []

        cards_per_page = self.layout[0] * self.layout[1]
        if self.camp is not None:
            start_index = self.current_page * cards_per_page
            end_index = min(start_index + cards_per_page, len(self.camp.card_list))
            showing_pieces = self.camp.card_list[start_index:end_index]

        for button_idx in range(self.layout[0] * self.layout[1]):
            card_slot = self.card_slots[button_idx]
            if len(card_slot.sub_ui_elements) > 0:
                card: CardUI = card_slot.sub_ui_elements[0]
            else:
                continue

            if button_idx < len(showing_pieces):
                card.card = showing_pieces[button_idx]
            else:
                card.card = None
            card.set_draw_required()

    def _prev_page(self):
        self._page = max(0, self.current_page - 1)
        self.set_cards_to_ui()
        self.page_text.set_draw_required()

    def _next_page(self):
        self._page = min(self.max_page, self.current_page + 1)
        self.set_cards_to_ui()
        self.page_text.set_draw_required()

    def _response_ui_event(self):
        if self.prev_button.check_clicked():
            self._prev_page()
        if self.next_button.check_clicked():
            self._next_page()

        
                                        
    # def set_pieces(self, pieces: list[PieceBase]):
    #     """设置显示的卡牌"""
    #     for btn, piece in zip(self.card_buttons, pieces):
    #         btn.piece = piece
    #         if piece is not None:
    #             btn.text = piece.NAME
    #         else:
    #             btn.text = "No Card"
    #         btn.set_updated()