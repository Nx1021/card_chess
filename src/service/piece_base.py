import numpy as np
import abc
from typing import TypedDict, Literal, Optional, Callable
from .resource import Resource

class DirectionalEdge:
    def __init__(self, start:"Location", end:"Location"):
        self.start = start
        self.end = end

    def operate(self, piece:"PieceBase", node:"MovementNode"):
        pass

    def __repr__(self):
        return f"Edge({self.start.position} -> {self.end.position})"

class TopographyBase(abc.ABC):
    def __init__(self):
        pass

    @abc.abstractmethod
    def operate(self, piece:"PieceBase", node:"MovementNode"):
        pass    

class Location:
    def __init__(self, position:np.ndarray, topography:TopographyBase, piece:Optional["PieceBase"]=None):
        self.position = position
        self.topography = topography
        self.piece = piece

        self.edges:dict[StepDirection.DIRECTION_LIST, DirectionalEdge] = {}  # 连接的边

    def __repr__(self) -> str:
        return f"Location({self.position}, piece={self.piece.__class__.__name__ if self.piece else 'None'}, topo={self.topography.__class__.__name__})"

class StepDirection():
    """表示移动方向的枚举"""
    UP          = np.array([0, 1])
    DOWN        = np.array([0, -1])
    LEFT        = np.array([1, 0])
    RIGHT       = np.array([-1, 0])
    LEFT_UP     = np.array([1, 1])
    RIGHT_UP    = np.array([-1, 1])
    LEFT_DOWN   = np.array([1, -1])
    RIGHT_DOWN  = np.array([-1, -1])

    DIRECTION_LIST = Literal["UP", "DOWN", "LEFT", "RIGHT", "LEFT_UP", "RIGHT_UP", "LEFT_DOWN", "RIGHT_DOWN"]

    @staticmethod
    def get_direction(idx:DIRECTION_LIST | int):
        if isinstance(idx, str):
            idx = ["UP", "DOWN", "LEFT", "RIGHT",
                   "LEFT_UP", "RIGHT_UP", "LEFT_DOWN", "RIGHT_DOWN"].index(idx)
        return [StepDirection.UP, StepDirection.DOWN, StepDirection.LEFT, StepDirection.RIGHT,
                StepDirection.LEFT_UP, StepDirection.RIGHT_UP, StepDirection.LEFT_DOWN, StepDirection.RIGHT_DOWN][idx]

class MovePath():
    def __init__(self, path:list[np.ndarray]=None):
        self.path:list[np.ndarray] = path if path is not None else []

    def add_step(self, step:np.ndarray):
        self.path.append(step)

    def clear(self):
        self.path.clear()

    @classmethod    
    def straight_path(cls, direction:np.ndarray, length:int):
        """创建一条直线路径"""
        path = cls()
        for _ in range(length):
            path.add_step(direction)
        return path

class MovementNode():
    def __init__(self, last_node:Optional["MovementNode"], 
                 last_direction:Optional[np.ndarray], 
                 position:np.ndarray, *, next_node:dict[StepDirection.DIRECTION_LIST, "MovementNode"]=None):
        self.last_move:Optional[MovementNode] = last_node
        self.last_direction = last_direction
        self.position = position
        self.next_node = next_node

        self.branch_id = 0 # 分支编号

        self._skip = False # 实现剪枝

    def add_move(self, direction:StepDirection.DIRECTION_LIST):
        if direction in self.next_node:
            return self.next_node[direction]
        new_node = MovementNode(self, direction, self.position + StepDirection.get_direction(direction))
        self.next_node[direction] = new_node
        return new_node
    
    def traverse(self):
        yield self, self.last_direction, self.position
        self.generate_next()
        for node in self.next_node.values():
            if node._skip:
                continue
            yield from node.traverse()

    def generate_next(self):
        pass

    def set_skip(self):
        self._skip = True
        for node in self.next_node.values():
            node.set_skip()

    def set_branch_id(self, branch_id:int):
        self.branch_id = branch_id
        for node in self.next_node.values():
            node.set_branch_id(branch_id)
    
    @classmethod
    def root_node(cls):
        return cls(None, None, np.array([0, 0]), next_node={})

