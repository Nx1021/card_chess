import numpy as np
import pygame

from src.interface.gui import StyleDict
from typing import Optional
from .gui import ButtonBase, StyleDictParaType, _CCGUIBase, CCGUI, CCGUIManager, InterfaceButton, DraggableButton, RectLike, TextWithIcon, CCGUIBBackground
from .card_container import CardContainer
from ..service.piece_base import PieceBase
from ..service.camp import CampBase
from ..service.battle import Battle, Timer

class PlayerPanel(CCGUIBBackground):
    def __init__(self, parent: _CCGUIBase, rect: RectLike, battle: Battle):
        super().__init__(parent, rect)
        self.battle = battle

        # 初始化各元素
        width, height = self.rect.size

        
        top_colume_height = min(height // 16, 40)

        # 玩家名称、阵营名称显示区域
        self.player_name = TextWithIcon(self, rect=pygame.Rect(0, 0, width // 2, top_colume_height),
                                                text="",
                                                icon=self.ui_manager.load_sys_icon("user"), text_scale_ratio=0.8)
        self.camp_name   = TextWithIcon(self, rect=pygame.Rect(width // 2, 0, width // 2, top_colume_height),
                                                text="",
                                                icon=self.ui_manager.load_sys_icon("flag"), text_scale_ratio=0.8)

        # 资源显示区域
        self.resource_area_mineral = TextWithIcon(self, rect=pygame.Rect(0, top_colume_height, width // 2, top_colume_height),
                                                  text="",
                                                  icon=self.ui_manager.load_sys_icon("mineral"), text_scale_ratio=0.8)
        self.resource_area_mineral.ui_text.set_editable(True)
        self.resource_area_gas = TextWithIcon(self, rect=pygame.Rect(width // 2, top_colume_height, width // 2, top_colume_height),
                                                    text="",
                                                    icon=self.ui_manager.load_sys_icon("gas"), text_scale_ratio=0.8)
        self.resource_area_gas.ui_text.set_editable(True)

        # 时间显示区域
        self.player_total_timer = TextWithIcon(self, rect=pygame.Rect(0, top_colume_height * 2, width // 2, top_colume_height),
                                               text="",
                                               icon=self.ui_manager.load_sys_icon("total_time"), text_scale_ratio=0.8)
        self.player_per_move_timer = TextWithIcon(self, rect=pygame.Rect(width // 2, top_colume_height * 2, width // 2, top_colume_height),
                                                  text="",
                                                icon=self.ui_manager.load_sys_icon("per_move_time"), text_scale_ratio=0.8)
        
        # 底部操作按钮区域
        bottom_colume_height = min(height // 8, 60)

        # 卡牌区域
        card_area_y0 = top_colume_height * 3
        card_area_height = height - card_area_y0 - bottom_colume_height
        card_area_width = width

        card_layout = (max((card_area_width - CardContainer.CARD_MARGIN) // (CardContainer.CARD_WIDTH + CardContainer.CARD_MARGIN), 1),
                       max((card_area_height - CardContainer.CARD_MARGIN - CardContainer.PAGE_BUTTON_SIZE) // (CardContainer.CARD_HEIGHT + CardContainer.CARD_MARGIN), 1))
        self.card_container = CardContainer(self, rect=pygame.Rect(0, card_area_y0, card_area_width, card_area_height),
                                            camp=self.battle.get_current_player().get_current_camp(),
                                            layout=card_layout)
        self.card_container.rect.y = card_area_y0 + (card_area_height - self.card_container.rect.height) // 2

    def _draw(self, screen: pygame.Surface):
        super()._draw(screen)
        self.card_container.camp = self.battle.get_current_player().get_current_camp()
        self.card_container.set_cards_to_ui()

        self.resource_area_mineral.ui_text.set_text(str(self.battle.get_current_player().get_current_camp().resource.mineral))
        self.resource_area_gas.ui_text.set_text(str(self.battle.get_current_player().get_current_camp().resource.gas))
        timers = self.battle.get_current_player_timers()
        self.player_total_timer.ui_text.set_text(Timer.time_to_str(timers[0].remaining()))
        self.player_per_move_timer.ui_text.set_text(Timer.time_to_str(timers[1].remaining()))

        self.player_name.ui_text.set_text(self.battle.get_current_player().name)
        self.camp_name.ui_text.set_text(self.battle.get_current_player().get_current_camp().NAME)

    @staticmethod
    def amount_str_to_int(amount_str: str) -> Optional[int]:
        try:
            amount = int(amount_str)
            if amount < 0:
                amount = 0
            return amount
        except ValueError:
            return None

    def response_ui_event(self):
        if self.resource_area_mineral.ui_text.check_edited():
            self.battle.get_current_player().get_current_camp().resource.set_mineral(
                self.amount_str_to_int(self.resource_area_mineral.ui_text.get_current_text())
            )
        if self.resource_area_gas.ui_text.check_edited():
            self.battle.get_current_player().get_current_camp().resource.set_gas(
                self.amount_str_to_int(self.resource_area_gas.ui_text.get_current_text())
            )