import pygame

class SettingsScreen:
    def __init__(self, manager, screen_width, screen_height):
        self.manager = manager
        self.screen_width = screen_width
        self.screen_height = screen_height

        # 创建设置界面的按钮
        # self.back_button = 

    def check_sub_ui(self):
        if self.back_button.check_clicked():
            print("Back to Main Menu clicked!")
            return "main_menu"  # 返回主菜单

        return "settings_screen"

    def hide_buttons(self):
        """隐藏设置界面按钮"""
        self.back_button.hide()

    def show_buttons(self):
        """显示设置界面按钮"""
        self.back_button.show()
