from __future__ import annotations
from typing import Dict, List, Tuple, Generator
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Circle
from collections import defaultdict, deque
from .resource import Resource


import math
import heapq
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Circle
from copy import deepcopy


class TechNode:
    tree_json_dict = {}

    def __init__(self) -> None:
        self.name = ""
        self._is_researched = False
        self.icon = ""                                   # 图标路径
        self.text: Dict[str, str] = {}                      # 多语言名称

        self.pre_techs: list["TechNode"] = []           # 前置科技
        self.mutex_techs: list["TechNode"] = []         # 互斥科技

        self.children: list["TechNode"] = []   # 该科技支持的科技（用于树结构）

    def __repr__(self) -> str:
        return f"TechNode {self.name}, {self._is_researched}, pre_techs={self.pre_techs}, mutex_techs={self.mutex_techs})"

    def __copy__(self) -> "TechNode":
        return self.from_dict(self.to_dict())

    def copy(self) -> "TechNode":
        return self.__copy__()

    def _traverse(self) -> Generator["TechNode", None, None]:
        """前序遍历所有前置节点（含自己），用于搜索"""
        yield self
        for child in self.children:
            yield from child._traverse()

    def find(self, name:str) -> "TechNode":
        """在前置节点中查找指定名字的节点"""
        for node in self._traverse():
            if node.name == name:
                return node
        raise ValueError(f"Tech '{name}' not found in pre_techs of '{self.name}'")

    def add_child(self, child:"TechNode"):
        if child not in self.children:
            self.children.append(child)
        if self not in child.pre_techs:
            child.pre_techs.append(self)

    def remove_child(self, child:"TechNode"):
        if child in self.children:
            self.children.remove(child)
            child.pre_techs.remove(self)

    @property
    def is_researched(self) -> bool:
        return self._is_researched

    def set_researched(self, researched:bool=True):
        self._is_researched = researched

    def is_locked(self) -> bool:
        """判断该科技是否被锁定"""
        if self.is_researched:
            return False
        for tech in self.pre_techs:
            if not tech.is_researched:
                return True
        for tech in self.mutex_techs:
            if tech.is_researched:
                return True
        return False
    
    def is_available(self) -> bool:
        """判断该科技是否可以被研究"""
        return not self.is_locked() and not self.is_researched
    
    def effect(self, camp):
        """科技效果"""
        pass

    @classmethod
    def build_from_json(cls, data: Dict[str, dict]) -> tuple[Dict[str, "TechNode"], "TechNode"]:
        """
        读取如上 JSON，返回 {name: TechNode} 的映射。
        会：
          1) 构造所有节点并写入成本、icon
          2) 解析 pre_tech/supported_tech/mutex_tech 名称 -> 对象引用
          3) 自动补齐互斥为对称关系（单边写也可）
        """
        cls.tree_json_dict = data
        # ---------- 第一遍：创建节点并填充基本字段 ----------
        nodes: Dict[str, TechNode] = {}
        # 临存名字关系，二遍解析
        rel_pre: Dict[str, List[str]] = {}
        rel_mutex: Dict[str, List[str]] = {}

        for name, conf in data.items():
            node = cls()
            node.name = name
            
            node._is_researched = bool(conf.get("is_reached", False))
            node.icon = conf.get("icon", "")

            node.text = conf.get("text", {})

            nodes[name] = node
            rel_pre[name] = list(conf.get("pre_tech", []) or [])
            rel_mutex[name] = list(conf.get("mutex_tech", []) or [])

        # ---------- 第二遍：把名字解析成对象引用 ----------
        def get_node(ref_name: str) -> TechNode:
            if ref_name not in nodes:
                raise ValueError(f"Tech '{ref_name}' referenced but not defined in JSON.")
            return nodes[ref_name]

        # pre / supported / mutex
        for name, node in nodes.items():
            # 前置
            node.pre_techs = [get_node(tn) for tn in rel_pre[name]]

            # 互斥（先按单边建立）
            node.mutex_techs = [get_node(tn) for tn in rel_mutex[name]]

            # 支持（反向建立前置）
            for pre_node in node.pre_techs:
                pre_node.add_child(node)

        # ---------- 互斥对称性补齐 ----------
        for name, node in nodes.items():
            for mt in node.mutex_techs:
                if node not in mt.mutex_techs:
                    mt.mutex_techs.append(node)

        return nodes, nodes[list(nodes.keys())[0]]  # 返回所有节点 + 根节点（第一个）
    
    def get_info(self) -> dict:
        return {
            "name": self.name,
            "text": self.text,
            "is_reached": self.is_researched,
            "is_locked": self.is_locked(),
            "is_available": self.is_available(),
            "icon": self.icon,
            "pre_techs": [t for t in self.pre_techs],
            "mutex_techs": [t for t in self.mutex_techs],
        }

    def to_dict(self) -> dict:
        tree_json_dict_copy = deepcopy(self.__class__.tree_json_dict)
        for node in self._traverse():
            tree_json_dict_copy[node.name]["is_reached"] = node.is_researched
        return tree_json_dict_copy
    
    @classmethod
    def from_dict(cls, data: dict) -> "TechNode":
        nodes, root = cls.build_from_json(data)
        return root
    
    def to_2d_list(self) -> List[List["TechNode"]]:
        """
        将当前节点及其所有子节点按层级组织为二维列表：
        - layers[0] 为当前节点所在层（一般就是自身）
        - layers[1] 为第一层子节点
        - ...
        - 外层列表从低到高（深度从小到大）
        
        说明：
        - 若某个节点有多个父节点，只会被放入其“首次发现”的最浅层级。
        - 若想排除自身，可在调用处使用 result[1:]。
        """
        layers: List[List["TechNode"]] = []
        if self is None:
            return layers

        # BFS 队列与已分配深度的记录
        q = deque([self])
        depth = {self: 0}
        visited = set([self])   # 用于防环 & 防重复入队（共享子节点）

        while q:
            node = q.popleft()
            d = depth[node]

            # 确保层级容器存在
            if len(layers) <= d:
                layers.append([])
            layers[d].append(node)

            # 遍历子节点
            for child in node.children:
                if child not in visited:
                    visited.add(child)  # type: ignore # 标记已访问 # typing: ignore
                    depth[child] = d + 1 # type: ignore
                    q.append(child) # type: ignore
                else:
                    # 已访问过的节点，如果之前被放在更浅层，保持原层级；
                    # 若你想要“最深层”策略，可在这里比较并更新 depth，但一般不建议。
                    pass

        # 可选：为了稳定性，对每一层按名称排序（如需保持插入顺序可注释掉）
        # for i in range(len(layers)):
        #     layers[i].sort(key=lambda n: n.name)

        return layers

    def flatten(self) -> dict[str, "TechNode"]:
        """返回当前节点及其所有子节点的扁平列表（无重复）"""
        list_2d = self.to_2d_list()
        flat_dict = {node.name: node for layer in list_2d for node in layer}
        return flat_dict

