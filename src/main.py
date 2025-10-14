import pygame

from .interface.gui import CCGUIManager
from .interface.main_menu import MainMenu, Editor, ScreenState, CCGUIBBackground, TopInterface
from .interface.game_screen import GameScreen

from typing import TypedDict
import time

# 初始化Pygame
pygame.init()
pygame.mouse.set_visible(False)

# 设置屏幕尺寸
screen_width, screen_height = 1280, 960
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

last_time = pygame.time.get_ticks() / 1000
while running:
    this_time = pygame.time.get_ticks() / 1000
    delta_time = this_time - last_time
    last_time = this_time

    # 更新UI元素
    start = time.perf_counter()
    manager.update_ui(this_time)
    # print(f"UI Manager update_ui time: {time.perf_counter() - start:.4f} s")

    start = time.perf_counter()
    for event in pygame.event.get(): 
        if event.type == pygame.QUIT:
            running = False
        
        # 处理事件
        manager.process_events(event, this_time)
    # print(f"UI Manager process_events time: {time.perf_counter() - start:.4f} s")


    # 根据当前界面显示不同的内容
    start = time.perf_counter()
    manager.response_ui_event()
    # print(f"UI Manager response_ui_event time: {time.perf_counter() - start:.4f} s")

    # 填充背景色
    # screen.fill((255, 255, 255))  # 白色背景

    # 渲染UI
    start = time.perf_counter()
    manager.draw_ui(screen)
    # print(f"UI Manager draw_ui time: {time.perf_counter() - start:.4f} s")

    # 更新屏幕
    start = time.perf_counter()
    pygame.display.update()
    # print(f"pygame.display.update time: {time.perf_counter() - start:.4f} s")

pygame.quit()
