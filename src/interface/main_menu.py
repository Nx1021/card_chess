import pygame
import enum


from .gui import ButtonBase, _CCGUIBase, CCGUI, CCGMainScreen, CCGUIBBackground, DissolveDownAnimation, FlashAnimation
from .chessboard_container import ChessBoardContainer
from .card_container import CardContainer, EditorCardContainer
from .player_container import PlayerPanel, InfoPanel, ConsolePanel
from ..service.cardchess_base import ChessBoardTest
from ..service.camp import CampBase, EditorCamp
from ..service.player import Player
from ..service.battle import Battle
from ..utils.json import dump_json, load_json


font_path = "C:/Windows/Fonts/msyh.ttc"  # 微软雅黑字体路径
# font_path = "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"  # Linux 下可能有的字体路径

# 设置字体大小

class ScreenState(enum.Enum):
    MAIN_MENU   = 1
    GAME        = 2
    EDITOR      = 3
    PREPARATION = 4
    SETTINGS    = 5


class SubInterfaceButton(ButtonBase):
    def __init__(self, parent, rect: pygame.Rect, text: str|dict[str, str]):
        super().__init__(parent, rect, text)
        self.style = self.ui_manager.get_style('sub_interface_button')

class TopInterface(CCGUIBBackground):
    def __init__(self):
        super().__init__(CCGMainScreen(), None)

        self.current_state = ScreenState.MAIN_MENU

        self.interface_dict = {
            ScreenState.MAIN_MENU: MainMenu(self),
            ScreenState.EDITOR: Editor(self),
        }

        self.interface_dict[ScreenState.MAIN_MENU].hide()
        self.set_current_state(ScreenState.EDITOR)
        self.interface_dict[self.current_state].show()

    def set_current_state(self, state: ScreenState):
        assert state in self.interface_dict, f"Interface for state {state} not implemented!"
        # 交换子元素顺序，确保当前界面先渲染
        self.current_state = state
        self.move_sub_node_to_bottom(self.current_interface)

    @property
    def current_interface(self) -> CCGUIBBackground:
        return self.interface_dict[self.current_state]

    def switch_to(self, new_state: ScreenState):
        if new_state not in self.interface_dict:
            print(f"Interface for state {new_state} not implemented!")
            return
        
        if new_state != self.current_state:
            # self.current_interface.hide()
            self.current_interface.add_animation(DissolveDownAnimation(self.current_interface, duration=1.0)) # 进一步提速，切换过程中不刷新背景，用背景的静帧替代
            # self.current_interface.add_animation(FlashAnimation(self.current_interface, duration=0.5,
            #                                                    last_surface=self.ui_manager.get_last_screen(self.current_interface.rect),
            #                                                    disappear=True))
            self.current_interface.set_enabled(False)
            self.set_current_state(new_state)
            self.current_interface.clear_animation()
            self.current_interface.set_enabled(True)
            self.current_interface.show()

class MainMenu(CCGUIBBackground[TopInterface]):
    def __init__(self, parent):
        super().__init__(parent, None)
        screen_width = self.ui_manager.screen_size[0]
        screen_height = self.ui_manager.screen_size[1]
        button_w = 200
        button_h = 150
        y_intersection = (screen_height - 4 * button_h) // 5

        x_start = (screen_width - button_w) // 2
        y_start = y_intersection

        # 创建主菜单界面的按钮
        self.start_button       = ButtonBase(self, rect=pygame.Rect((x_start, y_start), (button_w, button_h)),
                                                text='Start Game')
        self.editor_button      = ButtonBase(self, rect=pygame.Rect((x_start, y_start + button_h + y_intersection), (button_w, button_h)),
                                                text='Editor')
        self.preparation_button = ButtonBase(self, rect=pygame.Rect((x_start, y_start + 2 * (button_h + y_intersection)), (button_w, button_h)),
                                                text='Preparation')
        self.setting_button     = ButtonBase(self, rect=pygame.Rect((x_start, y_start + 3 * (button_h + y_intersection)), (button_w, button_h)),
                                                text='Settings')
        
        self.show()

    def _response_ui_event(self) -> ScreenState:
        new_state = ScreenState.MAIN_MENU
        if self.start_button.check_clicked():
            print("Start Game clicked!")
            new_state = ScreenState.GAME

        if self.editor_button.check_clicked():
            print("Editor clicked!")
            new_state = ScreenState.EDITOR

        if self.preparation_button.check_clicked():
            print("Preparation clicked!")
            new_state = ScreenState.PREPARATION

        if self.setting_button.check_clicked():
            print("Settings clicked!")
            new_state = ScreenState.SETTINGS

        self.parent.switch_to(new_state)

        return new_state