# --------- 工具：计算层级（按最长前置路径） ---------
def compute_levels(nodes: Dict[str, "TechNode"]) -> Dict[str, int]:
    """返回每个科技的层级 level（根=0）。仅依据 pre_techs。"""
    indeg = {name: 0 for name in nodes}
    for name, node in nodes.items():
        for p in node.pre_techs:
            indeg[name] += 1

    # Kahn 拓扑 + DP 取父层级最大值 + 1
    level = {name: 0 for name in nodes}
    q = deque([n for n, d in indeg.items() if d == 0])
    order = []

    while q:
        u = q.popleft()
        order.append(u)
        # 所有以 u 为前置的节点 v
        for v, vnode in nodes.items():
            if nodes[u] in vnode.pre_techs:
                # v 的层级 = max(现有, u 的层级 + 1)
                level[v] = max(level[v], level[u] + 1)
                indeg[v] -= 1
                if indeg[v] == 0:
                    q.append(v)

    # 若有环，order 会少于总节点；这里不终止，仅保留已算出的层
    return level

# --------- 工具：根据层级生成坐标 ---------
def layout_positions(level: Dict[str, int], y_delta: float) -> Dict[str, Tuple[float, float]]:
    """把同层的点均匀分布，返回 name -> (x,y)"""
    layers = defaultdict(list)
    for name, lv in level.items():
        layers[lv].append(name)

    pos = {}
    max_lv = max(level.values()) if level else 0
    # y 从上到下 0 → -max_lv
    for lv in range(max_lv + 1):
        nodes_in_layer = layers[lv]
        n = len(nodes_in_layer)
        if n == 0:
            continue
        # x ∈ [0,1] 均匀分布
        for idx, name in enumerate(sorted(nodes_in_layer)):
            x = (idx + 1) / (n + 1)  # 留边距
            y = -lv * y_delta
            pos[name] = (x, y)
    return pos