class StraightMovementNode(MovementNode):
    def generate_next(self):
        if self.last_direction in self.next_node:
            return  # 已经生成过了
        self.add_move(self.last_direction)

class PieceInteraction():
    def __init__(self, piece, interaction_object:"PieceBase", position:np.ndarray, interaction_callback:str|Callable):
        self.piece = piece
        self.interaction_piece = interaction_object
        self.action_position = position
        self.interaction_callback = interaction_callback  # 交互回调函数

class _PieceConfig(TypedDict):
    cost: dict
    hp: int
    attack: int

class Card:
    def __init__(self, piece_type:type["PieceBase"]):
        self.piece_type:type[PieceBase] = piece_type  # 卡牌对应的棋子类型
        self.cost:Resource  = PieceBase.registry[piece_type.NAME].COST
        self.hp:int         = PieceBase.registry[piece_type.NAME].HP
        self.attack:int     = PieceBase.registry[piece_type.NAME].ATTACK
        self.name:str       = piece_type.NAME

    def create_piece(self, board) -> "PieceBase":
        return self.piece_type(board)
    
    def copy(self) -> "Card":
        new_card = Card(self.piece_type)
        new_card.cost = Resource(self.cost.mineral, self.cost.gas)
        new_card.hp = self.hp
        new_card.attack = self.attack
        new_card.name = self.name
        return new_card

class PieceBase(abc.ABC):
    NAME = "PieceBase"
    COST = Resource(0, 0)
    HP   = 50
    ATTACK = 0

    # 生成所有子类时，都注册到这里
    piece_config:dict[str, _PieceConfig] = {}
    registry:dict[str, type["PieceBase"]] = {}

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        if cls.piece_config == {}:
            from ..utils.json import load_json
            cls.piece_config:dict[str, _PieceConfig] = load_json(r"src/service/config/piece.json")

        if cls.NAME in cls.registry:
            raise ValueError(f"Duplicate piece name: {cls.NAME}")
        elif cls.NAME in ["PieceBase", "UnitPiece", "BuildingPiece"]:
            pass
        else:
            cls.registry[cls.NAME] = cls
            config = cls.piece_config.get(cls.NAME, {})
            cls.COST = Resource(**config.get("cost", {"mineral":0, "gas":0}))
            cls.HP   = config.get("hp", 50)
            cls.ATTACK = config.get("attack", 0)

    def __init__(self, board):
        from .chessborad_base import ChessBoardBase
        self.board:ChessBoardBase = board
        self.position:np.ndarray = np.array([-1, -1])  # 初始位置无效
        
        self.hp     = self.HP
        self.attack = self.ATTACK
        self.buff   = {}

        self.movement_tree:MovementNode = MovementNode.root_node()

    def _set_hp(self, hp:int):
        self.hp = max(0, hp)

    def _set_attack(self, attack:int):
        self.attack = max(0, attack)

    @property
    def on_board(self):
        return  self.position[0] >= 0 and self.position[0] < self.board.size[0] and \
                self.position[1] >= 0 and self.position[1] < self.board.size[1]

    def operate_piece(self, target_piece, node):
        pass

    def request(self) -> list[MovePath]:
        """请求移动到新位置，由棋盘判断是否可以移动"""
        board = self.board
        action_list:list[PieceInteraction] = []
        for node, from_direction, rel_position in self.movement_tree.traverse():
            # position 是 目标地点（相对位置）
            # direction_from 是 从哪个方向过来的
            abs_position = self.position + rel_position
            abs_from_position = abs_position - StepDirection.get_direction(from_direction)
            
            edge = board.get_edge(abs_from_position, from_direction) # 路径
            edge.operate(self, node)
            
            location:Location = board.get_location(abs_position) # 目标地点
            
            # 地形
            topography = location.topography
            topography.operate(self, node)

            # 棋子
            targetpiece = location.piece
            action:PieceInteraction = self.operate_piece(targetpiece, node)

            if action is not None:
                action_list.append(action)

