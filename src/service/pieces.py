from typing import Optional, cast
from .cardchess_base import PieceBase, MovementNode, PieceInteraction, MovementType, StepDirection

class StraightMovementNode(MovementNode):
    def generate_next(self):
        if self.last_direction in self.next_node:
            return  # 已经生成过了
        if self.last_direction is not None:
            self.add_move(self.last_direction)

class UnitPiece(PieceBase):
    NAME = "UnitPiece"
    pass

class BuildingPiece(PieceBase):
    NAME = "BuildingPiece"
    pass

class BlacksmithShop(BuildingPiece):
    NAME = "BlacksmithShop" # 铁匠铺


class Stable(BuildingPiece):
    NAME = "Stable" # 马厩


class Mine(BuildingPiece):
    NAME = "Mine" # 矿场


class Barracks(BuildingPiece):
    NAME = "Barracks" # 兵营

class ChevalDeFrise(BuildingPiece):
    NAME = "ChevalDeFrise" # 拒马


class TripDirectionSoldier(UnitPiece):
    NAME = "TripDirectionSoldier" # 三向兵
    
    def create_motion_tree(self):
        super().create_motion_tree()
        self.movement_tree.add_move("UP")
        self.movement_tree.add_move("LEFT")
        self.movement_tree.add_move("RIGHT")

    def operate_piece(self, target_piece:PieceBase, node:MovementNode):
        if target_piece is not None:
            return PieceInteraction(self, target_piece, self.position + node.position, MovementType.ATTACK)
        else:
            return PieceInteraction(self, None, self.position + node.position, MovementType.MOVE)

class QuatDirectionSoldier(TripDirectionSoldier):
    NAME = "QuatDirectionSoldier" # 四向兵
    def create_motion_tree(self):
        super().create_motion_tree()
        self.movement_tree.add_move("DOWN")

class Guard(UnitPiece):
    NAME = "Guard" # 卫兵
    def create_motion_tree(self):
        super().create_motion_tree()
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
            return PieceInteraction(self, target_piece, self.position + node.position, MovementType.ATTACK)
        else:
            return PieceInteraction(self, None, self.position + node.position, MovementType.MOVE)

class Knight(UnitPiece):
    NAME = "Knight" # 马
    def create_motion_tree(self):
        super().create_motion_tree()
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
                return PieceInteraction(self, target_piece, self.position + node.position, MovementType.ATTACK)
            else:
                return PieceInteraction(self, None, self.position + node.position, MovementType.MOVE)
            
class Castle(UnitPiece):
    NAME = "Castle" # 車
    def create_motion_tree(self):
        super().create_motion_tree()
        for dirc in ["UP", "DOWN", "LEFT", "RIGHT"]:
            dirc = cast(StepDirection.DIRECTION_LIST_TYPE, dirc)
            node = self.movement_tree.add_move(dirc)
            for i in range(20):
                node = node.add_move(dirc)

    def operate_piece(self, target_piece:PieceBase, node:MovementNode):
        if target_piece is not None:
            # 判断阵营
            if self.camp_index == target_piece.camp_index:
                # 友军，不可再前进
                node.set_skip()
                return None
            else:
                # 不可再前进
                node.set_skip()
                return PieceInteraction(self, target_piece, self.position + node.position, MovementType.ATTACK)
        else:
            return PieceInteraction(self, None, self.position + node.position, MovementType.MOVE)

class Bishop(UnitPiece):
    NAME = "Bishop" # 主教
    def create_motion_tree(self):
        super().create_motion_tree()
        for dirc in ["LEFT_UP", "RIGHT_UP", "LEFT_DOWN", "RIGHT_DOWN"]:
            dirc = cast(StepDirection.DIRECTION_LIST_TYPE, dirc)
            node = self.movement_tree.add_move(dirc)
            for i in range(20):
                node = node.add_move(dirc)
                
    def operate_piece(self, target_piece:PieceBase, node:MovementNode):
        if target_piece is not None:
            # 判断阵营
            if self.camp_index == target_piece.camp_index:
                # 友军，不可再前进
                node.set_skip()
                return None
            else:
                # 不可再前进
                node.set_skip()
                return PieceInteraction(self, target_piece, self.position + node.position, MovementType.ATTACK)
        else:
            return PieceInteraction(self, None, self.position + node.position, MovementType.MOVE)

class Cannon(UnitPiece):
    NAME = "Cannon" # 炮

    def clear_all_state(self):
        super().clear_all_state()
        self._fulcrum_found.clear()

    def create_motion_tree(self):
        super().create_motion_tree()
        self._fulcrum_found = {}
        for bi, dirc in enumerate(["UP", "DOWN", "LEFT", "RIGHT"]):
            dirc = cast(StepDirection.DIRECTION_LIST_TYPE, dirc)
            node = self.movement_tree.add_move(dirc)
            node.set_branch_id(bi)
            for i in range(20):
                node = node.add_move(dirc)

            self._fulcrum_found.update({bi: False})
                
    def operate_piece(self, target_piece:PieceBase, node:MovementNode):
        # 判断当前分支状态
        if self._fulcrum_found.get(node.get_branch_id(), False) == False:
            # 当前分支还未找到炮架
            if target_piece is not None:
                # 找到炮架
                self._fulcrum_found[node.get_branch_id()] = True
                return None
            else:
                return PieceInteraction(self, None, self.position + node.position, MovementType.MOVE)
        else:
            if target_piece is not None:
                # 当前分支已经找到炮架
                if self.camp_index == target_piece.camp_index:
                    # 友军，不可再前进
                    node.set_skip()
                    return None
                else:
                    # 不可再前进
                    node.set_skip()
                    return PieceInteraction(self, target_piece, self.position + node.position, MovementType.ATTACK)
            else:
                return None