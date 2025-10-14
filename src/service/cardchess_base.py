import numpy as np
from typing import TypedDict, Literal, Optional, Callable, Union, Generic, TypeVar, Self, Type, cast
from .resource import Resource

from .tech import TechNode
from ..utils.json import load_json
from ..utils.my_ordered_dict import MyOrderedDict

import numpy as np
import copy

from typing import Optional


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

    DIRECTION_LIST_TYPE = Literal["UP", "DOWN", "LEFT", "RIGHT", "LEFT_UP", "RIGHT_UP", "LEFT_DOWN", "RIGHT_DOWN"]
    DIRECTION_LIST:list[DIRECTION_LIST_TYPE] = ["UP", "DOWN", "LEFT", "RIGHT", "LEFT_UP", "RIGHT_UP", "LEFT_DOWN", "RIGHT_DOWN"]

    @staticmethod
    def get_direction(idx:DIRECTION_LIST_TYPE | int):
        if isinstance(idx, str):
            idx = ["UP", "DOWN", "LEFT", "RIGHT",
                   "LEFT_UP", "RIGHT_UP", "LEFT_DOWN", "RIGHT_DOWN"].index(idx)
        return [StepDirection.UP, StepDirection.DOWN, StepDirection.LEFT, StepDirection.RIGHT,
                StepDirection.LEFT_UP, StepDirection.RIGHT_UP, StepDirection.LEFT_DOWN, StepDirection.RIGHT_DOWN][idx]


TOPO_TYPE  = TypeVar("TOPO_TYPE", bound="TopographyBase")
PIECE_TYPE = TypeVar("PIECE_TYPE", bound="PieceBase")
BOARD_TYPE = TypeVar("BOARD_TYPE", bound="ChessBoardBase")
BUFF_TYPE = TypeVar("BUFF_TYPE", bound="BuffBase")
CAMP_TYPE = TypeVar("CAMP_TYPE", bound="CampBase")

_CardChessObjectTYPE = TypeVar("_CardChessObjectTYPE", bound="CardChessObject")

T = TypeVar("T", bound="CardChessObject")   # 绑定到基类

class CardChessObject():
    instances_by_class:dict[type, dict[str, "CardChessObject"]] = {}
    instances_by_class_count:dict[type, int] = {}

    NAME = "CardChessObject"
    # 生成所有子类时，都注册到这里
    registry:dict[str, type["CardChessObject"]] = {}

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)

        if not hasattr(cls, "NAME"):
            cls.NAME = cls.__name__
        if cls.NAME in cls.registry:
            if issubclass(cls, cls.registry[cls.NAME]):
                # 是子类，但未指定名称，自动沿用了父类的名称，强制改为类名
                cls.NAME = cls.__name__
            else:
                raise ValueError(f"Duplicate piece name: {cls.NAME}")
        elif cls.NAME in ["PieceBase", "UnitPiece", "BuildingPiece"]:
            pass
        else:
            cls.registry[cls.NAME] = cls

    @staticmethod
    def _name_to_int(name:str) -> int:
        import re
        num = int(re.sub(r"\D", "", name))  # 删除所有非数字
        return num

    def __new__(cls, *args, obj_id_name:Optional[str]=None, **kwargs) -> Self:
        instance = super(CardChessObject, cls).__new__(cls)
        if cls not in cls.instances_by_class:
            cls.instances_by_class[cls] = {}
            cls.instances_by_class_count[cls] = 0

        if obj_id_name is None or obj_id_name == "":
            # obj_id_name = f"{cls.__name__}_{cls.instances_by_class_count[cls]}"
            num = max([0] + [CardChessObject._name_to_int(name) for name in cls.instances_by_class[cls].keys()]) + 1
            obj_id_name = f"{cls.__name__}_{num}"
            if issubclass(cls, PieceBase):
                obj_id_name = f"Piece_{obj_id_name}"
            elif issubclass(cls, Card):
                obj_id_name = f"Card_{obj_id_name}"
            elif issubclass(cls, ChessBoardBase):
                obj_id_name = f"Board_{obj_id_name}"
            elif issubclass(cls, Location):
                obj_id_name = f"Location_{obj_id_name}"
            elif issubclass(cls, TopographyBase):
                obj_id_name = f"Topography_{obj_id_name}"
            elif issubclass(cls, DirectionalEdge):
                obj_id_name = f"Edge_{obj_id_name}"
        cls.instances_by_class[cls][obj_id_name] = instance
        cls.instances_by_class_count[cls] += 1
        instance.obj_id_name = obj_id_name
        return instance
    
    def __init__(self, obj_id_name:Optional[str]=None) -> None:
        self.obj_id_name:str = "" if not hasattr(self, "obj_id_name") else self.obj_id_name

    def __repr__(self) -> str:
        return f"{self.obj_id_name}"
    
    @classmethod
    def get_same_type_instance(cls:Type[_CardChessObjectTYPE], obj_id_name:str) -> _CardChessObjectTYPE:
        return cls.get_instance_by_type(cls, obj_id_name)

    @staticmethod
    def get_instance_by_type(obj_cls:Type[_CardChessObjectTYPE], obj_id_name:str) -> _CardChessObjectTYPE:
        for key in CardChessObject.instances_by_class:
            if issubclass(key, obj_cls):
                obj = CardChessObject.instances_by_class[key].get(obj_id_name, None)
                if obj is not None:
                    return cast(_CardChessObjectTYPE, obj)
        else:
            raise ValueError(f"Instance of type {obj_cls.__name__} with name {obj_id_name} not found")

    @classmethod
    def get_type_by_name(cls, class_name:str) -> Type[Self]:
        class_type = CardChessObject.registry.get(class_name, None)
        if class_type is None:
            return cls
        return cast(Type[Self], class_type)

    def to_dict(self) -> dict:
        return {"CLASSNAME": self.NAME,
                "obj_id_name": self.obj_id_name}

    @classmethod
    def from_dict(cls, data:dict, cover = True) -> Self:
        obj_id_name = data.get("obj_id_name", None)
        CLASSNAME:str = data.get("CLASSNAME", "CardChessObject")

        class_type = cls.registry.get(CLASSNAME, cls)
        assert issubclass(class_type, cls), f"Cannot create instance of type {CLASSNAME} as {cls.__name__}"
        if cover:
            instance = class_type.__new__(class_type, obj_id_name=obj_id_name)
        else:
            instance = class_type.__new__(class_type)
        return instance

    def __copy__(self:Self) -> Self:
        # 浅拷贝
        return self.from_dict(self.to_dict(), cover=False)

    def copy(self:Self) -> Self:
        return self.__copy__()