class UnitPiece(PieceBase):
    NAME = "UnitPiece"
    pass

class BuildingPiece(PieceBase):
    NAME = "BuildingPiece"
    pass

class BlacksmithShop(BuildingPiece):
    NAME = "BlacksmithShop" # 铁匠铺
    def __init__(self, board):
        super().__init__(board)

class Stable(BuildingPiece):
    NAME = "Stable" # 马厩
    def __init__(self, board):
        super().__init__(board)

class Mine(BuildingPiece):
    NAME = "Mine" # 矿场
    def __init__(self, board):
        super().__init__(board)

class Barracks(BuildingPiece):
    NAME = "Barracks" # 兵营
    def __init__(self, board):
        super().__init__(board)

class ChevalDeFrise(BuildingPiece):
    NAME = "ChevalDeFrise" # 拒马
    def __init__(self, board):
        super().__init__(board)

class TripDirectionSoldier(UnitPiece):
    NAME = "TripDirectionSoldier" # 三向兵
    def __init__(self, board):
        super().__init__(board)
    
    def create_motion_tree(self):
        self.movement_tree.add_move("UP")
        self.movement_tree.add_move("LEFT")
        self.movement_tree.add_move("RIGHT")

    def operate_piece(self, target_piece:PieceBase, node:MovementNode):
        if target_piece is not None:
            return PieceInteraction(self, target_piece, self.position + node.position, "attack")
        else:
            return PieceInteraction(self, None, self.position + node.position, "move")

class QuatDirectionSoldier(TripDirectionSoldier):
    NAME = "QuatDirectionSoldier" # 四向兵
    def create_motion_tree(self):
        super().create_motion_tree()
        self.movement_tree.add_move("DOWN")

class Guard(UnitPiece):
    NAME = "Guard" # 卫兵
    def create_motion_tree(self):
        self.movement_tree.add_move("UP")
        self.movement_tree.add_move("LEFT")
        self.movement_tree.add_move("RIGHT")
        self.movement_tree.add_move("DOWN")
        self.movement_tree.add_move("LEFT_UP")
        self.movement_tree.add_move("RIGHT_UP")
        self.movement_tree.add_move("LEFT_DOWN")
        self.movement_tree.add_move("RIGHT_DOWN")

    def operate_piece(self, target_piece:PieceBase, node:MovementNode):
        if target_piece is not None:
            return PieceInteraction(self, target_piece, self.position + node.position, "attack")
        else:
            return PieceInteraction(self, None, self.position + node.position, "move")

class Knight(UnitPiece):
    NAME = "Knight" # 马
    def create_motion_tree(self):
        self.up_node    = self.movement_tree.add_move("UP")
        self.down_node  = self.movement_tree.add_move("DOWN")
        self.left_node  = self.movement_tree.add_move("LEFT")
        self.right_node = self.movement_tree.add_move("RIGHT")

        self.up_node.add_move("LEFT_UP")
        self.up_node.add_move("RIGHT_UP")
        self.down_node.add_move("LEFT_DOWN")
        self.down_node.add_move("RIGHT_DOWN")
        self.left_node.add_move("LEFT_UP")
        self.left_node.add_move("LEFT_DOWN")
        self.right_node.add_move("RIGHT_UP")
        self.right_node.add_move("RIGHT_DOWN")

    def operate_piece(self, target_piece:PieceBase, node:MovementNode):
        if node in [self.up_node, self.down_node, self.left_node, self.right_node]:
            # 直线方向
            if target_piece is not None:
                node.set_skip()  # 绊马脚，直线方向有棋子，不能再走了
        else:
            # 已到终点
            if target_piece is not None:
                return PieceInteraction(self, target_piece, self.position + node.position, "attack")
            else:
                return PieceInteraction(self, None, self.position + node.position, "move")
            