# --------- 工具：节点颜色 ---------
def node_color(node: "TechNode") -> str:
    if node.is_researched:
        return "#7bd88f"  # 绿
    elif node.is_available():
        return "#ffd166"  # 黄
    else:
        return "#cfd8dc"  # 灰蓝

# # --------- 主函数：可视化 ---------
# def visualize_tech_tree(nodes: Dict[str, "TechNode"], figsize=(12, 7), show_cost=True, save_path: str | None = None):
#     """
#     nodes: 通过 TechNode.build_from_json 得到的 {name: TechNode}
#     """
#     level = compute_levels(nodes)
#     pos = layout_positions(level)

#     fig, ax = plt.subplots(figsize=figsize)
#     ax.set_axis_off()

#     # 画依赖边（pre_techs）：灰色实线箭头
#     for name, node in nodes.items():
#         x2, y2 = pos[name]
#         for pre in node.pre_techs:
#             x1, y1 = pos[pre.name]
#             # 箭头略缩短避免覆盖节点
#             arrow = FancyArrowPatch(
#                 (x1, y1 + 0.02), (x2, y2 - 0.02),
#                 arrowstyle='-|>', mutation_scale=12,
#                 linewidth=1.5, color="#9e9e9e", zorder=1, shrinkA=10, shrinkB=10,
#                 connectionstyle="arc3,rad=0.0"
#             )
#             ax.add_patch(arrow)

#     # 画互斥边（mutex）：红色虚线（只画 name < other.name，避免重复）
#     for name, node in nodes.items():
#         for other in node.mutex_techs:
#             if name < other.name:  # 去重
#                 x1, y1 = pos[name]
#                 x2, y2 = pos[other.name]
#                 arrow = FancyArrowPatch(
#                     (x1, y1), (x2, y2),
#                     arrowstyle='-',
#                     mutation_scale=10,
#                     linewidth=1.5, color="#e53935",
#                     linestyle='--', zorder=0,
#                     connectionstyle="arc3,rad=0.2"
#                 )
#                 ax.add_patch(arrow)

#     # 画节点
#     radius = 0.045  # 圆半径
#     for name, node in nodes.items():
#         x, y = pos[name]
#         circ = Circle((x, y), radius, facecolor=node_color(node), edgecolor="#455a64", linewidth=1.5, zorder=2)
#         ax.add_patch(circ)

#         # 文本：名称（可选显示 cost）
#         label = name
#         if show_cost and hasattr(node, "cost"):
#             mineral = getattr(node.cost, "mineral", None)
#             gas = getattr(node.cost, "gas", None)
#             if mineral is not None or gas is not None:
#                 label += f"\nM:{mineral or 0} G:{gas or 0}"
#         ax.text(x, y, label, ha='center', va='center', fontsize=9, zorder=3)