class DirectionalEdge(CardChessObject):
    NAME = "DirectionalEdge"
    def __init__(self, start:Union[str, "Location"], end:Union[str, "Location"], obj_id_name:Optional[str]=None):
        super().__init__(obj_id_name = obj_id_name)
        self._start = start
        self._end = end

    @property
    def start(self) -> "Location":
        if isinstance(self._start, str):
            self._start = self.get_instance_by_type(Location, self._start)
        return self._start

    @property
    def end(self) -> "Location":
        if isinstance(self._end, str):
            self._end = self.get_instance_by_type(Location, self._end)
        return self._end

    @start.setter
    def start(self, value:Union[str, "Location"]):
        self._start = value

    @end.setter
    def end(self, value:Union[str, "Location"]):
        self._end = value

    def operate(self, piece:"PieceBase", node:"MovementNode"):
        pass

    def __repr__(self):
        return f"Edge({self.start.position} -> {self.end.position})"
    
    def to_dict(self) -> dict:
        return super().to_dict() | {
            "start": self.start.obj_id_name,
            "end": self.end.obj_id_name
        }
    
    @classmethod
    def from_dict(cls, data:dict, cover = True) -> Self:
        instance = super().from_dict(data, cover=cover)
        start_name = data.get("start", "")
        end_name = data.get("end", "")
        instance.__class__.__init__(instance, start_name, end_name)
        return instance

class TopographyBase(CardChessObject):
    NAME = "TopographyBase"
    def __init__(self, obj_id_name:Optional[str]=None):
        super().__init__(obj_id_name = obj_id_name)

    def operate(self, piece:"PieceBase", node:"MovementNode"):
        pass    

class Location(CardChessObject):
    NAME = "Location"
    def __init__(self, position:np.ndarray, 
                 topography:TopographyBase, 
                 piece:Optional["PieceBase"]=None, 
                 edges:Optional[dict[StepDirection.DIRECTION_LIST_TYPE, DirectionalEdge]]=None, 
                 obj_id_name:Optional[str]=None):
        super().__init__(obj_id_name = obj_id_name)
        self.position = position
        self.topography = topography
        self.piece = piece

        self.edges:dict[StepDirection.DIRECTION_LIST_TYPE, DirectionalEdge] = {}
        if edges is None:
            pass
        else:
            assert isinstance(edges, dict)
            for k, v in edges.items():
                assert isinstance(k, str) and k in StepDirection.DIRECTION_LIST
                assert isinstance(v, DirectionalEdge), f"Invalid edge value: {v}"
                self.edges[k] = v

    def __repr__(self) -> str:
        return f"Location({self.position}, piece={self.piece.__class__.__name__ if self.piece else 'None'}, topo={self.topography.__class__.__name__})"

    def to_dict(self) -> dict:
        return super().to_dict() | {
            "loc_name": self.obj_id_name,
            "position": self.position.tolist(),
            "topography": self.topography.to_dict(),
            "piece": self.piece.to_dict() if self.piece else None,
            "edges": {k: v.to_dict() for k, v in self.edges.items()}
        }
    
    @classmethod
    def from_dict(cls, data:dict, cover = True) -> Self:
        instance:Location = super().from_dict(data, cover=cover)

        position = np.array(data.get("position", [-1, -1]))

        topography = TopographyBase.from_dict(data.get("topography", {}), cover=cover)

        piece_data = data.get("piece", None)
        piece = PieceBase.from_dict(piece_data, cover=cover) if piece_data else None

        edges_data:dict[StepDirection.DIRECTION_LIST_TYPE, dict] = data.get("edges", {})
        edges:dict[StepDirection.DIRECTION_LIST_TYPE, DirectionalEdge] = {k: DirectionalEdge.from_dict(v, cover=cover) for k, v in edges_data.items()}

        instance.__class__.__init__(instance, position, topography, piece, edges)

        return instance

class MovementType():
    MOVE = 0
    ATTACK = 1
    OPERATE = 2

    MOTIONTYPE = Literal[0, 1, 2]

    # @staticmethod   
    # def is_move(motion_type:MOTIONTYPE|int) -> bool:
    #     if isinstance(motion_type, str):
    #         motion_type = ["MOVE", "ATTACK", "OPERATE"].index(motion_type)
    #     return motion_type == MovementType.MOVE
    
    # @staticmethod
    # def is_attack(motion_type:MOTIONTYPE|int) -> bool:
    #     if isinstance(motion_type, str):
    #         motion_type = ["MOVE", "ATTACK", "OPERATE"].index(motion_type)
    #     return motion_type == MovementType.ATTACK
    
    # @staticmethod
    # def is_operate(motion_type:MOTIONTYPE|int) -> bool:
    #     if isinstance(motion_type, str):
    #         motion_type = ["MOVE", "ATTACK", "OPERATE"].index(motion_type)
    #     return motion_type == MovementType.OPERATE

