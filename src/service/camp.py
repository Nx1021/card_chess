from .tech import TechNode, Resource
from .cardchess_base import ChessBoardBase, PieceBase, CardChessObject, CampBase
from ..utils.json import load_json
import numpy as np

from typing import Optional


class EditorCamp(CampBase):
    NAME = "Editor"  # 阵营名称
    def __init__(self) -> None:
        super().__init__()

        self.resource = Resource(mineral=int(1e9), gas=int(1e9))  # 编辑器模式下资源无限
        # 初始化编辑器阵营特有的属性

        self._techs.find("ChineseBase").set_researched(True)
        self._techs.find("EuropeanBase").set_researched(True)

        self.camp_index = 0

        for k, v in self.registry.items():
            if issubclass(v, PieceBase) and v not in (PieceBase,):
                card = v(self)
                self._card_in_hand.set(card.obj_id_name, card)

    def take_in_card(self, card: PieceBase, position: int|None=None):
        return  # 编辑器模式下不允许放入卡牌

    def take_out_card(self, card_idx: int):
        for callback in self.take_out_card_callbacks:
            callback(self._card_in_hand[card_idx])
        # 取出卡牌
        return self._card_in_hand[card_idx].copy()

class ChineseCamp(CampBase):
    NAME = "China"  # 阵营名称
    def __init__(self) -> None:
        super().__init__()
        # 初始化中国阵营特有的属性

        self._techs.find("ChineseBase").set_researched(True)

class EuropeanCamp(CampBase):
    NAME = "Europe"  # 阵营名称
    def __init__(self) -> None:
        super().__init__()
        # 初始化欧洲阵营特有的属性

        self._techs.find("EuropeanBase").set_researched(True)