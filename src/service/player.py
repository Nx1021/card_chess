from ..utils.json import load_json, dump_json
from .camp import CampBase, ChineseCamp
from .cardchess_base import CardChessObject
import os

from typing import Optional

class Player(CardChessObject):
    NAME = "Player"
    def __init__(self, obj_id_name:Optional[str]=None) -> None:
        # 从个人配置文件读取所有信息
        self.name = "Player"

        self.preparation:list[CampBase] = [ChineseCamp()]  # 准备的阵营列表
        self.selected_camp_idx = 0  # 当前选择的阵营索引

        self._active_camp: Optional[CampBase] = None

    def start_battle(self) -> None:
        if self._active_camp is None:
            self._active_camp = self.get_current_camp().copy()

    def select_camp(self, idx: int) -> None:
        if 0 <= idx < len(self.preparation):
            self.selected_camp_idx = idx

    def get_current_camp(self) -> CampBase:
        return self.preparation[self.selected_camp_idx]

    def get_active_camp(self) -> CampBase:
        assert self._active_camp is not None, "未进入战斗状态"
        return self._active_camp

    def save_personal_config(self) -> None:
        pass

    def to_dict(self) -> dict:
        return super().to_dict() | {
            "name": self.name,
            "preparation": [camp.to_dict() for camp in self.preparation],
            "active_camp": self.get_active_camp().to_dict() if self.get_active_camp() else None,
            "selected_camp_idx": self.selected_camp_idx
        }
    
    @classmethod
    def from_dict(cls, data: dict):
        player = cls()  # 不从文件加载
        player.name = data.get("name", "Player")

        prep_list = data.get("preparation", [])
        player.preparation = [CampBase.from_dict(camp_data) for camp_data in prep_list]

        active_camp_data = data.get("active_camp")
        if active_camp_data:
            player._active_camp = CampBase.from_dict(active_camp_data)
        else:
            player._active_camp = None

        player.selected_camp_idx = data.get("selected_camp_idx", 0)
        return player
    
    @classmethod
    def load_personal_config(cls, filepath: str):
        if os.path.exists(filepath):
            data = load_json(filepath)
            return cls.from_dict(data)
        else:
            return cls()  # 返回默认配置
        