class MovementNode():
    def __init__(self, last_node:Optional["MovementNode"], 
                 last_direction:Optional[StepDirection.DIRECTION_LIST_TYPE], 
                 position:np.ndarray, *, next_node:Optional[dict[StepDirection.DIRECTION_LIST_TYPE, "MovementNode"]]=None):
        self.last_move:Optional[MovementNode] = last_node
        self.last_direction:Optional[StepDirection.DIRECTION_LIST_TYPE] = last_direction
        self.position = position

        if next_node is None:
            self.next_node = {}
        else:
            assert isinstance(next_node, dict)
            self.next_node = next_node

        self._branch_id = -1 # 分支编号
        self.mid_node = False # 中间点，非终点

        self._skip = False # 实现剪枝

    @property
    def last_direction_vector(self) -> Optional[np.ndarray]:
        if self.last_direction is not None:
            return StepDirection.get_direction(self.last_direction)
        return None

    def add_move(self, direction:StepDirection.DIRECTION_LIST_TYPE, node:Optional["MovementNode"]=None) -> "MovementNode":
        if direction in self.next_node:
            return self.next_node[direction]
        if node is None:
            new_node = MovementNode(self, direction, self.position + StepDirection.get_direction(direction))
        else:
            new_node = node
        new_node.set_branch_id(self._branch_id)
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

    def clear_all_state(self):
        self._skip = False
        for node in self.next_node.values():
            node.clear_all_state()

    def set_skip(self):
        self._skip = True
        for node in self.next_node.values():
            node.set_skip()

    def set_branch_id(self, branch_id:int):
        self._branch_id = branch_id
        for node in self.next_node.values():
            node.set_branch_id(branch_id)
    
    def get_branch_id(self) -> int:
        return self._branch_id

    @classmethod
    def root_node(cls):
        return cls(None, None, np.array([0, 0]), next_node={})


class PieceInteraction():
    RESULT_MOVE     = 0
    RESULT_HURT_1   = 1 # 扣除生命值的 50% 以下
    RESULT_HURT_2   = 2 # 扣除生命值的 50% 以上
    RESULT_KILLED   = 4 # 被杀
    RESULT_GETIN    = 5 # 进入操作，后续再说
    RESULT_RECV     = 6 # 接收操作，后续再说

    RESULT = Literal[0, 1, 2, 4, 5, 6]

    def __init__(self, piece:"PieceBase", interaction_piece:"PieceBase", position:np.ndarray, interaction_callback:MovementType.MOTIONTYPE|Callable):
        self.piece = piece
        self.interaction_piece = interaction_piece
        self.position = position
        assert isinstance(interaction_callback, (int, Callable)), "interaction_callback must be int or Callable"
        if isinstance(interaction_callback, int):
            if interaction_callback == MovementType.OPERATE:
                raise ValueError("MovementType.OPERATE is not a valid interaction_callback, must be implemented in subclasses")
            self._interaction_callback = interaction_callback
        else:
            self._interaction_callback = interaction_callback  # 交互回调函数

    @property
    def interaction_callback(self) -> Callable[["PieceBase", Union["PieceBase", None], np.ndarray], tuple[RESULT, RESULT]]:
        if isinstance(self._interaction_callback, int):
            if self._interaction_callback == MovementType.MOVE:
                return self.move
            elif self._interaction_callback == MovementType.ATTACK:
                return self.attack
            else:
                raise ValueError("Invalid interaction_callback")
        else:
            return self._interaction_callback

    @staticmethod
    def move(piece:"PieceBase", interaction_piece:Union["PieceBase", None], position:np.ndarray):
        board = piece.get_board()
        assert board is not None, "Piece must be on a board to move"
        board.move_piece(piece, position)
        return (PieceInteraction.RESULT_MOVE, PieceInteraction.RESULT_MOVE)

    @staticmethod
    def attack(piece:"PieceBase", interaction_piece:Union["PieceBase", None], position:np.ndarray):
        board = piece.get_board()
        assert board is not None, "Piece must be on a board to move"
        assert interaction_piece is not None, "攻击目标不能为空"
    
        piece_pair = [piece, interaction_piece]
        assert any([p.attack > 0 for p in piece_pair]), "At least one piece must have attack power to attack"
        idx = 0
        pieces_original_hp = [p.hp for p in piece_pair]
        while True:
            attacker = piece_pair[idx % 2]
            defender = piece_pair[(idx + 1) % 2]
            if attacker.attack <= 0:
                continue
                # assert False, f"Piece {attacker} has no attack power, cannot attack"
            if attacker is None or defender is None:
                break
            defender.be_attacked(attacker)
            if not defender.alive:
                break
            idx += 1
        pieces_result_hp = [p.hp for p in piece_pair]
        hurt_level = []
        for i in range(2):
            hp_loss = pieces_original_hp[i] - pieces_result_hp[i]
            hp_loss_ratio = hp_loss / pieces_original_hp[i] if pieces_original_hp[i] > 0 else 1.0
            if hp_loss_ratio == 0.0:
                hurt_level.append(PieceInteraction.RESULT_MOVE)
            elif hp_loss_ratio < 0.49:
                hurt_level.append(PieceInteraction.RESULT_HURT_1)
            elif hp_loss_ratio > 0.49 and hp_loss_ratio < 1.0:
                hurt_level.append(PieceInteraction.RESULT_HURT_2)
            else:
                hurt_level.append(PieceInteraction.RESULT_KILLED)

        if piece.alive and not interaction_piece.alive:
            board.remove_piece(interaction_piece)
            board.move_piece(piece, position)
            return (PieceInteraction.RESULT_HURT_1, PieceInteraction.RESULT_KILLED)
        elif not piece.alive and interaction_piece.alive:
            board.remove_piece(piece)
        elif not piece.alive and not interaction_piece.alive:
            # 都死亡
            board.remove_piece(piece)
            board.remove_piece(interaction_piece)
        else:
            raise ValueError("Both pieces are still alive after attack, something went wrong")
        
        return tuple(hurt_level)

    def excute(self) -> tuple[RESULT, RESULT]:
        result = self.interaction_callback(self.piece, self.interaction_piece, self.position)
        # self.piece._interaction_list.clear()  # 清空缓存
        return result

