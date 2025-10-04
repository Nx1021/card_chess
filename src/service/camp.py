from .tech import TechNode, Resource
from .piece_base import PieceBase, Card
from .chessborad_base import ChessBoardBase
from ..utils.json import load_json
import numpy as np

from typing import Optional

# 阵营类
class CampBase:
    NAME = "BaseCamp"  # 阵营名称
    def __init__(self) -> None:
        self.resource = Resource()  # 矿物资源

        self.techs = TechNode.build_from_json(load_json(r"src/service/config/tech.json"))

        self.piece_list:list[PieceBase] = []  # 该阵营拥有的棋子列表
        self.card_list:list[Card]  = []  # 该阵营拥有的卡牌列表

        self.take_in_card_callbacks = []  # 放入卡牌时的回调函数列表，函数签名为 func(card: Card)
        self.take_out_card_callbacks = [] # 取出卡牌时的回调函数
        self.place_card_callbacks = []  # 放置棋子时的回调函数，函数签名为 func(piece: PieceBase, position: np.ndarray)

        # 阵营技能

        # 召唤师技能

        self._editor_mode = False  # 是否为编辑模式

        self.board:Optional[ChessBoardBase] = None  # 关联的棋盘对象

    def move_card(self, card_idx:int, new_position:int):
        """将卡牌从 card_idx 移动到 new_position"""
        if 0 <= card_idx < len(self.card_list) and 0 <= new_position < len(self.card_list):
            card = self.card_list.pop(card_idx)
            self.card_list.insert(new_position, card)

    def take_in_card(self, card: Card, position: int|None=None):
        for callback in self.take_in_card_callbacks:
            callback(card)
        # 放入卡牌
        if position is None or position >= len(self.card_list):
            self.card_list.append(card)
        else:
            self.card_list.insert(position, card)

    def take_out_card(self, card_idx: int):
        for callback in self.take_out_card_callbacks:
            callback(self.card_list[card_idx])
        # 取出卡牌
        return self.card_list.pop(card_idx)

    def remove_card(self, card: Card|int):
        # 移除卡牌
        if isinstance(card, int):
            self.card_list.pop(card)
        else:
            self.card_list.remove(card)

    def place_card(self, card: Card, position: np.ndarray):
        assert self.board is not None, "Camp's board is not set"

        if self.resource.can_afford(card.cost) is False:
            print("资源不足，无法放置")
            return None  # 资源不足，无法放置
        
        if self.board.get_location(position).piece is not None:
            print("该位置已有棋子，无法放置")
            return None  # 该位置已有棋子，无法放置
        
        self.remove_card(card)  # 从卡牌列表中移除
        piece = card.create_piece(self.board)  # 传入棋盘对象
        self.resource.subtract(card.cost)  # 扣除资源

        for callback in self.place_card_callbacks:
            callback(piece)  # 传入一个新创建的棋子对象

        self.board.place_piece(piece, position)

    def enable_editor_mode(self):
        self._editor_mode = True

    def disable_editor_mode(self):
        self._editor_mode = False

    def is_editor_mode(self) -> bool:
        return self._editor_mode

class EditorCamp(CampBase):
    NAME = "Editor"  # 阵营名称
    def __init__(self) -> None:
        super().__init__()

        self.resource = Resource(mineral=int(1e9), gas=int(1e9))  # 编辑器模式下资源无限
        # 初始化编辑器阵营特有的属性

        self.techs["ChineseBase"].set_reached(True)
        self.techs["EuropeanBase"].set_reached(True)

        self.card_list = [Card(x) for x in PieceBase.registry.values()]

    def take_in_card(self, card: Card, position: int|None=None):
        return  # 编辑器模式下不允许放入卡牌

    def take_out_card(self, card_idx: int):
        for callback in self.take_out_card_callbacks:
            callback(self.card_list[card_idx])
        # 取出卡牌
        return self.card_list[card_idx].copy()

class ChineseCamp(CampBase):
    NAME = "China"  # 阵营名称
    def __init__(self) -> None:
        super().__init__()
        # 初始化中国阵营特有的属性

        self.techs["ChineseBase"].set_reached(True)

class EuropeanCamp(CampBase):
    NAME = "Europe"  # 阵营名称
    def __init__(self) -> None:
        super().__init__()
        # 初始化欧洲阵营特有的属性

        self.techs["EuropeanBase"].set_reached(True)