import numpy as np
import pygame
import matplotlib.pyplot as plt

from src.interface.gui import StyleDict
from typing import Optional, Sequence, Union, Literal
from .gui import ButtonBase, StyleDictParaType, _CCGUIBase, CCGUI, CCGUIManager, \
    ButtonBase, DraggableButton, RectLike, CCGMainScreen, CCGUIBBackground, TextWithIcon, TextLabel, EditableText, Animation, \
    DraggableButtonSlot, DraggableButtonPathToSlotAnimation, DraggableButtonFlashToSlotAnimation, DissolveDownAnimation, FlashAnimation, surface_to_ndarray
from .chessboard_container import ChessBoardBoxButton
from ..service.cardchess_base import PieceBase
from ..service.camp import CampBase
from ..service.battle import Battle
from ..service.pieces import *



class CardSlot(DraggableButtonSlot["CardContainer", "CardUI"]):
    def __init__(self, parent: "CardContainer", rect: RectLike):
        super().__init__(parent, rect, "")
        self.style = self.ui_manager.get_style("card")  # 使用卡牌样式

        self._idx = 0  # 卡槽索引

        self._interactable_card_pressed = False

    def add_child(self, child: "CardUI") -> None:
        super().add_child(child)
        child.card_container = self.parent
        child.set_card_ui_sub_idx(self.slot_idx)
        child.set_card_page(self.parent.current_page)

    @property
    def slot_idx(self) -> int:
        return self._idx
    
    @property
    def slot_idx_in_list(self) -> int:
        return self._idx + self.parent.num_per_page * self.parent.current_page

    def set_interactable_card_pressed(self, pressed: bool):
        self._interactable_card_pressed = pressed
        if pressed:
            self.bg_bliter.set_bg_color("normal", cast(tuple[int,int,int], self.style.get("global_bg")))
            self.bg_bliter.set_border_color("normal", cast(tuple[int,int,int], self.style.get("hovered_border")))
        else:
            self.bg_bliter.set_bg_color("normal", None)
            self.bg_bliter.set_border_color("normal", None)

    # def _draw(self, screen: pygame.Surface):
    #     if self.child is not None:
    #         pass
    #     else:
    #         return super()._draw(screen)