class _PieceConfig(TypedDict):
    cost: dict
    hp: int
    attack: int

class PieceConfig(TypedDict):
    cost: Resource
    hp: int
    attack: int

class Card(CardChessObject):
    # 修改逻辑，card对应的所有属性全部固定，然后建立一个bufflist，
    # 将所有buff按顺序排列好，通过一个gate来控制是否激活。（层数？）
    NAME = "Card"
    def __init__(self, 
                 piece_type:type["PieceBase"], 
                 camp:Optional[Union["CampBase", str]] = None, 
                 obj_id_name:Optional[str]=None):
        super().__init__(obj_id_name = obj_id_name)
        self.piece_type:type[PieceBase] = piece_type  # 卡牌对应的棋子类型

        self.piece_config:PieceConfig = piece_type.get_config()

        self.piece_name:str       = piece_type.NAME

        self.set_camp(camp)
        # self._interaction_list:list[PieceInteraction] = []  # 交互列表，计算后缓存

    @property
    def cost(self) -> Resource:
        return self.piece_config["cost"]

    @property
    def hp(self) -> int:
        return self.piece_config["hp"]

    @property
    def attack(self) -> int:
        return self.piece_config["attack"]

    def get_camp(self):
        if self._camp_name is None:
            return None
        assert isinstance(self._camp_name, str)
        return self.get_instance_by_type(CampBase, self._camp_name)
    
    def set_camp(self, camp:Optional[Union["CampBase", str]]):
        if camp is not None:
            if isinstance(camp, CampBase):
                camp_name = camp.obj_id_name
            elif isinstance(camp, str):
                camp_name = camp
            else:
                raise ValueError("camp must be a CampBase instance or str or None")
        else:
            camp_name = None
        self._camp_name:Optional[str] = camp_name

    @property
    def camp_index(self) -> int:
        camp = self.get_camp()
        if camp is not None:
            return camp.camp_index
        return -1
    
    @property
    def is_first_mover(self) -> bool:
        from .battle import Battle
        return self.camp_index == Battle.CAMP_INDEX_FIRST_MOVER

    def create_piece(self, board) -> "PieceBase":
        camp = self.get_camp()
        assert camp is not None, "Cannot create piece from card without camp"
        return self.piece_type(camp, self.piece_config)
    
    def to_dict(self) -> dict:
        camp = self.get_camp()
        return super().to_dict() | {
            "piece_type": self.piece_type.NAME,
            "piece_config": {
                "cost": self.cost.to_dict(),
                "hp": self.hp,
                "attack": self.attack
            },
            "piece_name": self.piece_name,
            "camp": camp.obj_id_name if camp else None
        }
    
    @classmethod
    def from_dict(cls, data:dict, cover = True) -> Self:
        card:Card = super().from_dict(data, cover=cover)

        piece_type_name = data.get("piece_type", "PieceBase")
        piece_type:type[PieceBase] = PieceBase.get_type_by_name(piece_type_name)
        
        camp = data.get("camp", None)

        Card.__init__(card, piece_type, camp)

        piece_config_dict = data.get("piece_config", {})
        card.piece_config = {
            "cost": Resource.from_dict(piece_config_dict.get("cost", {})),
            "hp": piece_config_dict.get("hp", 50),
            "attack": piece_config_dict.get("attack", 0)
        }
        card.piece_name = data.get("piece_name", piece_type_name)

        return card

class BuffBase(CardChessObject):
    NAME = "BuffBase"
    def __init__(self, duration:int, config:Optional[dict] = None, obj_id_name:Optional[str]=None):
        super().__init__(obj_id_name=obj_id_name)
        self.duration = duration  # 持续时间，单位回合
        self.config = config if config is not None else {}

    def effect(self, piece:"PieceBase"):
        pass

    def apply(self, piece:"PieceBase"):
        self.effect(piece)
        self.duration -= 1  # 每次应用后持续时间减少1

    def is_expired(self) -> bool:
        return self.duration <= 0
 
    def to_dict(self) -> dict:
        return super().to_dict() | {
            "duration": self.duration,
            "config": self.config
        }
    
    @classmethod
    def from_dict(cls, data:dict, cover = True) -> Self:
        instance = super().from_dict(data, cover=cover)

        duration = data.get("duration", 0)
        config = data.get("config", {})
        instance.__class__.__init__(instance, duration, config)
        return instance

class SkillBase(CardChessObject):
    def __init__(self, piece: "PieceBase", obj_id_name: str | None = None) -> None:
        super().__init__(obj_id_name)
        self.piece = piece
        
        self._cooldown = 0  # 冷却时间，单位回合
        self._current_cooldown = 0  # 当前冷却时间
        
        self.create_motion_tree()
    
    @property
    def ready(self) -> bool:
        return self._current_cooldown == 0
    
    def cooldown(self):
        if self._current_cooldown > 0:
            self._current_cooldown -= 1
            
    def create_motion_tree(self):
        self.movement_tree:MovementNode = MovementNode.root_node()
        
    def operate_piece(self, target_piece, node):
        raise NotImplementedError("This method should be implemented in subclasses")

