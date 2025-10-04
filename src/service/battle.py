from .camp import CampBase
from .player import Player
from .chessborad_base import ChessBoardBase

from ..utils.timer import Timer

from typing import Optional

class Battle:
    def __init__(self, players: list[Player], chessboard: ChessBoardBase, time_cfg:Optional[tuple[int, int]]=None) -> None:
        self.players = players
        self.chessboard = chessboard

        self.total_time = time_cfg[0] if time_cfg else None  # 每个玩家的总时长（秒），None表示不限制
        self.per_move_time = time_cfg[1] if time_cfg else None  # 每个玩家每回合的时长（秒），None表示不限制
        self.players_total_timer    = [Timer(threshold=self.total_time) for _ in self.players]  # 每个玩家的总计时器
        self.players_per_move_timer = [Timer(threshold=self.per_move_time) for _ in self.players]  # 每个玩家每回合的计时器

        for player in self.players:
            player.get_current_camp().board = self.chessboard  # 关联棋盘对象

        self._current_turn = 0
        self._current_player_index = 0

        self._edit_mode = False  # 是否处于编辑模式（不计时，不切换玩家）

    def is_edit_mode(self) -> bool:
        return self._edit_mode
    
    def set_edit_mode(self, mode: bool) -> None:
        self._edit_mode = mode

    def switch_player(self):
        # 暂停上个玩家的计时器
        for timer in self.get_current_player_timers():
            timer.pause()
        # 切换到下个玩家
        self._current_player_index = (self._current_player_index + 1) % len(self.players)
        # 继续下个玩家的计时器
        for timer in self.get_current_player_timers():
            timer.resume()
        
        # 如果切换回第一个玩家，回合数加一
        if self.is_edit_mode():
            if self._current_player_index == 0:
                self._current_turn += 1

    def get_current_turn(self) -> int:
        return self._current_turn

    def get_current_player(self) -> Player:
        return self.players[self._current_player_index]
    
    def get_current_player_timers(self) -> tuple[Timer, Timer]:
        return (self.players_total_timer[self._current_player_index],
                self.players_per_move_timer[self._current_player_index])
    
    def start_battle(self):
        self._current_turn = 1
        self._current_player_index = len(self.players) - 1  # 切换玩家时会先+1
        self.switch_player()  # 切换到第一个玩家

    def pause_battle(self):
        for timer in self.get_current_player_timers():
            timer.pause()
        # 禁用所有操作

    def resume_battle(self):
        for timer in self.get_current_player_timers():
            timer.resume()