class EditorPanel(CCGUIBBackground[CCGUIBBackground]):
    def __init__(self, parent: CCGUIBBackground, rect: pygame.Rect):
        super().__init__(parent, rect)

        # 返回主菜单按钮
        (editor_interface_button_margin, editor_interface_button_w, editor_interface_button_h,
                editor_interface_button_x1, editor_interface_button_x_delta,
                editor_interface_button_y1, editor_interface_button_y_delta) = Editor.calc_layout()
        
        editor_interface_button_y1 = 0

        # 保存当前盘面按钮
        self.save_battle_button = SubInterfaceButton(self, 
                                            rect=pygame.Rect((editor_interface_button_x1, 
                                                              editor_interface_button_y1),
                                                                (editor_interface_button_w, 
                                                                 editor_interface_button_h)),
                                            text={'cn': "保存当前盘面", 'en': "Save Current Board"})
        self.load_battle_button = SubInterfaceButton(self,
                                            rect=pygame.Rect((editor_interface_button_x1 + editor_interface_button_x_delta, 
                                                              editor_interface_button_y1),
                                                                (editor_interface_button_w, 
                                                                 editor_interface_button_h)),
                                            text={'cn': "加载盘面", 'en': "Load Board"})
        self.clear_battle_button = SubInterfaceButton(self,
                                            rect=pygame.Rect((editor_interface_button_x1, 
                                                              editor_interface_button_y1 + editor_interface_button_y_delta),
                                                                (editor_interface_button_w, 
                                                                 editor_interface_button_h)),
                                            text={'cn': "清空盘面", 'en': "Clear Board"})
        # 切换玩家
        self.switch_player_button = SubInterfaceButton(self,
                                            rect=pygame.Rect((editor_interface_button_x1 + editor_interface_button_x_delta,
                                                              editor_interface_button_y1 + editor_interface_button_y_delta),
                                                                (editor_interface_button_w,
                                                                 editor_interface_button_h)),
                                            text={'cn': "切换玩家", 'en': "Switch Player"})

        self.editor_camp = EditorCamp()

        self.card_bank_interface = EditorCardContainer(self, pygame.Rect((0, editor_interface_button_y1 + editor_interface_button_y_delta * 2), (0, 0)), camp=self.editor_camp, layout=(2,4))

        self.adjust_size_to_min()

    def draw(self, screen: pygame.Surface):
        return super().draw(screen)