class SkillSlot():
    def __init__(self, lengths = 3):
        self._skill_slot:list[Optional[SkillBase]] = [None] * lengths  # 技能槽，存储技能名称
        self._skill_slot_locked = [True] * lengths  # 技能槽锁定状态

    def get_skill(self, index:int) -> Optional[SkillBase]:
        if 0 <= index < len(self._skill_slot):
            return self._skill_slot[index]
        else:
            raise IndexError("Skill slot index out of range")
        
    def set_skill(self, index:int, skill_name:SkillBase):
        if 0 <= index < len(self._skill_slot):
            if not self._skill_slot_locked[index]:
                self._skill_slot[index] = skill_name
            else:
                raise ValueError("Skill slot is locked")
        else:
            raise IndexError("Skill slot index out of range")
        
class PieceBase(CardChessObject):
    NAME = "PieceBase"

    # 生成所有子类时，都注册到这里
    piece_config:dict[str, _PieceConfig] = {}

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        if cls.piece_config == {}:
            from ..utils.json import load_json
            cls.piece_config:dict[str, _PieceConfig] = load_json(r"src/service/config/piece.json")

    @classmethod
    def get_config(cls) -> PieceConfig:
        config = cls.piece_config.get(cls.NAME, {})
        cost = Resource(**config.get("cost", {"mineral":0, "gas":0}))
        hp   = config.get("hp", 50)
        attack = config.get("attack", 0)

        return {
            "cost": cost,
            "hp": hp,
            "attack": attack
        }

    _skill_dict:dict[str, type[SkillBase]] = {}

    @classmethod
    def skill_decorator(cls:type["PieceBase"], name):
        """
        将技能类注册到棋子的技能字典中
        """
        def wrapper(skill_cls: type[SkillBase], *args, **kwargs):
            # 在这里可以添加技能触发前的逻辑
            cls._skill_dict[name] = skill_cls
            # 在这里可以添加技能触发后的逻辑
            return skill_cls
        return wrapper

    def __init__(self, camp:Union[str, "CampBase"], piece_config:PieceConfig, obj_id_name:Optional[str]=None):
        super().__init__(obj_id_name = obj_id_name)
        self.set_camp(camp)
        self.position:np.ndarray = np.array([-1, -1])  # 初始位置无效

        self.hp     = piece_config["hp"]
        self.attack = piece_config["attack"]
        self.buff:list[BuffBase]   = []

        self._skill_slot_list:SkillSlot = SkillSlot(3)  # 技能槽，存储技能名称

        self.create_motion_tree()

        # self._interaction_list:list[PieceInteraction] = []  # 交互列表，计算后缓存

    def add_skill(self, skill_name:str, slot_index:int):
        skill_type = self._skill_dict.get(skill_name, None)
        if skill_type is None:
            raise ValueError(f"Skill {skill_name} not found in skill dictionary")
        else:
            # 实例化
            skill_instance = skill_type(self)
            self._skill_slot_list.set_skill(slot_index, skill_name)
        

    def get_camp(self):
        if self._camp_name is None:
            return None
        assert isinstance(self._camp_name, str)
        return self.get_instance_by_type(CampBase, self._camp_name)
    
    def set_camp(self, camp:Optional[Union["CampBase", str]]):
        if camp is not None:
            if isinstance(camp, CampBase):
                camp_name = camp.obj_id_name
            elif isinstance(camp, str):
                camp_name = camp
            else:
                raise ValueError("camp must be a CampBase instance or str or None")
        else:
            camp_name = None
        self._camp_name:Optional[str] = camp_name

    @property
    def camp_index(self) -> int:
        camp = self.get_camp()
        if camp is not None:
            return camp.camp_index
        return -1
    
    @property
    def is_first_mover(self) -> bool:
        from .battle import Battle
        return self.camp_index == Battle.CAMP_INDEX_FIRST_MOVER

    def create_motion_tree(self):
        self.movement_tree:MovementNode = MovementNode.root_node()

    # def clear_interaction_list(self):
    #     self._interaction_list.clear()

    @property
    def alive(self) -> bool:
        return self.hp > 0

    def be_attacked(self, attacker:"PieceBase"):
        self._set_hp(self.hp - attacker.attack)

    def _set_hp(self, hp:int):
        self.hp = max(0, hp)

    def _set_attack(self, attack:int):
        self.attack = max(0, attack)

    def get_board(self) -> Optional["ChessBoardBase"]:
        camp = self.get_camp()
        if camp is None:
            return None
        return camp.board
    
    def set_position(self, position:np.ndarray|tuple[int, int]):
        self.position = np.array(position)

    def get_position(self) -> np.ndarray:
        return self.position

    def operate_piece(self, target_piece, node):
        raise NotImplementedError("This method should be implemented in subclasses")

    def clear_all_state(self):
        self.movement_tree.clear_all_state()

    def set_skill(self, skill_slot_index, skill_name:str):
        if skill_name in self._skill_dict:
            self._skill_slot_list[skill_slot_index] = skill_name
        else:
            raise ValueError(f"Skill {skill_name} not found in skill dictionary")
        
    def get_skill(self, skill_slot_index) -> Optional[Callable]:
        skill_name = self._skill_slot_list[skill_slot_index]
        if skill_name is not None:
            return self._skill_dict.get(skill_name, None)
        return None

    def request(self) -> list[PieceInteraction]:
        """请求移动到新位置，由棋盘判断是否可以移动"""
        board = self.get_board()
        assert board is not None, "Piece is not on any board"
        action_list:list[PieceInteraction] = []
        self.clear_all_state()
        for node, from_direction, rel_position in self.movement_tree.traverse():
            if node == self.movement_tree:
                continue  # 跳过根节点
            # position 是 目标地点（相对位置）
            # direction_from 是 从哪个方向过来的
            abs_position = self.position + rel_position
            
            if from_direction is not None:
                abs_from_position = abs_position - StepDirection.get_direction(from_direction)
                edge = board.get_edge(abs_from_position, from_direction) # 路径
                if edge is None:
                    # 没有这条边，说明不能走
                    node.set_skip()
                    continue
                else:
                    edge.operate(self, node)
            
            location:Location = board.get_location(abs_position) # 目标地点
            
            # 地形
            topography = location.topography
            topography.operate(self, node)

            # 棋子
            targetpiece = location.piece
            action:PieceInteraction|None = self.operate_piece(targetpiece, node)

            if action is not None:
                action_list.append(action)
        return action_list

    def to_dict(self) -> dict:
        camp = self.get_camp()
        return super().to_dict() | {
            "type": self.NAME,
            "camp": camp.obj_id_name if camp else None,
            "position": self.position.tolist(),
            "hp": self.hp,
            "attack": self.attack,
            "buff": [buff.to_dict() for buff in self.buff]
        }
    
    @classmethod
    def from_dict(cls, data:dict, cover = True) -> Self:
        piece:PieceBase = super().from_dict(data, cover=cover)

        assert "camp" in data, "Camp information missing in piece data"
        camp:str = data["camp"]
        assert isinstance(camp, str), "Camp must be a string"
        piece_config:PieceConfig = {
            "cost": Resource(),
            "hp": data.get("hp", 10),
            "attack": data.get("attack", 0)
        }
        piece.__class__.__init__(piece, camp, piece_config)

        piece.position = np.array(data.get("position", [-1, -1]))
        piece.buff = [BuffBase.from_dict(buff_data, cover=cover) for buff_data in data.get("buff", [])]
        return piece

