import pygame

from .interface.gui import CCGUIManager
from .interface.main_menu import MainMenu, Editor, ScreenState, CCGUIBBackground, TopInterface
from .interface.game_screen import GameScreen
from .interface.settings_screen import SettingsScreen

from typing import TypedDict

# 初始化Pygame
pygame.init()


# 设置屏幕尺寸
screen_width, screen_height = 1280, 720
screen = pygame.display.set_mode((screen_width, screen_height))
pygame.display.set_caption("Pygame GUI Interface")

# 初始化pygame_gui的UI Manager
manager = CCGUIManager((screen_width, screen_height), "src/interface/theme/default.json")

# 游戏主循环
running = True
last_state = ScreenState.MAIN_MENU
current_state:ScreenState = ScreenState.MAIN_MENU  # 初始界面是主菜单

TopInterface()
manager.set_tree_inited()

while running:
    this_time = pygame.time.get_ticks() / 1000

    for event in pygame.event.get(): 
        if event.type == pygame.QUIT:
            running = False
        
        # 处理事件
        manager.process_events(event, this_time)

    # 根据当前界面显示不同的内容
    manager.response_ui_event()

    # 更新UI元素
    manager.update(this_time)

    # 填充背景色
    # screen.fill((255, 255, 255))  # 白色背景

    # 渲染UI
    manager.draw_ui(screen)

    # 更新屏幕
    pygame.display.update()

pygame.quit()
