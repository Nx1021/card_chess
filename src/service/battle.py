from .camp import CampBase
from .player import Player
from .cardchess_base import ChessBoardBase, CardChessObject

from ..utils.timer import Timer

from typing import Optional

class Battle(CardChessObject):
    NAME = "Battle"

    BATTLE_READY = 0  # 战斗准备中
    BATTLE_ONGOING = 1  # 战斗进行中
    BATTLE_PAUSED = 2  # 战斗暂停中
    BATTLE_ENDED = 3  # 战斗结束

    CAMP_INDEX_FIRST_MOVER = 0  # 先手阵营索引
    CAMP_INDEX_SECOND_MOVER = 1  # 后手阵营索引
    def __init__(self, players: list[Player], chessboard: ChessBoardBase, time_cfg:Optional[tuple[int, int]]=None) -> None:
        self._state = Battle.BATTLE_READY
        
        self.players = players
        self.chessboard = chessboard

        self.total_time = time_cfg[0] if time_cfg else None  # 每个玩家的总时长（秒），None表示不限制
        self.per_move_time = time_cfg[1] if time_cfg else None  # 每个玩家每回合的时长（秒），None表示不限制
        self.players_total_timer    = [Timer(threshold=self.total_time) for _ in self.players]  # 每个玩家的总计时器
        self.players_per_move_timer = [Timer(threshold=self.per_move_time) for _ in self.players]  # 每个玩家每回合的计时器

        self._current_turn = 0
        self._current_player_index = 0

        self._edit_mode = False  # 是否处于编辑模式（不计时，不切换玩家）
        self.editor_camp = None  # 编辑模式下使用的阵营

    def get_state(self) -> int:
        return self._state
    
    def set_state(self, state: int) -> None:
        assert state in (Battle.BATTLE_READY, Battle.BATTLE_ONGOING, Battle.BATTLE_PAUSED, Battle.BATTLE_ENDED)
        self._state = state

    def is_edit_mode(self) -> bool:
        return self._edit_mode
    
    def set_edit_mode(self, mode: bool) -> None:
        assert self.editor_camp is not None, "编辑模式下未设置编辑阵营"
        self._edit_mode = mode

    def set_editor_camp(self, camp: CampBase) -> None:
        self.editor_camp = camp

    def get_editor_camp(self) -> CampBase:
        assert self.editor_camp is not None, "编辑模式下未设置编辑阵营"
        return self.editor_camp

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
        if self._state == Battle.BATTLE_READY:
            for player, camp_index in zip(self.players, [self.CAMP_INDEX_FIRST_MOVER, self.CAMP_INDEX_SECOND_MOVER]):
                player.start_battle() 
                player.get_active_camp().board = self.chessboard
                player.get_active_camp().camp_index = camp_index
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

    def to_dict(self) -> dict:
        return {
            "players": [player.to_dict() for player in self.players],
            "chessboard": self.chessboard.to_dict(),
            "time_cfg": (self.total_time, self.per_move_time),
            "players_total_timer": [timer.to_dict() for timer in self.players_total_timer],
            "players_per_move_timer": [timer.to_dict() for timer in self.players_per_move_timer],
            "current_turn": self._current_turn,
            "current_player_index": self._current_player_index,
            "edit_mode": self._edit_mode
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "Battle":
        players_data = data.get("players", [])
        players = [Player.from_dict(player_data) for player_data in players_data]

        chessboard_data = data.get("chessboard", {})
        chessboard = ChessBoardBase.from_dict(chessboard_data)

        time_cfg = tuple(data.get("time_cfg", (None, None)))
        battle = cls(players=players, chessboard=chessboard, time_cfg=time_cfg)

        players_total_timer_data = data.get("players_total_timer", [])
        for i, timer_data in enumerate(players_total_timer_data):
            if i < len(battle.players_total_timer):
                battle.players_total_timer[i] = Timer.from_dict(timer_data)
        players_per_move_timer_data = data.get("players_per_move_timer", [])
        for i, timer_data in enumerate(players_per_move_timer_data):
            if i < len(battle.players_per_move_timer):
                battle.players_per_move_timer[i] = Timer.from_dict(timer_data)

        battle._current_turn = data.get("current_turn", 0)
        battle._current_player_index = data.get("current_player_index", 0)
        battle._edit_mode = data.get("edit_mode", False)

        return battle