class PlainTopography(TopographyBase):
    def operate(self, piece, node):
        pass

class ChessBoardBase(CardChessObject):
    def __init__(self, size:tuple[int, int], location_list:Optional[list[Location]] = None, obj_id_name:Optional[str]=None):
        super().__init__(obj_id_name)
        self.size = size # (列, 行) = (width, height)
        if location_list is not None:
            self.location_list = location_list
        else:
            self.create_topology()

        self._selected_location:Optional[Location] = None

    @property
    def selected_location(self) -> Optional[Location] | None:
        return self._selected_location

    @property
    def selected_piece(self) -> Optional[PieceBase] | None:
        if self._selected_location is not None:
            return self._selected_location.piece
        return None

    def ind2xy(self, index:int) -> np.ndarray:
        """将线性索引转换为二维坐标"""
        if 0 <= index < self.size[0] * self.size[1]:
            x = index // self.size[1]
            y = index % self.size[1]
            return np.array([x, y])
        else:
            raise ValueError("Index out of bounds")
        
    def xy2ind(self, position:np.ndarray) -> int:
        """将二维坐标转换为线性索引"""
        if 0 <= position[0] < self.size[0] and 0 <= position[1] < self.size[1]:
            return position[0] * self.size[1] + position[1]
        else:
            raise ValueError("Position out of bounds")

    def create_topology(self):
        """创建棋盘的地点和边"""
        ### 按size创建地点
        self.location_list = tuple([Location(position=np.array([x, y]), topography=PlainTopography(), piece=None) 
                              for x in range(self.size[0]) for y in range(self.size[1])])
        ### 创建所有边
        for loc in self.location_list:
            position = loc.position
            directions:list[StepDirection.DIRECTION_LIST_TYPE] = ["UP", "DOWN", "LEFT", "RIGHT", "LEFT_UP", "RIGHT_UP", "LEFT_DOWN", "RIGHT_DOWN"]
            to_remove = []
            if position[0] == 0: # 第 0 列
                to_remove.extend(["RIGHT", "RIGHT_DOWN", "RIGHT_UP"])
            if position[0] == self.size[0] - 1:
                to_remove.extend(["LEFT", "LEFT_DOWN", "LEFT_UP"])
            if position[1] == 0: # 第 0 行
                to_remove.extend(["DOWN", "LEFT_DOWN", "RIGHT_DOWN"])
            if position[1] == self.size[1] - 1: # 最后一列
                to_remove.extend(["UP", "LEFT_UP", "RIGHT_UP"])

            directions = [d for d in directions if d not in to_remove]

            for direc in directions:
                edge = DirectionalEdge(start=loc, end=self.get_location(position + StepDirection.get_direction(direc)))
                loc.edges[direc] = edge

    def get_edge(self, abs_from_position: np.ndarray, from_direction: StepDirection.DIRECTION_LIST_TYPE) -> Optional[DirectionalEdge]:
        """根据起始位置和方向获取边对象"""
        if 0 <= abs_from_position[0] < self.size[0] and 0 <= abs_from_position[1] < self.size[1]:
            loc = self.get_location(abs_from_position)
            edge = loc.edges.get(from_direction, None)
            return edge
        return None

    def get_piece(self, obj_name:str) -> Optional[PieceBase]:
        for loc in self.location_list:
            if loc.piece is not None and loc.piece.obj_id_name == obj_name:
                return loc.piece

    def get_location(self, position:np.ndarray) -> Location:
        """根据位置获取地点对象"""
        return self.location_list[self.xy2ind(position)]

    def place_piece(self, piece:PieceBase, position:np.ndarray):
        """在指定位置放置棋子"""
        if 0 <= position[0] < self.size[0] and 0 <= position[1] < self.size[1]:
            loc = self.get_location(position)
            if loc.piece is not None:
                raise ValueError("Position already occupied")
            loc.piece = piece
            piece.position = position
        else:
            raise ValueError("Position out of bounds")

    def move_piece(self, piece:PieceBase, new_position:np.ndarray):
        """移动棋子到新位置"""
        assert piece.get_board() == self, "Piece does not belong to this board"
        if 0 <= new_position[0] < self.size[0] and 0 <= new_position[1] < self.size[1]:
            old_loc = self.get_location(piece.position)
            new_loc = self.get_location(new_position)

            if new_loc.piece is not None:
                return -1
            old_loc.piece = None
            new_loc.piece = piece
            piece.position = new_position

    def remove_piece(self, piece:PieceBase):
        """移除棋子"""
        assert piece.get_board() == self, "Piece does not belong to this board"
        loc = self.get_location(piece.position)
        if loc.piece == piece:
            loc.piece = None
            piece.position = np.array([-1, -1])

    def select_location(self, position:np.ndarray) -> Location:
        """选择位置"""
        loc = self.get_location(position)
        # piece = loc.piece
        # if piece is not None:
        #     piece.request()  # 请求移动，计算交互列表
        #     pass # 计算棋子交互列表
        self._selected_location = loc
        return loc

    def deselect_location(self):
        """取消选择位置"""
        self._selected_location = None

    def get_all_positions(self):
        """获取棋盘上所有位置"""
        return np.array([np.array(loc.position) for loc in self.location_list])
    
    def to_dict(self) -> dict:
        return super().to_dict() | {
            "size": self.size,
            "locations": [loc.to_dict() for loc in self.location_list]
        }
    
    @classmethod
    def from_dict(cls, data:dict, cover = True) -> Self:
        instance = super().from_dict(data, cover=cover)

        size = tuple(data.get("size", (8, 8)))
        locations_data = data.get("locations", [])
        location_list = [Location.from_dict(loc_data, cover=cover) for loc_data in locations_data]

        instance.__class__.__init__(instance, size=size, location_list=location_list)

        return instance

