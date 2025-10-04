import numpy as np
from .piece_base import PieceBase, DirectionalEdge, Location, TopographyBase, StepDirection

class PlainTopography(TopographyBase):
    def operate(self, piece, node):
        pass

class ChessBoardBase:
    def __init__(self, size:tuple[int, int]):
        self.size = size # (列, 行) = (width, height)
        self.create_topology()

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
        self.location_list = [Location(position=np.array([x, y]), topography=PlainTopography(), piece=None) 
                              for x in range(self.size[0]) for y in range(self.size[1])]
        ### 创建所有边
        for loc in self.location_list:
            position = loc.position
            directions = ["UP", "DOWN", "LEFT", "RIGHT", "LEFT_UP", "RIGHT_UP", "LEFT_DOWN", "RIGHT_DOWN"]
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
        else:
            raise ValueError("Position out of bounds")

    def move_piece(self, piece:PieceBase, new_position:np.ndarray):
        """移动棋子到新位置"""
        if piece in self.pieces:
            if 0 <= new_position[0] < self.size[0] and 0 <= new_position[1] < self.size[1]:
                piece.position = new_position
            else:
                raise ValueError("New position out of bounds")
        else:
            raise ValueError("Piece not on board")
        
    def remove_piece(self, piece):
        """移除棋子"""
        if piece in self.pieces:
            self.pieces.remove(piece)
        else:
            raise ValueError("Piece not on board")
    
    def get_all_positions(self):
        """获取棋盘上所有位置"""
        return np.array([np.array(loc.position) for loc in self.location_list])
    
class ChessBoardTest(ChessBoardBase):
    def __init__(self, size:tuple[int, int]):
        super().__init__(size)