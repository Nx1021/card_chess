import pygame
import enum

from .gui import InterfaceButton, _CCGUIBase, CCGUI, CCGMainScreen, CCGUIBBackground
from .chessboard_container import ChessBoardContainer
from .card_container import CardContainer
from .player_container import PlayerPanel
from ..service.chessborad_base import ChessBoardTest
from ..service.camp import CampBase, EditorCamp
from ..service.player import Player
from ..service.battle import Battle


font_path = "C:/Windows/Fonts/msyh.ttc"  # 微软雅黑字体路径
# font_path = "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"  # Linux 下可能有的字体路径

# 设置字体大小

class ScreenState(enum.Enum):
    MAIN_MENU   = 1
    GAME        = 2
    EDITOR      = 3
    PREPARATION = 4
    SETTINGS    = 5


class SubInterfaceButton(InterfaceButton):
    def __init__(self, parent: _CCGUIBase, rect: pygame.Rect, text: str|dict[str, str]):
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

    @property
    def current_interface(self) -> CCGUIBBackground:
        return self.interface_dict[self.current_state]

    def switch_to(self, new_state: ScreenState):
        if new_state not in self.interface_dict:
            print(f"Interface for state {new_state} not implemented!")
            return
        
        if new_state != self.current_state:
            self.current_interface.hide()
            self.current_state = new_state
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
        self.start_button       = InterfaceButton(self, rect=pygame.Rect((x_start, y_start), (button_w, button_h)),
                                                text='Start Game')
        self.editor_button      = InterfaceButton(self, rect=pygame.Rect((x_start, y_start + button_h + y_intersection), (button_w, button_h)),
                                                text='Editor')
        self.preparation_button = InterfaceButton(self, rect=pygame.Rect((x_start, y_start + 2 * (button_h + y_intersection)), (button_w, button_h)),
                                                text='Preparation')
        self.setting_button     = InterfaceButton(self, rect=pygame.Rect((x_start, y_start + 3 * (button_h + y_intersection)), (button_w, button_h)),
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

class Editor(CCGUIBBackground[TopInterface]):
    def __init__(self, parent: TopInterface):
        super().__init__(parent, None)

        # 返回主菜单按钮
        editor_interface_button_margin = CardContainer.CARD_MARGIN
        editor_interface_button_w      = CardContainer.CARD_WIDTH
        editor_interface_button_h      = CardContainer.CARD_HEIGHT // 2
        editor_interface_button_x1     = editor_interface_button_margin
        editor_interface_button_x_delta = editor_interface_button_w + editor_interface_button_margin
        editor_interface_button_y1     = editor_interface_button_margin
        editor_interface_button_y_delta = editor_interface_button_h + editor_interface_button_margin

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
                                            text={'cn': "切换编辑模式", 'en': "Switch Edit Mode"})

        # 保存当前盘面按钮
        self.save_battle_button = SubInterfaceButton(self, 
                                            rect=pygame.Rect((editor_interface_button_x1, 
                                                              editor_interface_button_y1 + editor_interface_button_y_delta),
                                                                (editor_interface_button_w, 
                                                                 editor_interface_button_h)),
                                            text={'cn': "保存当前盘面", 'en': "Save Current Board"})
        self.load_battle_button = SubInterfaceButton(self,
                                            rect=pygame.Rect((editor_interface_button_x1 + editor_interface_button_x_delta, 
                                                              editor_interface_button_y1 + editor_interface_button_y_delta),
                                                                (editor_interface_button_w, 
                                                                 editor_interface_button_h)),
                                            text={'cn': "加载盘面", 'en': "Load Board"})
        self.clear_battle_button = SubInterfaceButton(self,
                                            rect=pygame.Rect((editor_interface_button_x1, 
                                                              editor_interface_button_y1 + 2 * editor_interface_button_y_delta),
                                                                (editor_interface_button_w, 
                                                                 editor_interface_button_h)),
                                            text={'cn': "清空盘面", 'en': "Clear Board"})
        # 切换玩家
        self.switch_player_button = SubInterfaceButton(self,
                                            rect=pygame.Rect((editor_interface_button_x1 + editor_interface_button_x_delta,
                                                              editor_interface_button_y1 + 2 * editor_interface_button_y_delta),
                                                                (editor_interface_button_w,
                                                                 editor_interface_button_h)),
                                            text={'cn': "切换玩家", 'en': "Switch Player"})

        editor_camp = EditorCamp()

        # 切换编辑模式按钮
        chessboard_width = self.ui_manager.screen_size[0] * 0.5
        chessboard_height = self.ui_manager.screen_size[1]
        chessboard_x      = (self.ui_manager.screen_size[0] - chessboard_width) // 2
        chessboard_y      = 0
        self.chessboard_interface = ChessBoardContainer(self, 
                                                        pygame.Rect((chessboard_x, chessboard_y), (chessboard_width, chessboard_height)), editor_camp, chessboard=ChessBoardTest((9, 6)))

        self.card_bank_interface = CardContainer(self, pygame.Rect((0, 200), (100, 100)), camp=editor_camp, layout=(2,4))

        player_x = self.chessboard_interface.rect.right
        player_y = 0
        player_w = self.ui_manager.screen_size[0] - player_x
        player_h = self.ui_manager.screen_size[1]

        test_Player_1 = Player("player1")
        test_Player_1.name = "玩家1"
        test_Player_2 = Player("player2")
        test_Player_2.name = "玩家2"
        test_battle = Battle([test_Player_1, test_Player_2], self.chessboard_interface.chessboard)

        self.battle = test_battle
        self.player_panel = PlayerPanel(self, pygame.Rect((player_x, player_y), (player_w, player_h)), battle=test_battle)

        self.hide()

    @property
    def edit_mode(self) -> bool:
        return self.battle.is_edit_mode()

    def _response_ui_event(self):
        if self.back_button.check_clicked():
            self.parent.switch_to(ScreenState.MAIN_MENU)
        
        if self.switch_edit_mode_button.check_clicked():
            print("Switch Edit Mode clicked!")
            is_edit_mode = self.edit_mode
            if is_edit_mode:
                self.switch_edit_mode_button.text = {'cn': "进入编辑模式", 'en': "Enter Edit Mode"}
                self.battle.set_edit_mode(False)
                self.card_bank_interface.hide()
                self.save_battle_button.hide()
                self.load_battle_button.hide()
                self.clear_battle_button.hide()
                self.switch_player_button.hide()
            else:
                self.switch_edit_mode_button.text = {'cn': "退出编辑模式", 'en': "Exit Edit Mode"}
                self.battle.set_edit_mode(True)
                self.card_bank_interface.show()
                self.save_battle_button.show()
                self.load_battle_button.show()
                self.clear_battle_button.show()
                self.switch_player_button.show()
            # self.ui_manager.set_global_updated()
            # self.chessboard_interface.chessboard.edit_mode = not self.chessboard_interface.chessboard.edit_mode

        if self.switch_player_button.check_clicked():
            print("Switch Player clicked!")
            self.battle.switch_player()
            self.player_panel.set_draw_required()

            # self.ui_manager.set_global_updated()

        return ScreenState.EDITOR
    