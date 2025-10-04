from ..utils.json import load_json, dump_json
from .camp import CampBase, ChineseCamp
import os

class Player:
    def __init__(self, personal_config_file: str) -> None:
        # 从个人配置文件读取所有信息
        self.name = "Player"
        if os.path.exists(personal_config_file):
            self.personal_config_file = load_json(personal_config_file)
        else:
            self.personal_config_file = {}

        self.preparation:list[CampBase] = [ChineseCamp()]  # 准备的阵营列表
        self.selected_camp_idx = 0  # 当前选择的阵营索引

    def select_camp(self, idx: int) -> None:
        if 0 <= idx < len(self.preparation):
            self.selected_camp_idx = idx

    def get_current_camp(self) -> CampBase:
        return self.preparation[self.selected_camp_idx]

    def save_personal_config(self) -> None:
        pass