#     # 图例
#     import matplotlib.lines as mlines
#     from matplotlib.patches import Patch
#     l_reached = Patch(facecolor="#7bd88f", edgecolor="#455a64", label="已研究")
#     l_avail   = Patch(facecolor="#ffd166", edgecolor="#455a64", label="可研究")
#     l_locked  = Patch(facecolor="#cfd8dc", edgecolor="#455a64", label="未解锁")
#     l_dep = mlines.Line2D([], [], color="#9e9e9e", linewidth=1.5, label="前置依赖")
#     l_mutex = mlines.Line2D([], [], color="#e53935", linewidth=1.5, linestyle='--', label="互斥")
#     ax.legend(handles=[l_reached, l_avail, l_locked, l_dep, l_mutex],
#               loc="upper center", ncol=5, frameon=False, bbox_to_anchor=(0.5, 1.08))

#     ax.set_xlim(0, 1)
#     ax.set_ylim(-max(level.values(), default=0)-0.5, 0.5)

#     plt.tight_layout()
#     if save_path:
#         plt.savefig(save_path, dpi=150)
#     plt.show()

# ===================== A* 避障箭头绘制 =====================

def _build_occupancy(pos_dict, node_radius=0.045, margin=0.02, grid=(180, 240),
                     xlim=(0.0, 1.0), ylim=(-5.0, 0.0)):
    """
    基于所有节点圆形范围构建占据网格（True=可走，False=障碍）。
    margin：安全外扩（避免擦边）
    grid：网格分辨率 (H, W)
    """
    H, W = grid
    occ = np.ones((H, W), dtype=bool)

    # 连续坐标 -> 网格索引
    def to_idx(x, y):
        ix = int((x - xlim[0]) / (xlim[1] - xlim[0]) * (W - 1))
        iy = int((y - ylim[0]) / (ylim[1] - ylim[0]) * (H - 1))
        # 注意：y 轴是从上到下增加，这里维持 iy 正常增长方向
        return np.clip(iy, 0, H - 1), np.clip(ix, 0, W - 1)

    # 标记圆形障碍
    R = node_radius + margin
    RR = R * R
    # 为了速度：先把所有圆的包围盒转换到栅格，再逐格判定
    for (x, y) in pos_dict.values():
        iy0, ix0 = to_idx(x - R, y - R)
        iy1, ix1 = to_idx(x + R, y + R)
        ymin, ymax = min(iy0, iy1), max(iy0, iy1)
        xmin, xmax = min(ix0, ix1), max(ix0, ix1)
        # 网格中心点坐标
        xs = np.linspace(xlim[0], xlim[1], W)
        ys = np.linspace(ylim[0], ylim[1], H)
        sub_x = xs[xmin:xmax+1]
        sub_y = ys[ymin:ymax+1]
        XX, YY = np.meshgrid(sub_x, sub_y)
        mask = (XX - x) ** 2 + (YY - y) ** 2 <= RR
        occ[ymin:ymax+1, xmin:xmax+1][mask] = False

    return occ, xlim, ylim, grid