class ChessBoardTest(ChessBoardBase):
    def __init__(self, size:tuple[int, int]):
        super().__init__(size)


# 阵营类
class CampBase(CardChessObject):
    NAME = "BaseCamp"  # 阵营名称

    def __init__(self, obj_id_name:Optional[str]=None) -> None:
        super().__init__(obj_id_name)
        self.resource = Resource()  # 矿物资源

        self._techs = TechNode.from_dict(load_json(r"src/service/config/tech.json"))

        self._card_bank:MyOrderedDict[Card]  = MyOrderedDict({})  # 该阵营的卡牌库, 从牌库中抽牌加入手牌。
        self._card_in_buffer:MyOrderedDict[Card]  = MyOrderedDict({})  # 该阵营的卡牌缓冲区, 每回合抽取的卡牌放在这里，然后选择其中1张加入手牌
        self._card_in_hand:MyOrderedDict[Card]  = MyOrderedDict({})  # 该阵营拥有的卡牌列表
        self._card_configering:Optional[Card] = None  # 当前正在配置的卡牌
        self._piece_list:list[str] = []  # 该阵营拥有的棋子列表
        # 棋子死亡后回到牌库，这样就可以通过牌库来控制人口上限
        # 所有的单位、建筑（包括附属建筑）、法术、资源都通过手牌释放
        # 法术释放时不配置直接放置并生效
        # 资源卡使用后不再回到牌库
        

        self.take_in_card_callbacks = []  # 放入卡牌时的回调函数列表，函数签名为 func(card: Card)，其中的函数应该是实例方法，要在子类中实现并放在这里面
        self.take_out_card_callbacks = [] # 取出卡牌时的回调函数
        self.place_card_callbacks = []  # 放置棋子时的回调函数，函数签名为 func(piece: PieceBase, position: np.ndarray)

        # 阵营技能

        # 召唤师技能

        self._editor_mode = False  # 是否为编辑模式

        self._camp_index = -1  # 阵营索引，-1表示未分配

        self.board:Optional[ChessBoardBase] = None  # 关联的棋盘对象

    def update(self):
        # 回合开始时执行
        pass
        
    def tech_update(self):
        # 技术树更新时，修改卡牌和棋子的buff状态
        pass

    @property
    def camp_index(self) -> int:
        return self._camp_index
    
    @camp_index.setter
    def camp_index(self, index: int) -> None:
        if isinstance(index, int) and index >= 0:
            self._camp_index = index
        else:
            raise ValueError("Camp index must be a non-negative integer")

    def get_tech_node(self) -> TechNode:
        return self._techs

    @property
    def card_num(self) -> int:
        return len(self._card_in_hand)

    def _get_from_card_bank(self, idx:int) -> Optional[Card]:
        # 私有方法，从牌库中获取卡牌
        return self._card_bank.get(idx)
    
    def random_draw_from_card_bank(self) -> list[Card]:
        draw_num = 4
        draw_idx = np.random.choice(len(self._card_bank), size=min(draw_num, len(self._card_bank)), replace=False)
        draw_cards = [self._card_bank[idx] for idx in draw_idx]
        for card in draw_cards:
            self._card_bank.pop(card.obj_id_name)
            self._card_in_buffer.set(card.obj_id_name, card)
        return draw_cards
            
    def select_card_from_buffer(self, selected_idx:list[int]) -> list[Card]:
        select_num = 2
        assert select_num >= len(selected_idx), "Not enough cards in buffer to select"
        assert all(0 <= idx < len(self._card_in_buffer) for idx in selected_idx), "Selected index out of range"
        
        selected_cards = [self._card_in_buffer[idx] for idx in selected_idx]
        for card in selected_cards:
            self._card_in_buffer.pop(card.obj_id_name)
            self.take_in_card(card)  # 放入手牌

    def _get_card(self, idx:int|str) -> Optional[Card]:
        assert isinstance(idx, (int, str)), "Card index must be int or str"
        return self._card_in_hand.get(idx)

    def _get_piece(self, idx:int) -> Optional[PieceBase]:
        if not (0 <= idx < len(self._piece_list)):
            return None
        else:
            piece_name = self._piece_list[idx]
            assert isinstance(piece_name, str), "Piece must be a string"
            return self.get_instance_by_type(PieceBase, piece_name)

    def move_card(self, card_idx:int, new_position:int):
        """将卡牌从 card_idx 移动到 new_position"""
        self._card_in_hand.move(card_idx, new_position)

    def take_in_card(self, card: Card, position: int|None=None):
        for callback in self.take_in_card_callbacks:
            callback(card)
        card.set_camp(self)  # 设置所属阵营
        # 放入卡牌
        if position is None or position >= len(self._card_in_hand):
            self._card_in_hand.set(card.obj_id_name, card)
        else:
            self._card_in_hand.insert(position, card.obj_id_name, card)

    @property
    def is_configering(self) -> bool:
        return self._card_configering is not None

    def card_to_config(self, card: Card|int):
        if isinstance(card, int):
            card_idx = card
            _card = self._get_card(card_idx)
            assert _card is not None, "Card index out of range"
        else:
            _card = card
        
        # 判断与该卡牌绑定的科技是否解锁

        self._card_in_hand.pop(_card.obj_id_name)
        self._card_configering = _card  # 进入配置状态
    
    def cancel_config_card(self):
        if self.is_configering:
            self.take_in_card(self._card_configering)  # 放回手牌
            self._card_configering = None

    def find_card_index(self, card: Card) -> int:
        return self._card_in_hand._key_list.index(card.obj_id_name)

    def take_out_card(self, card: Card|int):
        if isinstance(card, int):
            card_idx = card
        else:
            card_idx = self.find_card_index(card)

        for callback in self.take_out_card_callbacks:
            callback(self._card_in_hand[card_idx])
        # 取出卡牌
        return self._card_in_hand.pop(card_idx)

    def remove_card(self, card: Card|int):
        # 移除卡牌
        if isinstance(card, int):
            self._card_in_hand.pop(card)
        else:
            card_idx = self.find_card_index(card)
            self._card_in_hand.pop(card_idx)

    def place_card(self, card: Card|int, position: np.ndarray) -> Optional[PieceBase]:
        # 修改，不是直接放置，而是放在棋盘上之后锁定手牌，进入配置状态
        
        assert self.board is not None, "Camp's board is not set"

        if isinstance(card, int):
            idx = card
            _card = self._get_card(idx)
            if _card is None:
                print("卡牌索引无效，无法放置")
                return None  # 卡牌索引无效
            else:
                card = _card

        if self.resource.can_afford(card.cost) is False:
            print("资源不足，无法放置")
            return None  # 资源不足，无法放置
        
        if self.board.get_location(position).piece is not None:
            print("该位置已有棋子，无法放置")
            return None  # 该位置已有棋子，无法放置
        
        self.take_out_card(card)  # 从卡牌列表中移除
        piece = card.create_piece(self.board)  # 传入棋盘对象
        piece.set_camp(self)  # 设置所属阵营

        self.resource.subtract(card.cost)  # 扣除资源

        for callback in self.place_card_callbacks:
            callback(piece)  # 传入一个新创建的棋子对象

        self.board.place_piece(piece, position)
        return piece
    
    def cancel_place_card(self, piece: PieceBase):
        # 从配置状态取消， 卡牌回到手牌
        pass
    
    def confirm_place_card(self, piece: PieceBase):
        # 确认放置，棋子正式加入战场
        if piece not in self._piece_list:
            self._piece_list.append(piece.obj_id_name)
        # 触发相关回调
        pass
    
    def get_piece_learnable_skill(self, piece: PieceBase):
        # 获取棋子可学习的技能列表
        pass
    
    def set_piece_skill(self, piece: PieceBase, skill_name: str, slot_index: int):
        # 设置棋子技能
        piece.add_skill(skill_name, slot_index)
        
    def piece_killed(self, piece: PieceBase):
        # 棋子被杀时调用
        if piece in self._piece_list:
            self._piece_list.remove(piece.obj_id_name)
            # 棋子死亡后以卡牌形式回到牌库
        # 触发相关回调
        pass

    def enable_editor_mode(self):
        self._editor_mode = True

    def disable_editor_mode(self):
        self._editor_mode = False

    def is_editor_mode(self) -> bool:
        return self._editor_mode
    
    def to_dict(self) -> dict:
        return super().to_dict() | {
            "resource": self.resource.to_dict(),
            "techs": self._techs.to_dict(),
            "piece_list": [piece for piece in self._piece_list],
            "card_list": [(card_name, card.to_dict()) for card_name, card in self._card_in_hand.items()],
        }
    
    @classmethod
    def from_dict(cls, data:dict, cover = True) -> Self:
        instance = super().from_dict(data, cover=cover)

        instance.__class__.__init__(instance)

        instance.resource = Resource.from_dict(data.get("resource", {}))

        techs = data.get("techs", {})
        instance._techs = TechNode.from_dict(techs)

        piece_list = data.get("piece_list", [])
        instance._piece_list = piece_list

        card_dicts = data.get("card_list", [])
        instance._card_in_hand = MyOrderedDict({card_name: Card.from_dict(card_data, cover=cover) for card_name, card_data in card_dicts})
        return instance