class Editor(CCGUIBBackground[TopInterface]):
    @classmethod
    def calc_layout(cls):
        editor_interface_button_margin = CardContainer.CARD_MARGIN
        editor_interface_button_w      = CardContainer.CARD_WIDTH
        editor_interface_button_h      = CardContainer.CARD_HEIGHT // 2
        editor_interface_button_x1     = editor_interface_button_margin
        editor_interface_button_x_delta = editor_interface_button_w + editor_interface_button_margin
        editor_interface_button_y1     = editor_interface_button_margin
        editor_interface_button_y_delta = editor_interface_button_h + editor_interface_button_margin

        return (editor_interface_button_margin, editor_interface_button_w, editor_interface_button_h,
                editor_interface_button_x1, editor_interface_button_x_delta,
                editor_interface_button_y1, editor_interface_button_y_delta)

    def __init__(self, parent: TopInterface):
        super().__init__(parent, None)

        chessboard = ChessBoardTest((9, 16))

        test_Player_1 = Player()
        test_Player_1.name = "玩家1"
        test_Player_2 = Player()
        test_Player_2.name = "玩家2"
        test_battle = Battle([test_Player_1, test_Player_2], chessboard)

        self.battle = test_battle
        self.battle.start_battle()

        # 返回主菜单按钮
        (editor_interface_button_margin, editor_interface_button_w, editor_interface_button_h,
                editor_interface_button_x1, editor_interface_button_x_delta,
                editor_interface_button_y1, editor_interface_button_y_delta) = self.calc_layout()

        self.back_button = SubInterfaceButton(self, 
                                            rect=pygame.Rect((editor_interface_button_x1, 
                                                              editor_interface_button_y1),
                                                                (editor_interface_button_w, 
                                                                 editor_interface_button_h)),
                                            text={'cn': "返回主菜单", 'en': "Back to Main Menu"})
        self.switch_edit_mode_button = SubInterfaceButton(self, 
                                            rect=pygame.Rect((editor_interface_button_x1 + editor_interface_button_x_delta, 
                                                              editor_interface_button_y1),
                                                                (editor_interface_button_w, 
                                                                 editor_interface_button_h)),
                                            text={'cn': "退出编辑模式", 'en': "Switch Edit Mode"})

        self.editor_panel = EditorPanel(self, rect = pygame.Rect((0, editor_interface_button_y1 + editor_interface_button_y_delta), (10000, 10000)))
        self.console_panel   = ConsolePanel(self, rect = pygame.Rect((10, editor_interface_button_y1 + editor_interface_button_y_delta), (10000, 10000)), battle=test_battle)
        self.console_panel.hide()
        self.battle.set_editor_camp(self.editor_panel.editor_camp)
        self.battle.set_edit_mode(True)


        # 切换编辑模式按钮
        chessboard_width = self.ui_manager.screen_size[0] * 0.5
        chessboard_height = self.ui_manager.screen_size[1]
        chessboard_x      = (self.ui_manager.screen_size[0] - chessboard_width) // 2
        chessboard_y      = 0

        self.chessboard_interface = ChessBoardContainer(self, 
                                                        pygame.Rect((chessboard_x, chessboard_y), 
                                                                    (chessboard_width, chessboard_height)), self.battle)

        player_x = chessboard_x + chessboard_width
        player_y = 0
        player_w = self.ui_manager.screen_size[0] - player_x
        player_h = self.ui_manager.screen_size[1]


        self.player_panel = PlayerPanel(self, pygame.Rect((player_x, player_y), (player_w, player_h)), battle=test_battle)

        self.editor_panel.card_bank_interface.set_player_card_container(self.player_panel.card_container)
        self.chessboard_interface.set_console_panel(self.console_panel)
        self.console_panel.set_player_panel(self.player_panel)
        self.player_panel.set_console_panel(self.console_panel)
        self.hide()

    # def _update(self, new_time: float):
    #     super()._update(new_time)
    #     self.player_panel.card_container.camp = self.battle.get_current_player().get_active_camp()

    @property
    def edit_mode(self) -> bool:
        return self.battle.is_edit_mode()

    def set_battle(self, battle: Battle):
        self.battle = battle
        self.battle.start_battle()
        self.battle.set_editor_camp(self.editor_panel.editor_camp)
        self.battle.set_edit_mode(True)
        self.chessboard_interface.set_battle(self.battle)
        self.player_panel.set_battle(self.battle)
        self.console_panel.set_battle(self.battle)

        self.set_data_to_ui()

    def set_data_to_ui(self):
        self.player_panel.set_data_to_ui()
        # self.chessboard_interface.set_piece_to_ui()

    def _response_ui_event(self):
        if self.back_button.check_clicked():
            self.parent.switch_to(ScreenState.MAIN_MENU)
        
        if self.switch_edit_mode_button.check_clicked():
            print("Switch Edit Mode clicked!")
            is_edit_mode = self.edit_mode
            if is_edit_mode:
                self.switch_edit_mode_button.text = {'cn': "进入编辑模式", 'en': "Enter Edit Mode"}
                self.battle.set_edit_mode(False)
                self.player_panel.resource_area_mineral.set_editable(False)
                self.player_panel.resource_area_gas.set_editable(False)

                self.chessboard_interface.clear_selected_piece_button()
                self.chessboard_interface.deselect_location()

                # anim = DissolveDownAnimation(self.editor_panel, duration=0.6, cell_size=30)
                # self.editor_panel.add_animation(anim)
                # self.editor_panel.set_enabled(False)
                # self.move_sub_node_to_top(self.editor_panel)
                # self.console_panel.clear_animation()
                # self.console_panel.set_enabled(True)
                self.console_panel.show()
                self.editor_panel.hide()
            else:
                self.switch_edit_mode_button.text = {'cn': "退出编辑模式", 'en': "Exit Edit Mode"}
                self.battle.set_edit_mode(True)
                self.player_panel.resource_area_mineral.set_editable(True)
                self.player_panel.resource_area_gas.set_editable(True)

                self.chessboard_interface.clear_selected_piece_button()
                self.chessboard_interface.deselect_location()
                
                # 交换显示
                # anim = DissolveDownAnimation(self.console_panel, duration=0.6, cell_size=30)
                # self.console_panel.set_enabled(False)
                # self.console_panel.add_animation(anim)
                # self.move_sub_node_to_top(self.console_panel)
                # self.editor_panel.clear_animation()
                # self.editor_panel.set_enabled(True)
                self.editor_panel.show()
                self.console_panel.hide()
            # self.ui_manager.set_global_updated()
            # self.chessboard_interface.chessboard.edit_mode = not self.chessboard_interface.chessboard.edit_mode

        if self.editor_panel.save_battle_button.check_clicked():
            print("Save Current Board clicked!")
            path = "test_save.json"
            dict_ = self.battle.to_dict()
            dump_json(path, dict_)
            print(f"Saved to {path}")

        elif self.editor_panel.load_battle_button.check_clicked():
            print("Load Board clicked!")
            path = "test_save.json"
            dict_ = load_json(path)
            battle = Battle.from_dict(dict_)
            self.set_battle(battle)

        elif self.editor_panel.clear_battle_button.check_clicked():
            pass


        if self.editor_panel.switch_player_button.check_clicked():
            print("Switch Player clicked!")
            self.battle.switch_player()
            self.set_data_to_ui()

            # self.ui_manager.set_global_updated()

        return ScreenState.EDITOR
    