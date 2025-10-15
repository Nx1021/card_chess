import numpy as np
import pygame

from src.interface.gui import StyleDict
from typing import Optional, cast
from .gui import ButtonBase, StyleDictParaType, _CCGUIBase, CCGUI, CCGUIManager, ButtonBase, DraggableButton, RectLike, TextWithIcon, CCGUIBBackground, TextLabel
from .card_container import CardContainer
from ..service.cardchess_base import PieceBase, Location
from ..service.camp import CampBase
from ..service.battle import Battle, Timer
from ..service.tech import TechNode


class ResourceDisplay(TextWithIcon["PlayerPanel"]):
    def get_battle(self) -> Battle:
        return self.parent.get_battle()
    
    def set_resource_type(self, resource_type: str):
        self.resource_type = resource_type

    def get_binding_value(self):
        if self.resource_type == "mineral":
            return self.get_battle().get_current_player().get_active_camp().resource.mineral
        elif self.resource_type == "gas":
            return self.get_battle().get_current_player().get_active_camp().resource.gas
        else:
            raise ValueError("Invalid resource type")

class PlayerPanel(CCGUIBBackground[CCGUIBBackground]):
    def __init__(self, parent, rect: RectLike, battle: Battle):
        super().__init__(parent, rect)
        self._battle = battle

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
        self.resource_area_mineral = ResourceDisplay(self, rect=pygame.Rect(0, top_colume_height, width // 2, top_colume_height),
                                                  text="",
                                                  icon=self.ui_manager.load_sys_icon("mineral"), text_scale_ratio=0.8)
        self.resource_area_mineral.set_editable(True)
        self.resource_area_mineral.set_resource_type("mineral")
        self.resource_area_gas = ResourceDisplay(self, rect=pygame.Rect(width // 2, top_colume_height, width // 2, top_colume_height),
                                                    text="",
                                                    icon=self.ui_manager.load_sys_icon("gas"), text_scale_ratio=0.8)
        self.resource_area_gas.set_editable(True)
        self.resource_area_gas.set_resource_type("gas")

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
                                            camp=self._battle,
                                            layout=card_layout)
        self.card_container.rect.y = card_area_y0 + (card_area_height - self.card_container.rect.height) // 2

    def set_battle(self, battle: Battle):
        self._battle = battle
        self.card_container.set_camp(battle)

    def get_battle(self) -> Battle:
        return self._battle

    def set_data_to_ui(self):
        self.card_container.set_cards_to_ui()

        timers = self.get_battle().get_current_player_timers()
        self.player_total_timer.set_text(Timer.time_to_str(timers[0].remaining()))
        self.player_per_move_timer.set_text(Timer.time_to_str(timers[1].remaining()))

        self.player_name.set_text(self.get_battle().get_current_player().name)
        self.camp_name.set_text(self.get_battle().get_current_player().get_active_camp().NAME)

        self.set_draw_required(force=True)

    def _draw(self, screen: pygame.Surface):
        super()._draw(screen)

        self.resource_area_mineral.set_text(str(self.get_battle().get_current_player().get_active_camp().resource.mineral))
        self.resource_area_gas.set_text(str(self.get_battle().get_current_player().get_active_camp().resource.gas))
        timers = self.get_battle().get_current_player_timers()
        self.player_total_timer.set_text(Timer.time_to_str(timers[0].remaining()))
        self.player_per_move_timer.set_text(Timer.time_to_str(timers[1].remaining()))

        self.player_name.set_text(self.get_battle().get_current_player().name)
        self.camp_name.set_text(self.get_battle().get_current_player().get_active_camp().NAME)

    @staticmethod
    def amount_str_to_int(amount_str: str) -> Optional[int]:
        try:
            amount = int(amount_str)
            if amount < 0:
                amount = 0
            return amount
        except ValueError:
            return None

    def _response_ui_event(self):
        if self.resource_area_mineral.check_edited():
            self.get_battle().get_current_player().get_active_camp().resource.set_mineral(
                self.amount_str_to_int(self.resource_area_mineral.get_current_text())
            )
        if self.resource_area_gas.check_edited():
            self.get_battle().get_current_player().get_active_camp().resource.set_gas(
                self.amount_str_to_int(self.resource_area_gas.get_current_text())
            )
            
    def set_console_panel(self, panel):
        self._console_panel = panel
        
    def get_console_panel(self):
        return self._console_panel


class InfoPanel(CCGUIBBackground["ConsolePanel"]):
    WIDTH = 300
    HEIGHT = 400
    TEST_HEIGHT = 25
    TEST_WIDTH  = 55
    INNER_MARGIN = 10
    BORDER_WIDTH = 20
    ICON_SCALE   = 130
    SKILL_ICON_SCALE = 80
    DESCRIPTION_HEIGHT = 35
    OPERATION_HEIGHT = 25
    OPERATION_WIDTH = 125
    def __init__(self, parent, rect: RectLike):
        super().__init__(parent, rect)

        self.style = self.ui_manager.get_style("card")

        self.rect.width = self.WIDTH
        self.rect.height = self.HEIGHT

        # 初始化各元素
        self.type_text = TextLabel(self, (self.BORDER_WIDTH, 
                                          self.BORDER_WIDTH, 
                                          2 * self.TEST_WIDTH + self.INNER_MARGIN, 
                                          self.TEST_HEIGHT), "") # 类型
        self.name_text = TextLabel(self, (self.BORDER_WIDTH + 2 * (self.TEST_WIDTH + self.INNER_MARGIN), 
                                          self.BORDER_WIDTH, 
                                          self.ICON_SCALE, 
                                          self.TEST_HEIGHT), "") # 名称
        
        self.resource_mineral = TextWithIcon(self, 
                                             (self.BORDER_WIDTH, 
                                            self.BORDER_WIDTH + self.TEST_HEIGHT + self.INNER_MARGIN, 
                                            self.TEST_WIDTH, 
                                            self.TEST_HEIGHT), "", 
                                            icon=self.ui_manager.load_sys_icon("mineral"), text_scale_ratio=0.8) # 矿物
        
        self.resource_gas = TextWithIcon(self, 
                                        (self.BORDER_WIDTH + self.TEST_WIDTH + self.INNER_MARGIN, 
                                         self.BORDER_WIDTH + self.TEST_HEIGHT + self.INNER_MARGIN, 
                                         self.TEST_WIDTH, 
                                         self.TEST_HEIGHT), "", 
                                         icon=self.ui_manager.load_sys_icon("gas"), text_scale_ratio=0.8) # 气体
        
        self.hp_text = TextWithIcon(self, 
                                   (self.BORDER_WIDTH , 
                                    self.BORDER_WIDTH + 2 * (self.TEST_HEIGHT + self.INNER_MARGIN), 
                                    self.TEST_WIDTH, 
                                    self.TEST_HEIGHT), "", 
                                    icon=self.ui_manager.load_sys_icon("hp"), text_scale_ratio=0.8) # 生命值
        
        self.attack_text = TextWithIcon(self, 
                                      (self.BORDER_WIDTH + self.TEST_WIDTH + self.INNER_MARGIN, 
                                       self.BORDER_WIDTH + 2 * (self.TEST_HEIGHT + self.INNER_MARGIN), 
                                       self.TEST_WIDTH, 
                                       self.TEST_HEIGHT), "", 
                                       icon=self.ui_manager.load_sys_icon("attack"), text_scale_ratio=0.8) # 攻击力

        self.deploy_turn_text = TextWithIcon(self, 
                                             (self.BORDER_WIDTH , 
                                              self.BORDER_WIDTH + 3 * (self.TEST_HEIGHT + self.INNER_MARGIN), 
                                              self.TEST_WIDTH, 
                                              self.TEST_HEIGHT), "", 
                                             icon=self.ui_manager.load_sys_icon("deploy_turn"), text_scale_ratio=0.8) # 部署回合数
        
        self.reserve_txt      = TextWithIcon(self,
                                                (self.BORDER_WIDTH + self.TEST_WIDTH + self.INNER_MARGIN, 
                                                self.BORDER_WIDTH + 3 * (self.TEST_HEIGHT + self.INNER_MARGIN), 
                                                self.TEST_WIDTH, 
                                                self.TEST_HEIGHT), "", 
                                                icon=self.ui_manager.load_sys_icon("reserve"), text_scale_ratio=0.8) # 暂时不知道放什么，先留着
        
        self.player_text = TextWithIcon(self, 
                                     (self.BORDER_WIDTH, 
                                      self.BORDER_WIDTH + 4 * (self.TEST_HEIGHT + self.INNER_MARGIN), 
                                      self.TEST_WIDTH, 
                                      self.TEST_HEIGHT), "", 
                                     icon=self.ui_manager.load_sys_icon("user"), text_scale_ratio=0.8) # 所属玩家
        
        self.camp_text = TextWithIcon(self,
                                      (self.BORDER_WIDTH + self.TEST_WIDTH + self.INNER_MARGIN, 
                                        self.BORDER_WIDTH + 4 * (self.TEST_HEIGHT + self.INNER_MARGIN), 
                                        self.TEST_WIDTH, 
                                        self.TEST_HEIGHT), "", 
                                      icon=self.ui_manager.load_sys_icon("flag"), text_scale_ratio=0.8) # 所属阵营
        
        self.unit_icon = ButtonBase(self,
                                        (self.BORDER_WIDTH + 2 * (self.TEST_WIDTH + self.INNER_MARGIN), 
                                         self.BORDER_WIDTH + self.TEST_HEIGHT + self.INNER_MARGIN, 
                                         self.ICON_SCALE, 
                                         self.ICON_SCALE), "") # 单位图标
        
        self.skill_button_1 = ButtonBase(self,
                                              (self.BORDER_WIDTH, 
                                               self.BORDER_WIDTH + 5 * (self.TEST_HEIGHT + self.INNER_MARGIN), 
                                               self.SKILL_ICON_SCALE, 
                                               self.SKILL_ICON_SCALE), "") # 技能1
        
        self.skill_button_2 = ButtonBase(self,
                                              (self.BORDER_WIDTH + self.SKILL_ICON_SCALE + self.INNER_MARGIN, 
                                               self.BORDER_WIDTH + 5 * (self.TEST_HEIGHT + self.INNER_MARGIN), 
                                               self.SKILL_ICON_SCALE, 
                                               self.SKILL_ICON_SCALE), "") # 技能2
        
        self.skill_button_3 = ButtonBase(self,
                                                (self.BORDER_WIDTH + 2 * (self.SKILL_ICON_SCALE + self.INNER_MARGIN), 
                                                 self.BORDER_WIDTH + 5 * (self.TEST_HEIGHT + self.INNER_MARGIN), 
                                                 self.SKILL_ICON_SCALE, 
                                                 self.SKILL_ICON_SCALE), "") # 技能3
        
        self.description_text = TextLabel(self,
                                          (self.BORDER_WIDTH, 
                                           self.BORDER_WIDTH + \
                                                5 * (self.TEST_HEIGHT + self.INNER_MARGIN) +\
                                                      self.SKILL_ICON_SCALE + self.INNER_MARGIN, 
                                           self.rect.width - 2 * self.BORDER_WIDTH, 
                                           self.DESCRIPTION_HEIGHT), "") # 描述
        
        self.confirm_button = ButtonBase(self,
                                        (self.BORDER_WIDTH, 
                                         self.rect.height - self.BORDER_WIDTH - self.OPERATION_HEIGHT, 
                                         self.OPERATION_WIDTH, 
                                         self.OPERATION_HEIGHT), "确认") # 确认按钮
        self.cancel_button = ButtonBase(self,
                                        (self.rect.width - self.BORDER_WIDTH - self.OPERATION_WIDTH, 
                                         self.rect.height - self.BORDER_WIDTH - self.OPERATION_HEIGHT, 
                                         self.OPERATION_WIDTH, 
                                         self.OPERATION_HEIGHT), "取消") # 取消按钮
        
        self.location_name:Optional[str] = None
        self._last_piece:Optional[PieceBase] = None

    @property
    def background_color(self):
        return self.style.get("normal_bg", self.ui_manager.global_bg)

    def get_battle(self) -> Battle:
        return self.parent.get_battle()
    
    def _update(self, new_time: float):
        
        location = self.get_current_location()
        if location is None:
            self._set_info(None)
        else:
            update = False
            piece = location.piece
            if (piece is None and self._last_piece is not None) or \
                (piece is not None and self._last_piece is None):
                update = True
            elif piece is None and self._last_piece is None:
                pass
            else:
                assert piece is not None and self._last_piece is not None
                if piece is self._last_piece and piece.check_attribute_changed():
                    update = True
                elif piece is not self._last_piece:
                    update = True
                else:
                    update = False
            if update:
                self._set_info(location)
                self._last_piece = piece
                
        super()._update(new_time)
    
    def _draw(self, screen: pygame.Surface):
        super()._draw(screen)
        # 绘制边框
        border_color = self.style.get("normal_border", (255, 255, 255))
        pygame.draw.rect(screen, border_color, self.rect, width=3)

    def _set_info(self, location:Optional[Location]):
        if location is None or location.piece is None:
            self.name_text.set_text("")
            self.resource_mineral.set_text("")
            self.resource_gas.set_text("")
            self.hp_text.set_text("")
            self.attack_text.set_text("")
            self.deploy_turn_text.set_text("")
            self.reserve_txt.set_text("")
            self.player_text.set_text("")
            self.camp_text.set_text("")
            self.unit_icon.bg_bliter.set_image("general", None)
            self.skill_button_1.bg_bliter.set_image("general", None)
            self.skill_button_2.bg_bliter.set_image("general", None)
            self.skill_button_3.bg_bliter.set_image("general", None)
            self.description_text.set_text("")
            self.type_text.set_text("空位置")
            return
        else:
            piece = location.piece
            self.name_text.set_text(piece.get_text(self.language))
            self.resource_mineral.set_text(str(piece.get_resource_cost().mineral))
            self.resource_gas.set_text(str(piece.get_resource_cost().gas))
            self.hp_text.set_text(f"{piece.get_current_hp()}/{piece.get_max_hp()}")
            self.attack_text.set_text(str(piece.get_attack()))
            self.deploy_turn_text.set_text(str(piece.get_deploy_time()))
            self.reserve_txt.set_text("N/A")
            self.player_text.set_text("")
            self.camp_text.set_text(piece.get_camp().obj_id_name)
            self.unit_icon.bg_bliter.set_image("general", 
                                               self.ui_manager.load_piece_icon(piece.get_icon_name(), 
                                                                               self.unit_icon.rect.w, 
                                                                               piece.is_first_mover))
            skill_buttons = [self.skill_button_1, self.skill_button_2, self.skill_button_3]
            pass

            self.description_text.set_text(piece.get_description(self.language))
            self.type_text.set_text("单位")
        
        self.set_draw_required(force=True)

    def set_current_location(self, location: Optional[Location|str]):
        if location is None:
            self.location_name = None
            # 消失动画
            self.hide()
        else:
            if isinstance(location, str):
                self.location_name = location
            else:
                self.location_name = location.obj_id_name
            # 出现动画
            _location = self.get_current_location()
            assert _location is not None, "InfoPanel: location is None"
            self._set_info(_location)
            self.show()
    
    def get_current_location(self) -> Optional[Location]:
        if self.location_name is None:
            return None
        return Location.get_instance_by_type(Location, self.location_name)

    def _response_ui_event(self):
        super()._response_ui_event()
        if self.cancel_button.check_clicked():
            self.parent.get_chessboard_container().unlock_location()
            selected_box_button = self.parent.get_chessboard_container().selected_box_button
            assert selected_box_button is not None, "InfoPanel: selected_box_button is None"
            selected_piece_button = selected_box_button.child
            assert selected_piece_button is not None, "InfoPanel: selected_piece_button is None"
            piece = selected_piece_button.get_piece()
            assert piece is not None, "InfoPanel: piece is None"
            self.parent.get_chessboard_container().deselect_location()
            self.parent.get_chessboard_container().remove_piece_button(selected_piece_button)
            
            # 回到手牌
            card_slot = self.parent.get_player_panel().card_container.card_slots[0]
            self.parent.get_player_panel().card_container.put_down_card(None, card_slot, new_card=piece)
            
            # 棋盘上删除
            # chessboard = self.parent.get_chessboard_container().chessboard
            # chessboard.remove_piece(piece)

class TechNodeButton(ButtonBase["TechTreePanel"]):

    keys_text = {
        "name": dict(cn="名称", en="Name"),
        "is_reached": dict(cn="已研究", en="Researched"),
        "is_locked": dict(cn="未解锁", en="Locked"),
        "is_available": dict(cn="可研究", en="Available"),
        "pre_techs": dict(cn="前置科技", en="Pre-Techs"),
        "mutex_techs": dict(cn="互斥科技", en="Mutex-Techs"),
    }

    def __init__(self, parent: CCGUIBBackground, rect: pygame.Rect, tech_node_name: str):
        super().__init__(parent, rect, "")
        self.tech_node_name = tech_node_name

        self._sub_idx:tuple = (0, 0)

    def set_tech_node_name(self, name: str|TechNode):
        if isinstance(name, TechNode):
            self.tech_node_name = name.name
        else:
            self.tech_node_name = name

    def get_battle(self) -> Battle:
        return self.parent.get_battle()
    
    def get_tech_node(self) -> TechNode:
        tech_node_root = self.parent.get_tech_node_root()

        node = tech_node_root.find(self.tech_node_name)

        return node
    
    def get_tech_info_text(self) -> str:
        node = self.get_tech_node()
        info = node.get_info()

        language = self.ui_manager.language
        str_list = []
        str_list.append(f"{self.keys_text['name'][language]}: {info['text'].get(language, '')}")

        if info["is_reached"]:
            str_list.append(f"{self.keys_text['is_reached'][language]}")
        else:
            if info["is_locked"]:
                str_list.append(f"{self.keys_text['is_locked'][language]}")
            if info["is_available"]:
                str_list.append(f"{self.keys_text['is_available'][language]}")
        
        _pre_techs_list = []
        for pre_tech in info["pre_techs"]:
            pre_tech = cast(TechNode, pre_tech)
            _pre_techs_list.append(pre_tech.text.get(language, pre_tech.name))
        if len(_pre_techs_list) == 0:
            _pre_techs_list = ["无"]
        str_list.append(f"{self.keys_text['pre_techs'][language]}: {", ".join(_pre_techs_list)}")

        _mutex_techs_list = []
        for mutex_tech in info["mutex_techs"]:
            mutex_tech = cast(TechNode, mutex_tech)
            _mutex_techs_list.append(mutex_tech.text.get(language, mutex_tech.name))
        if len(_mutex_techs_list) == 0:
            _mutex_techs_list = ["无"]
        str_list.append(f"{self.keys_text['mutex_techs'][language]}: " + ", ".join(_mutex_techs_list))

        info_str = "\n".join(str_list)

        return info_str
    
    def exit_hovered_callback(self, event: pygame.Event, delta_time: float = 0):
        super().exit_hovered_callback(event, delta_time)
        self.parent.clear_info(self)

    def to_hovered_callback(self, event: pygame.Event, delta_time: float = 0):
        super().to_hovered_callback(event, delta_time)
        self.parent.set_info(self)

class TechTreePanel(CCGUIBBackground["ConsolePanel"]):
    WIDTH = 300
    HEIGHT = 450
    BUTTON_SIZE = 50
    def __init__(self, parent: CCGUIBBackground, rect: pygame.Rect, ):
        super().__init__(parent, rect)

        self.rect.width = self.WIDTH
        self.rect.height = self.HEIGHT

        self.tech_buttons: list[ButtonBase] = []

        tech_node_root = self.get_tech_node_root()
        tech_list = tech_node_root.to_2d_list()

        for i in range(self.WIDTH // self.BUTTON_SIZE):
            for j in range(self.HEIGHT // self.BUTTON_SIZE):
                btn = TechNodeButton(self, 
                                     pygame.Rect(i * self.BUTTON_SIZE, j * self.BUTTON_SIZE, self.BUTTON_SIZE, self.BUTTON_SIZE), 
                                     "")
                btn._sub_idx = (i, j)
                if 0 <= i < len(tech_list) and 0 <= j < len(tech_list[i]):
                    tech_node = tech_list[i][j]
                    if tech_node is not None:
                        btn.set_tech_node_name(tech_node.name)
                else:
                    btn.hide()
                self.tech_buttons.append(btn)

        self._hovering_on = None
        self.info_box = TextLabel(self, (0, 0, 150, 150), "")
        self.info_box.text_bliter.set_font_size(12)
        self.info_box.hide()

    def _update(self, new_time: float):
        super()._update(new_time)

    def get_battle(self) -> Battle:
        return self.parent.get_battle()

    def get_tech_node_root(self):
        battle = self.get_battle()
        current_camp = battle.get_current_player().get_active_camp()
        tech_node_root = current_camp.get_tech_node()
        return tech_node_root

    def set_info(self, tech_button: TechNodeButton):
        self.info_box.hide()

        tech_button_sub_idx = tech_button._sub_idx
        # 确定info_box的位置
        x = tech_button_sub_idx[0] * self.BUTTON_SIZE
        y = (tech_button_sub_idx[1] + 1) * self.BUTTON_SIZE

        right = x + self.info_box.rect.width
        bottom = y + self.info_box.rect.height

        if right > self.rect.width:
            x -= (self.info_box.rect.width - self.BUTTON_SIZE)
        if bottom > self.rect.height:
            y -= (self.info_box.rect.height + self.BUTTON_SIZE)
        
        self.info_box.rect.x = x
        self.info_box.rect.y = y

        text = tech_button.get_tech_info_text()
        self.info_box.set_text(text)

        self.info_box.show()

        self._hovering_on = tech_button

    def clear_info(self, tech_button: TechNodeButton):
        if self._hovering_on == tech_button:
            self._hovering_on = None
            self.info_box.set_text("")
            self.info_box.hide()

    def _draw(self, screen: pygame.Surface):
        return super()._draw(screen)

    @property
    def background_color(self):
        return self.style.get("normal_bg", self.ui_manager.global_bg)

class ConsolePanel(CCGUIBBackground[CCGUIBBackground]):
    WIDTH = 300
    HEIGHT = 860
    def __init__(self, parent: CCGUIBBackground, rect: pygame.Rect, battle: Battle):
        super().__init__(parent, rect)
        self._battle = battle
        self.info_panel = InfoPanel(self, (0, 0, self.WIDTH, self.HEIGHT),)
        self.tech_tree_panel = TechTreePanel(self, pygame.Rect(0, self.info_panel.rect.bottom + 10, self.WIDTH, self.HEIGHT - self.info_panel.rect.height - 10))

        self.rect.width = self.WIDTH
        self.rect.height = self.HEIGHT

        self.location_name:Optional[str] = None

    def get_battle(self) -> Battle:
        return self._battle

    def set_battle(self, battle: Battle):
        self._battle = battle

    def get_info_panel(self) -> InfoPanel:
        return self.info_panel
    
    def get_tech_tree_panel(self) -> TechTreePanel:
        return self.tech_tree_panel
    
    def set_chessboard_container(self, chessboard_container):
        self._chessboard_container = chessboard_container
        
    def get_chessboard_container(self):
        from .chessboard_container import ChessBoardContainer
        assert isinstance(self._chessboard_container, ChessBoardContainer)
        return self._chessboard_container
    
    def set_player_panel(self, player_panel:PlayerPanel):
        self._player_panel = player_panel
        
    def get_player_panel(self) -> PlayerPanel:
        return self._player_panel