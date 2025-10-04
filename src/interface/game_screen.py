import pygame

class GameScreen:
    def __init__(self, manager, screen_width, screen_height):
        self.manager = manager
        self.screen_width = screen_width
        self.screen_height = screen_height

        # # 创建游戏界面的按钮
        # self.restart_button = pygame_gui.elements.UIButton(relative_rect=pygame.Rect((350, 300), (100, 50)),
        #                                                    text='Restart',
        #                                                    manager=self.manager)
        # self.quit_button = pygame_gui.elements.UIButton(relative_rect=pygame.Rect((350, 400), (100, 50)),
        #                                                  text='Quit to Main Menu',
        #                                                  manager=self.manager)

    # def update_buttons(self):
    #     if self.restart_button.check_clicked():
    #         print("Restart clicked!")
    #         # Restart the game logic (for now just printing)
        
    #     if self.quit_button.check_clicked():
    #         print("Quit to Main Menu clicked!")
    #         return "main_menu"  # 返回主菜单

    #     return "game_screen"

    # def hide_buttons(self):
    #     """隐藏游戏界面按钮"""
    #     self.restart_button.hide()
    #     self.quit_button.hide()

    # def show_buttons(self):
    #     """显示游戏界面按钮"""
    #     self.restart_button.show()
    #     self.quit_button.show()