def _astar(occ, start_xy, goal_xy, xlim, ylim, grid, diag=True):
    """
    在占据网格上跑 A*，返回网格路径（行列索引）的列表（从起点到终点）。
    start_xy/goal_xy: 连续坐标 (x,y)
    """
    H, W = grid

    def to_idx(x, y):
        ix = int((x - xlim[0]) / (xlim[1] - xlim[0]) * (W - 1))
        iy = int((y - ylim[0]) / (ylim[1] - ylim[0]) * (H - 1))
        return np.clip(iy, 0, H - 1), np.clip(ix, 0, W - 1)

    def to_xy(iy, ix):
        x = xlim[0] + ix / (W - 1) * (xlim[1] - xlim[0])
        y = ylim[0] + iy / (H - 1) * (ylim[1] - ylim[0])
        return x, y

    sy, sx = to_idx(*start_xy)
    gy, gx = to_idx(*goal_xy)

    if not occ[sy, sx]:  # 起点在障碍上，尝试微调：直接放行为就近可行邻居
        for dy, dx in [(0,1),(1,0),(0,-1),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1)]:
            ny, nx = sy + dy, sx + dx
            if 0 <= ny < H and 0 <= nx < W and occ[ny, nx]:
                sy, sx = ny, nx
                break
    if not occ[gy, gx]:  # 终点在障碍上，尝试微调
        for dy, dx in [(0,1),(1,0),(0,-1),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1)]:
            ny, nx = gy + dy, gx + dx
            if 0 <= ny < H and 0 <= nx < W and occ[ny, nx]:
                gy, gx = ny, nx
                break

    # A*
    g = { (sy, sx): 0.0 }
    came = {}
    # 曼哈顿或欧式启发
    def h(y, x):
        if diag:
            return math.hypot(x - gx, y - gy)
        else:
            return abs(x - gx) + abs(y - gy)

    openq = []
    heapq.heappush(openq, (h(sy, sx), 0.0, (sy, sx)))

    if diag:
        nbrs = [(0,1),(1,0),(0,-1),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1)]
        step_cost = lambda dy,dx: 1.4142 if dy and dx else 1.0
    else:
        nbrs = [(0,1),(1,0),(0,-1),(-1,0)]
        step_cost = lambda dy,dx: 1.0

    closed = set()
    found = False
    while openq:
        _, gcost, cur = heapq.heappop(openq)
        if cur in closed:
            continue
        closed.add(cur)
        if cur == (gy, gx):
            found = True
            break
        y, x = cur
        for dy, dx in nbrs:
            ny, nx = y + dy, x + dx
            if not (0 <= ny < H and 0 <= nx < W):
                continue
            if not occ[ny, nx]:
                continue
            ng = gcost + step_cost(dy, dx)
            if ng < g.get((ny, nx), float('inf')):
                g[(ny, nx)] = ng
                came[(ny, nx)] = (y, x)
                f = ng + h(ny, nx)
                heapq.heappush(openq, (f, ng, (ny, nx)))

    if not found:
        # 没路，返回直线（由上层决定如何画）
        return None

    # 回溯
    path = []
    node = (gy, gx)
    while node != (sy, sx):
        path.append(node)
        node = came[node]
    path.append((sy, sx))
    path.reverse()
    return path  # 网格索引路径

def _simplify_polyline(points, tol=1e-3):
    """
    简单的折线简化（去掉共线点）；points 为 [(x,y), ...]
    """
    if len(points) <= 2:
        return points
    out = [points[0]]
    for i in range(1, len(points) - 1):
        x1, y1 = out[-1]
        x2, y2 = points[i]
        x3, y3 = points[i+1]
        # 判断三点是否近似共线
        area2 = abs((x2 - x1)*(y3 - y1) - (y2 - y1)*(x3 - x1))
        if area2 > tol:
            out.append(points[i])
    out.append(points[-1])
    return out

def draw_arrow_astar(ax, start_xy, end_xy, pos_all, node_radius=0.045,
                     grid=(180, 240), margin=0.02, diag=True,
                     line_color="#9e9e9e", line_w=1.5, arrow_size=12):
    """
    用 A* 绘制从 start_xy 到 end_xy 的避障箭头。
    pos_all: 所有节点的 {name: (x,y)}，用于构造障碍
    """
    # 占据网格（坐标域从所有节点自动估计，也可手动传入）
    xs = [p[0] for p in pos_all.values()]
    ys = [p[1] for p in pos_all.values()]
    xpad = 0.05 * (max(xs) - min(xs) + 1e-6)
    ypad = 0.05 * (max(ys) - min(ys) + 1e-6)
    xlim = (min(xs) - xpad, max(xs) + xpad)
    ylim = (min(ys) - ypad, max(ys) + ypad)

    occ, xlim, ylim, grid = _build_occupancy(pos_all, node_radius=node_radius,
                                             margin=margin, grid=grid,
                                             xlim=xlim, ylim=ylim)
    path_idx = _astar(occ, start_xy, end_xy, xlim, ylim, grid, diag=diag)

    # 连续坐标转换
    def to_xy(iy, ix):
        H, W = grid
        x = xlim[0] + ix / (W - 1) * (xlim[1] - xlim[0])
        y = ylim[0] + iy / (H - 1) * (ylim[1] - ylim[0])
        return x, y

    if path_idx is None:
        # 失败：回退为一条轻微弯曲的直达箭头（不强行穿透节点）
        arrow = FancyArrowPatch(start_xy, end_xy, arrowstyle='-|>', color=line_color,
                                linewidth=line_w, mutation_scale=arrow_size,
                                connectionstyle="arc3,rad=0.15")
        ax.add_patch(arrow)
        return

    # 网格路径 → 连续折线
    poly = [to_xy(iy, ix) for (iy, ix) in path_idx]
    poly = _simplify_polyline(poly, tol=1e-4)

    # 绘制折线（最后一段带箭头）
    for i in range(len(poly) - 1):
        a = poly[i]; b = poly[i+1]
        if i < len(poly) - 2:
            ax.add_patch(FancyArrowPatch(a, b, arrowstyle='-',
                                         color=line_color, linewidth=line_w))
        else:
            ax.add_patch(FancyArrowPatch(a, b, arrowstyle='-|>',
                                         color=line_color, linewidth=line_w,
                                         mutation_scale=arrow_size))