class CardUI(DraggableButton[CardSlot]):
    def __init__(self, parent, rect: RectLike):
        super().__init__(parent, rect, "")
        self._use_blit_cache = True

        self.style = self.ui_manager.get_style("card")  # 使用卡牌样式
        
        if isinstance(parent, CardSlot):
            self.card_container: Optional[CardContainer] = parent.parent
        else:
            self.card_container: Optional[CardContainer] = None
        self.setup_layout()

        self._hold_on = False
        self._hold_on_card: Optional[PieceBase] = None

        self._card_name = None
        self._card_sub_idx = self.parent.slot_idx if isinstance(self.parent, CardSlot) else -1
        self._card_page    = self.card_container.current_page if self.card_container is not None else -1

        self._other_card_slots: list[CardSlot] = []  # 其他卡槽列表

        self._chessboard_boxes: list[ChessBoardBoxButton] = []  # 棋盘格列表

        x1 = self.x1
        x2 = self.x2
        y1 = self.y1 
        y2 = self.y2 
        y3 = self.y3 
        self.resource_mineral = TextWithIcon(self, pygame.Rect((x1, y1), (60, self.sys_icon_scale)), "", 
                                             self.ui_manager.load_sys_icon("mineral", self.sys_icon_scale), text_scale_ratio=0.8)
        self.resource_mineral.text_bliter.set_font_size(self.font_size)
        self.resource_mineral.set_hide_for_grand_parent(True)
        self.resource_mineral.set_no_border()
        self.resource_mineral.set_no_background()

        self.resource_gas = TextWithIcon(self, pygame.Rect((x2, y1), (60, self.sys_icon_scale)), "",
                                            self.ui_manager.load_sys_icon("gas", self.sys_icon_scale), text_scale_ratio=0.8)
        self.resource_gas.text_bliter.set_font_size(self.font_size)
        self.resource_gas.set_hide_for_grand_parent(True)
        self.resource_gas.set_no_border()
        self.resource_gas.set_no_background()
        
        self.hp_label = TextWithIcon(self, pygame.Rect((x1, y2), (60, self.sys_icon_scale)), "",
                                    self.ui_manager.load_sys_icon("hp", self.sys_icon_scale), text_scale_ratio=0.8)
        self.hp_label.text_bliter.set_font_size(self.font_size)
        self.hp_label.set_hide_for_grand_parent(True)
        self.hp_label.set_no_border()
        self.hp_label.set_no_background()
        
        self.attack_label = TextWithIcon(self, pygame.Rect((x1, y3), (60, self.sys_icon_scale)), "",
                                        self.ui_manager.load_sys_icon("attack", self.sys_icon_scale), text_scale_ratio=0.8)
        self.attack_label.text_bliter.set_font_size(self.font_size)
        self.attack_label.set_hide_for_grand_parent(True)
        self.attack_label.set_no_border()
        self.attack_label.set_no_background()

        self.icon_label   = TextLabel(self, pygame.Rect((x2, y2), (self.piece_icon_scale, self.piece_icon_scale)), "")
        self.icon_label.bg_bliter.set_image("general", self.ui_manager.load_sys_icon("no_card", self.piece_icon_scale))
        self.icon_label.set_hide_for_grand_parent(True)
        self.icon_label.set_no_border()
        self.icon_label.set_no_background()

        self.info_box     = TextLabel(self, pygame.Rect((0, 0), (100, 75)), "")
        self.info_box.text_bliter.set_font_size(self.font_size)
        self.info_box.set_hide_for_grand_parent(True)
        self.info_box.hide()

    def copy(self, card:PieceBase|None = None) -> "CardUI":
        new_instance: CardUI = super().copy()
        new_instance.setup_layout()
        new_instance._other_card_slots = self._other_card_slots.copy()
        new_instance._chessboard_boxes = self._chessboard_boxes.copy()

        if card is not None:
            new_instance.set_card_name(card.obj_id_name)
        return new_instance

    @property
    def page_buttons(self) -> list[ButtonBase]:
        if self.card_container is None:
            return []
        return [self.card_container.prev_button, self.card_container.next_button]

    @property
    def put_on_chessboard_boxes(self) -> bool:
        assert self.card_container is not None, "CardContainer is not set"
        return self.card_container.put_on_chessboard_boxes

    @property
    def card_sub_idx(self):
        return self._card_sub_idx

    @property
    def card_idx_in_list(self):
        assert self.card_container is not None, "CardContainer is not set"
        if self._card_sub_idx < 0:
            return -1
        return self._card_sub_idx + self.card_container.num_per_page * self.card_page

    @property
    def card_page(self):
        assert self.card_container is not None, "CardContainer is not set"
        if self._card_page < 0:
            return self.card_container.current_page
        else:
            return self._card_page

    @property
    def in_current_page(self) -> bool:
        assert self.card_container is not None, "CardContainer is not set"
        return self.card_page == self.card_container.current_page

    def get_hold_on(self) -> bool:
        return self._hold_on

    def set_hold_on(self, hold_on: bool):
        if self._hold_on == hold_on:
            return
        if self._hold_on and not hold_on:
            # 取消hold on，恢复原始位置
            self._hold_on_card = None
        elif not self._hold_on and hold_on:
            # 设置hold on，保存当前卡牌
            card = self.get_card()
            self._hold_on_card = card.copy() if card else None
        self._hold_on = hold_on

    def set_card_container(self, card_container: "CardContainer"):
        self.card_container = card_container
        self.set_draw_required()

    def set_card_name(self, name: Optional[str]):
        self._card_name = name
        if self.inited:
            self.clear_blit_cache()
            self.set_draw_required()

    def set_card_ui_sub_idx(self, idx: int):
        self._card_sub_idx = idx
        if self.inited:
            self.set_draw_required()

    def set_card_page(self, page: int):
        assert self.card_container is not None, "CardContainer is not set"
        self._card_page = page
        if self.inited and page >= -1 and page <= self.card_container.max_page and page != self.card_page:
            self.set_draw_required()

    def get_card_page(self) -> int:
        return self.card_page

    def get_card(self) -> Optional[PieceBase]:
        if self.card_container is None: 
            return None
        if self._card_name is None:
            return None 

        camp: CampBase = self.card_container.get_camp()
        assert isinstance(camp, CampBase), "Camp is not set in CardContainer"
        card = camp._get_card(self._card_name)

        return card

    @property
    def mate_slot_list(self) -> list[CardSlot]:
        assert self.card_container is not None, "CardContainer is not set"
        return self.card_container.card_slots

    # def tree_updated_callback(self):
    #     # 找到所有其他cardslot
    #     # 找到所有棋盘格
    #     for ui in self.ui_manager.traverse_ui(self.ui_manager.mainscreen):
    #         # if isinstance(ui, CardSlot) and ui.parent != self.card_container:
    #         #     # 不是自己所在的container的卡槽
    #         #     self._other_card_slots.append(ui)
    #         if isinstance(ui, ChessBoardBoxButton):
    #             self._chessboard_boxes.append(ui)

    @property
    def interactable_ui_list(self) -> Sequence[_CCGUIBase]:
        return self.mate_slot_list + self._other_card_slots + self._chessboard_boxes + self.page_buttons

    @property
    def font_size(self):
        return self.sys_icon_scale // 2

    def setup_layout(self):
        # 按长宽300，220  排版
        self.card_width = self.rect.width
        self.card_height = self.rect.height

        self.sys_icon_scale   = self.card_width // 6
        self.margin = (self.card_height - 3*self.sys_icon_scale) // 4

        self.piece_icon_scale = 2 * self.sys_icon_scale + self.margin

        self.x1 = self.margin
        self.x2 = self.card_width // 2
        self.y1 = self.margin
        self.y2 = self.margin + self.sys_icon_scale + self.margin
        self.y3 = self.margin + 2 * (self.sys_icon_scale + self.margin)

    def is_visible(self, relative_to = None):
        if self._hold_on and self._hold_on_card is not None:
            return super().is_visible(relative_to)
        else:
            return super().is_visible(relative_to) and self.get_card() is not None    
        # return super().is_visible(relative_to)

    def set_info(self):
        # 绘制卡牌的信息
        if self.get_hold_on() and self._hold_on_card is not None:
            card = self._hold_on_card
        else:
            card = self.get_card()
            
        if card is None:
            name = "无"
            mineral = 0
            gas = 0
            hp   = 0
            attack = 0
            piece_icon = self.ui_manager.load_sys_icon("no_card", self.piece_icon_scale)
        else:
            name = card.get_text(self.language)
            resource_cost = card.get_resource_cost()
            mineral = resource_cost.mineral
            gas = resource_cost.gas
            hp   = card.get_max_hp()
            attack = card.get_attack()
            piece_icon = self.ui_manager.load_piece_icon(card.get_icon_name(), 
                                                         self.piece_icon_scale, 
                                                         card.is_first_mover)

        self.resource_mineral.set_text(f"{mineral}")
        self.resource_gas.set_text(f"{gas}")
        self.hp_label.set_text(f"{hp}")
        self.attack_label.set_text(f"{attack}")
        self.icon_label.bg_bliter.set_image("general", piece_icon)

        self.info_box.set_text(name)

    def to_hovered_callback(self, event: pygame.Event, delta_time: float = 0):
        super().to_hovered_callback(event, delta_time)
        self.info_box.set_visible(True)

    def to_normal_callback(self, event: pygame.Event, delta_time: float = 0):
        super().to_normal_callback(event, delta_time)
        self.info_box.set_visible(False)

    def _draw(self, screen):
        self.set_info()
        super()._draw(screen)
        
    def dragging_start_callback(self):
        super().dragging_start_callback()
        if self.is_animating:
            return
        # 按下时提升层级
        if self.card_container is not None:
            self.set_card_page(self.card_container.current_page)

        for ui in self.interactable_ui_list:
            if isinstance(ui, CardSlot):
                ui.set_interactable_card_pressed(True)
                ui.set_draw_required()

    def dragging_release_on_irrelative_callback(self):
        assert self.card_container is not None, "CardContainer is not set"
        self.card_container.put_down_card(self, self.origin_parent)
    
    def dragging_release_on_other_callback(self, target: ButtonBase):
        assert self.card_container is not None, "CardContainer is not set"
        # 修改逻辑，动画和后端分离，先执行后端，接受返回结果，根据返回结果绘制动画

        result = True
        if isinstance(target, CardSlot) and self.get_card() is not None:
            if any([x.is_locked() for x in target.parent.card_slots]):
                result = False
            else:
                if target in self.card_container.card_slots:
                    # 放置在自己的容器内
                    self.card_container.put_down_card(self, target, new_card=None)
                    result = True
                elif target in self._other_card_slots:
                    # 后端取出卡片
                    card = self.card_container.get_camp().take_out_card(self.card_idx_in_list).copy()
                    target.parent.put_down_card(self, target, new_card=card)

                    # 闪烁动画还原自己
                    self.card_container.put_down_card(self, self.origin_parent, use_flash_animation=True)
                else:
                    raise NotImplementedError("Unknown CardSlot target")
        elif self.put_on_chessboard_boxes and isinstance(target, ChessBoardBoxButton) and target in self._chessboard_boxes:
            # 放置在棋盘上
            # 后端

            result = self.card_container.use_card(self, target)

                    # target.parent.set_piece_to_ui()

                # result = True
        
        if not result:
            self.dragging_release_on_irrelative_callback()

    def dragging_hovered_on_other_callback(self, target: ButtonBase):
        assert self.card_container is not None, "CardContainer is not set"
        if target in self.page_buttons:
            # 翻页
            if target == self.card_container.prev_button:
                self.card_container._prev_page()
            elif target == self.card_container.next_button:
                self.card_container._next_page()

    def dragging_release_callback(self):
        # 按下时提升层级
        self.set_card_page(-1)
        for ui in self.interactable_ui_list:
            if isinstance(ui, CardSlot):
                ui.set_interactable_card_pressed(False)
                ui.set_draw_required()
        