# ===================== 在你的 visualize_tech_tree 中使用 =====================

def draw_dependency_edges_with_avoid(nodes, pos, ax,
                                     node_radius=0.045,
                                     grid=(180, 240),
                                     margin=0.02,
                                     diag=True):
    """
    绘制前置依赖边，使用 A* 避开节点。
    """
    # 为了让箭头不顶到节点边缘，起终点往外缩一点
    def shrink_point(p_from, p_to, shrink=node_radius*0.9):
        # 从 from 指向 to 的方向缩短
        vx, vy = (p_to[0] - p_from[0], p_to[1] - p_from[1])
        L = math.hypot(vx, vy) + 1e-9
        return (p_from[0] + vx/L * shrink, p_from[1] + vy/L * shrink)

    for name, node in nodes.items():
        for pre in node.pre_techs:
            p1 = pos[pre.name]
            p2 = pos[name]
            # 起点从 p1 往外走一个 shrink，终点从 p2 往回退一个 shrink
            s = shrink_point(p1, p2, shrink=node_radius*1.15)
            t = shrink_point(p2, p1, shrink=node_radius*1.15)
            draw_arrow_astar(ax, s, t, pos_all=pos,
                             node_radius=node_radius,
                             grid=grid, margin=margin, diag=diag,
                             line_color="#9e9e9e", line_w=1.5, arrow_size=12)

def visualize_tech_tree(nodes, figsize=(12, 12), show_cost=True, save_path: str | None = None):
    # === 1. 准备坐标轴 ===
    fig, ax = plt.subplots(figsize=figsize)
    ax.set_axis_off()

    # === 2. 计算每个节点的层级 ===
    level = compute_levels(nodes)

    # === 3. 布局坐标 ===
    pos = layout_positions(level, y_delta=0.4)   # 生成 {name: (x,y)}

    # === 4. 绘制依赖箭头（使用 A* 避障版） ===
    draw_dependency_edges_with_avoid(
        nodes, pos, ax,
        node_radius=0.045,  # 节点圆大小（需与后续绘制保持一致）
        grid=(200, 260),    # 可调参数
        margin=0.02,
        diag=True
    )

    # === 5. 绘制节点（圆圈） ===
    for name, node in nodes.items():
        x, y = pos[name]
        circ = Circle((x, y), 0.045, facecolor=node_color(node), edgecolor="black")
        ax.add_patch(circ)
        ax.text(x, y, name, ha="center", va="center")

    plt.show()

# if __name__ == "__main__":
#     import json
#     with open("src/service/config/tech.json", "r", encoding="utf-8") as f:
#         data = json.load(f)
#     nodes = TechNode.build_from_json(data)

#     # 标记部分已研究，演示颜色
#     nodes["Barracks"].set_reached(True)
#     nodes["Mine"].set_reached(True)

#     visualize_tech_tree(nodes, figsize=(12, 12), show_cost=True)