class CardContainer(CCGUIBBackground[CCGUIBBackground]):
    CARD_WIDTH = 144
    CARD_HEIGHT = 108
    CARD_MARGIN = 10
    PAGE_BUTTON_SIZE = 30

    path_animation_duration = 0.3
    flash_animation_duration = 0.8

    def __init__(self, parent, rect: RectLike, camp: CampBase|Battle, layout: tuple[int, int]):
        super().__init__(parent, rect)
        
        self._camp = camp
        self.layout = layout  # (列, 行)

        button_w            = CardContainer.CARD_WIDTH
        button_h            = CardContainer.CARD_HEIGHT
        intersection        = CardContainer.CARD_MARGIN
        page_button_size    = CardContainer.PAGE_BUTTON_SIZE

        self.rect.height = layout[1] * button_h + (layout[1] + 1) * intersection + page_button_size
        self.rect.width = layout[0] * button_w + (layout[0] + 1) * intersection

        # 创建翻页按钮
        page_operatior_y = layout[1] * (button_h + intersection) + intersection
        self.prev_button = ButtonBase(self, rect=pygame.Rect((intersection, page_operatior_y), 
                                                                  (page_button_size, page_button_size)),
                                           text="")
        self.prev_button.ui_name = f"{self.ui_name}_prev_button"
        # self.prev_button = InterfaceButton(rect=pygame.Rect((0, 0), (30, 30)),
                                        #    text="")
        self.prev_button.image = self.ui_manager.load_sys_icon("left")

        self.next_button = ButtonBase(self, rect=pygame.Rect((layout[0] * (button_w + intersection) - page_button_size, page_operatior_y), 
                                                                   (page_button_size, page_button_size)),
                                             text="")
        self.next_button.ui_name = f"{self.ui_name}_next_button"
        self.next_button.image = self.ui_manager.load_sys_icon("right")

        # 创建页码显示
        page_text_width = 60
        page_text_height = page_button_size
        self.page_text = TextLabel(self, pygame.Rect((self.rect.width // 2 - page_text_width // 2, page_operatior_y), 
                                                        (page_text_width, page_text_height)), text="")
        self.page_text.text_bliter.set_font_size(page_text_height // 2)
        self._page = 0

        self.card_slots: list[CardSlot] = []
        for y in range(layout[1]):
            for x in range(layout[0]):
                pos_x = x * (button_w + intersection) + intersection
                pos_y = y * (button_h + intersection) + intersection
                card_slot = CardSlot(self, rect=pygame.Rect((pos_x, pos_y), (button_w, button_h)))
                card_slot._idx = len(self.card_slots)
                self.card_slots.append(card_slot)

        for slot in self.card_slots:
            slot.add_friend_slot(self.card_slots)

        self.put_on_chessboard_boxes = True  # 是否允许放置在棋盘格上

        self.set_cards_to_ui()

    def _setup_new_card_ui(self, card_ui: CardUI, card: Optional[PieceBase] = None):
        if card is not None:
            card_ui.set_card_name(card.obj_id_name)
        card_ui.set_card_container(self)
        card_ui.set_card_page(self.current_page)
        card_ui.set_state(CardUI.STATE_NORMAL)
        for ui in self.ui_manager.traverse_ui(self.ui_manager.mainscreen):
            # if isinstance(ui, CardSlot) and ui.parent != self.card_container:
            #     # 不是自己所在的container的卡槽
            #     self._other_card_slots.append(ui)
            if isinstance(ui, ChessBoardBoxButton):
                card_ui._chessboard_boxes.append(ui)

    def create_card_ui(self, card_slot: CardSlot|CCGMainScreen, rect:Optional[RectLike] = None, card: Optional[PieceBase] = None) -> CardUI:
        if rect is None:
            rect = card_slot.get_rel_rect()
            rect = pygame.Rect((rect.x, rect.y), (CardContainer.CARD_WIDTH, CardContainer.CARD_HEIGHT))
        card_ui = CardUI(card_slot, rect=rect)
        if isinstance(card_slot, CardSlot):
            card_ui.set_card_ui_sub_idx(card_slot.slot_idx)
        else:
            card_ui.set_card_ui_sub_idx(-1)
        self._setup_new_card_ui(card_ui, card)

        return card_ui

    def get_camp(self) -> CampBase:
        if isinstance(self._camp, Battle):
            return self._camp.get_current_player().get_active_camp()
        return self._camp
    
    def set_camp(self, camp: CampBase|Battle):
        assert isinstance(camp, (CampBase, Battle)), "camp must be CampBase or Battle"
        self._camp = camp

    # def set_suspending_card_ui(self, card_ui: CardUI):
    #     assert all([x.has_child_like for x in self.card_slots])
    #     self._suspending_card_ui = card_ui
    #     self._suspending_card_ui.set_card_sub_idx(-1)
    #     self._suspending_card_ui.move_node_to(self)
    #     self._suspending_card_ui.rect.topleft = (0, 0)  # 初始位置
    #     self._suspending_card_ui.set_draw_required()

    # def get_suspending_card_ui(self) -> CardUI:
    #     return self._suspending_card_ui

    @property
    def card_buttons(self) -> list[CardUI]:
        cards = []
        for slot in self.card_slots:
            if slot.child is not None:
                cards.append(slot.child)
        return cards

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
        if self.get_camp() is None:
            return 0
        total_cards = len(self.get_camp()._card_in_hand)
        cards_per_page = self.layout[0] * self.layout[1]
        return (total_cards - 1) // cards_per_page

    def _push_card_ui(self, card_ui:CardUI|None, target_slot_idx: int, forward_empty: bool, 
                      animation_duration:float, use_flash_animation: bool = False):
        success = False
        # slot_empty = [not slot.has_child_like or (slot.child is not None and slot.child.get_card() is None)  for slot in self.card_slots] # [len(self.card_slots)]
        assert not any([slot.is_locked() for slot in self.card_slots]) # 默认所有卡都是可以移动的
        # 默认不存在空卡

        slot_empty = []
        _start = False
        _empty_count = 0
        for i in range(self.num_per_page-1, -1, -1):
            slot = self.card_slots[i]
            empty = not slot.has_child_like
            if not _start:
                if not empty:
                    _start = True
                else:
                    if i < target_slot_idx:
                        target_slot_idx -= 1
            if _start and empty:
                _empty_count += 1
            slot_empty.append(empty)
        slot_empty.reverse()
        target_slot_idx -= int(forward_empty)
        assert _empty_count + int(forward_empty) <= 1, "默认不存在2个以上间隔空位"

        # 先往前推
        move_action:list[tuple[int|None, int|None]] = []
        for idx in range(0, target_slot_idx+1):
            if slot_empty[idx]:
                continue # 卡槽本身是空的，跳过
            if idx == 0:
                if not forward_empty:
                    # 推到最前面了，没有空位了
                    continue
                else:
                    move_action.append((0, None)) # (from, to)
                    slot_empty[0] = True
            else:
                if slot_empty[idx-1]:
                    move_action.append((idx, idx-1))
                    slot_empty[idx] = True
                    slot_empty[idx-1] = False
                else:
                    pass

        if slot_empty[target_slot_idx]:
            # 目标位置已经空了 将卡放在这个位置
            move_action.append((None, target_slot_idx)) # (-1, target) 代表新卡
            success = True

        else:
            if sum(slot_empty) == 0:
                # 没有空位了，只能往下一页推
                _range = list(range(self.num_per_page-1, target_slot_idx - 1, -1))
            else:
                _range = list(range(slot_empty.index(True) - 1, target_slot_idx-1, -1))

            # 向前推失败，尝试向后推
            for idx in _range:
                if slot_empty[idx]:
                    continue # 卡槽本身是空的，跳过
                if idx == self.num_per_page-1:
                    # 推到最后面了
                    move_action.append((idx, None))
                    slot_empty[idx] = True
                else:
                    if slot_empty[idx+1]:
                        move_action.append((idx, idx+1))
                        slot_empty[idx] = True
                        slot_empty[idx+1] = False
                    else:
                        pass
            
            if slot_empty[target_slot_idx]:
                # 目标位置已经空了 将卡放在这个位置
                move_action.append((None, target_slot_idx)) # (None, target) 代表新卡
                success = True
        assert success, "没有成功将卡片放入卡槽"
        for from_idx, to_idx in move_action:
            if from_idx is None:
                assert to_idx is not None, "to_idx is None when from_idx is None"
                # 新卡
                if card_ui is not None:
                    if not use_flash_animation:
                        anim = DraggableButtonPathToSlotAnimation(card_ui, animation_duration, self.card_slots[to_idx])
                    else:
                        anim = DraggableButtonFlashToSlotAnimation(card_ui, animation_duration*2, self.card_slots[to_idx])
                    card_ui.add_animation(anim)
                else:
                    pass
            else:
                card_ui_to_move = self.card_slots[from_idx].child
                assert card_ui_to_move is not None
                if to_idx is None:
                    # 闪烁消失
                    anim = FlashAnimation(card_ui_to_move, animation_duration * 0.8)
                    anim.set_auto_remove(True)
                    card_ui_to_move.add_animation(anim)
                else:
                    if card_ui_to_move is not None:
                        if not use_flash_animation:
                            anim = DraggableButtonPathToSlotAnimation(card_ui_to_move, animation_duration, self.card_slots[to_idx])
                        else:
                            anim = DraggableButtonFlashToSlotAnimation(card_ui_to_move, animation_duration*2, self.card_slots[to_idx])
                        card_ui_to_move.add_animation(anim)
                    else:
                        assert self.card_slots[from_idx].is_locked, "卡槽没有卡牌，但没有被锁定"
                        # 没卡牌，但被锁定，说明有卡牌即将抵达。则不添加动画，也不修改slot_empty
                        continue

    # def _push_card_ui(self, card_ui:CardUI|None, target_slot_idx: int, push_backward: bool, add_card: bool, 
    #                   animation_duration:float, use_flash_animation: bool = False):
    #     pass 
        # # 如果有空位，先往前放
        # if push_backward:
        #     for i in range(target_slot_idx, -1, -1):
        #         if slot_empty[i]:
        #             target_slot_idx = i
        #             continue
        # if card_ui:
        #     if push_backward:
        #         push_direction = 1
        #         if card_ui.in_current_page and not add_card:
        #             dest = card_ui.card_sub_idx
        #             _range = list(range(dest-1, target_slot_idx-1, -1))
        #         else:
        #             dest = len(self.card_slots) - 1
        #             _range = list(range(dest, target_slot_idx-1, -1))
        #     else:
        #         push_direction = -1
        #         if card_ui.in_current_page:
        #             dest = card_ui.card_sub_idx
        #             _range = list(range(dest+1, target_slot_idx+1, 1))
        #         else:
        #             dest = 0
        #             _range = list(range(dest, target_slot_idx+1, 1))
        # else:
        #     if push_backward:
        #         push_direction = 1
        #         _range = list(range(len(self.card_slots) - 1, -1, -1))
        #         dest = len(self.card_slots) - 1
        #     else:
        #         push_direction = -1
        #         _range = list(range(0, len(self.card_slots), 1))
        #         dest = 0

        # _move_step = 0
        # for slot_idx in _range:
        #     if slot_empty[slot_idx]:
        #         # 没牌，跳过
        #         if not push_backward:
        #             _move_step += 1
        #             _move_step = min(_move_step, slot_idx)
        #     else:
        #         card_ui_to_move = self.card_slots[slot_idx].child
        #         if card_ui_to_move is not None:
        #             if slot_idx == dest:
        #                 slot_empty[slot_idx] = True # 设置为空
                        
        #                 # 最后/最前一个位置了，添加闪烁消失动画
        #                 anim = FlashAnimation(card_ui_to_move, animation_duration * 0.8)
        #                 anim.set_auto_remove(True)
        #                 card_ui_to_move.add_animation(anim)
        #                 card_ui_to_move.set_card_page(self.current_page + push_direction)

        #                 continue
        #             else:
        #                 next_i = slot_idx+push_direction
        #                 _count = 0
        #                 while slot_empty[next_i] and _count < _move_step and next_i < len(self.card_slots)-1 and next_i > 0:
        #                     next_i += push_direction
        #                     _count += 1
        #                 _target_slot = self.card_slots[next_i]

        #                 # 添加移动动画
        #                 if not use_flash_animation:
        #                     anim = DraggableButtonPathToSlotAnimation(card_ui_to_move, animation_duration, _target_slot)
        #                 else:
        #                     anim = DraggableButtonFlashToSlotAnimation(card_ui_to_move, animation_duration*2, _target_slot)
        #                 card_ui_to_move.add_animation(anim)

        #                 if _target_slot.child is not None:
        #                     if not _target_slot.child.get_card():
        #                         _target_slot.child.remove()  # 移除没有卡牌的UI
        #         else:
        #             assert self.card_slots[slot_idx].is_locked, "卡槽没有卡牌，但没有被锁定"
        #             # 没卡牌，但被锁定，说明有卡牌即将抵达。则不添加动画，也不修改slot_empty
        #             if not push_backward:
        #                 _move_step += 1
        #                 _move_step = min(_move_step, slot_idx)
        #             continue

        # # card_ui移动到目标位置 

        # # 添加移动动画
        # if card_ui is not None:
        #     target_slot_idx += push_direction * _move_step
        #     if target_slot_idx < 0 or target_slot_idx >= len(self.card_slots):
        #         # 超出范围，添加闪烁消失动画
        #         anim = FlashAnimation(card_ui, animation_duration)
        #         anim.set_auto_remove(True)
        #         card_ui.add_animation(anim)
        #     else:
        #         if not use_flash_animation:
        #             anim = DraggableButtonPathToSlotAnimation(card_ui, animation_duration, self.card_slots[target_slot_idx])
        #         else:
        #             anim = DraggableButtonFlashToSlotAnimation(card_ui, animation_duration*2, self.card_slots[target_slot_idx])
        #         card_ui.add_animation(anim)

    def use_card(self, card_ui:CardUI, target:ChessBoardBoxButton, animation_type_str: Literal["path", "flash"] = "path"):
        card_ui.set_hold_on(True)
        # 后端逻辑
        card = card_ui.get_card()
        camp = self.get_camp()
        if card is None or camp.board is None:
            return False
        
        # piece = self.get_camp().place_card(card, target.pos_in_board)
        piece = self.get_camp().card_to_config(card, target.pos_in_board)
        if piece is None:
            # 卡牌返回原位置
            return False
        
        # 创建棋子ui
        target.parent.create_piece_button_at(target)
        target.parent.select_location(target.pos_in_board) # 选中该位置
        target.parent.lock_location()
        
        anim = DissolveDownAnimation(card_ui, self.flash_animation_duration, cell_size=20, N = 3, disappear=True, auto_change_visibility=False)
        def on_animation_finish(anim_obj:DissolveDownAnimation[CardUI]):
            # 添加移动动画，将选图push到末尾，如果后面卡牌的话，通过闪烁出场
            anim_obj.ui.remove()
        anim.add_extra_finish_callback(on_animation_finish)
        card_ui.add_animation(anim)

        if camp.card_num - (self.current_page * self.num_per_page) <= 0:
            # 当前页没有卡牌了，翻到前一页
            self._prev_page()
            return True
        
        push_backward = False # 向前挤
        target_slot_idx = 7  # 最后一个位置
        if self.get_camp().card_num > (self.current_page + 1) * self.num_per_page - 1:
            # 后面还有卡牌
            card = self.get_camp()._get_card((self.current_page + 1) * self.num_per_page - 1)
            new_card = self.create_card_ui(self.card_slots[card_ui.card_sub_idx], card=card) # 在原位置创建新的CardUI
            new_card.dragging_start_callback() # 设置为拖拽状态
            new_card.rect = self.card_slots[-1].get_abs_rect().copy()  # 初始位置在最后一个位置
            new_card.rect.x += 50
            new_card.set_card_page(self.current_page + 1) # 从下一页来
        else:
            new_card = None
        self._push_card_ui(new_card, target_slot_idx, forward_empty=False, animation_duration = self.path_animation_duration)

        return True

    def put_down_card(self, card_ui: Optional[CardUI], target_slot: CardSlot, 
                      new_card:Optional[PieceBase] = None, use_flash_animation: bool = False) -> bool:
        assert target_slot in self.card_slots, "Target slot is not in this card container"

        if not new_card:
            # 在容器内移动
            assert card_ui is not None, "card_ui is None when new_card is None"
            # 后端逻辑
            self.get_camp().move_card(card_ui.card_idx_in_list,  target_slot.slot_idx_in_list)
            # 只考虑2种情况：向前挤、向后挤
            if card_ui.card_page < target_slot.parent.current_page: 
                # 向队尾挤
                forward_empty = True
            else:
                forward_empty = False
        else:
            # 放入新卡牌

            # 后端逻辑
            self.get_camp().take_in_card(new_card, target_slot.slot_idx_in_list)
            forward_empty = False  # 新卡牌放入时，向后挤

            if card_ui is not None:
                # 原位置创建新的CardUI
                card_ui = card_ui.copy(new_card)
            else:
                card_ui = self.create_card_ui(self.ui_manager.mainscreen, card=new_card)
                card_ui.rect = target_slot.get_abs_rect().copy()  # 初始位置在目标位置
            card_ui.card_container = self
            self._setup_new_card_ui(card_ui, new_card)
            card_ui.dragging_release_callback()
            

        self._push_card_ui(card_ui, target_slot.slot_idx, forward_empty, self.path_animation_duration, use_flash_animation)

        card_ui.parent.move_sub_node_to_top(card_ui)

        return True

    def set_cards_to_ui(self):
        for i in range(self.num_per_page):
            card_slot = self.card_slots[i]
            card_ui = card_slot.child
            _base = self.current_page * self.num_per_page

            card = self.get_camp()._get_card(_base + i)

            if card_ui is not None:
                if card is None:
                    card_ui.remove()  # 移除没有卡牌的UI
                    continue
                else:
                    card_ui.set_card_name(card.obj_id_name)
                    card_ui.set_card_ui_sub_idx(i)
                    card_ui.set_card_page(self.current_page)
            else:
                if card is None:
                    continue
                else:
                    # 创建新的CardUI
                    card_ui = self.create_card_ui(card_slot)
                    card_ui.set_card_name(card.obj_id_name)
                    card_ui.set_card_ui_sub_idx(i)
                    card_ui.set_card_page(self.current_page)

    def _change_page(self, page: int):
        if page < 0 or page > self.max_page or page == self.current_page:
            return

        for slot in self.card_slots:
            child = slot.child
            if child is not None:
                child.clear_animation()
            locked_for = slot._locked_for
            if locked_for is not None:
                locked_for.clear_animation()

        self._page = page
        self.set_cards_to_ui()
        self.page_text.set_draw_required()

    def _prev_page(self):
        self._change_page(self.current_page - 1)

    def _next_page(self):
        self._change_page(self.current_page + 1)

    def _response_ui_event(self):
        if self.prev_button.check_clicked():
            self._prev_page()
        if self.next_button.check_clicked():
            self._next_page()

class EditorCardContainer(CardContainer):
    def __init__(self, parent, rect: RectLike, camp: CampBase, layout: tuple[int, int]):
        super().__init__(parent, rect, camp, layout)        

        self.player_card_container: Optional[CardContainer] = None  # 关联的玩家卡牌容器

        self.put_on_chessboard_boxes = False  # 编辑器中不允许放置在棋盘格上

    def _setup_new_card_ui(self, card_ui:CardUI, card: Optional[PieceBase] = None):
        if self.inited and self.player_card_container is not None:
            card_ui._other_card_slots = self.player_card_container.card_slots
            card_ui._chessboard_boxes.clear()

    def set_player_card_container(self, player_card_container: CardContainer):
        self.player_card_container = player_card_container

        for slot in self.card_slots:
            card_ui = slot.child
            if card_ui is not None:
                self._setup_new_card_ui(card_ui)



    # def set_pieces(self, pieces: list[PieceBase]):
    #     """设置显示的卡牌"""
    #     for btn, piece in zip(self.card_buttons, pieces):
    #         btn.piece = piece
    #         if piece is not None:
    #             btn.text = piece.NAME
    #         else:
    #             btn.text = "No Card"
    #         btn.set_updated()