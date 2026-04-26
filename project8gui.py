# ===================== 导入标准库 =====================
import os
import copy
import pickle
from abc import ABC, abstractmethod
from enum import IntEnum
from dataclasses import dataclass
from collections import deque
from typing import List, Set, Union
import tkinter as tk
from tkinter import messagebox, simpledialog, filedialog


# ===================== 1. 实体层：基础数据类（完全复用） =====================
class Position:
    def __init__(self, x: int, y: int):
        self.x = x
        self.y = y

    def is_valid(self, board_size: int) -> bool:
        return 0 <= self.x < board_size and 0 <= self.y < board_size

    def __eq__(self, other):
        if not isinstance(other, Position):
            return False
        return self.x == other.x and self.y == other.y

    def __hash__(self):
        return hash((self.x, self.y))

    def __repr__(self):
        return f"Position({self.x}, {self.y})"


class Player(IntEnum):
    EMPTY = 0
    BLACK = 1
    WHITE = 2

    @staticmethod
    def switch(current: 'Player') -> 'Player':
        return Player.WHITE if current == Player.BLACK else Player.BLACK

    @staticmethod
    def to_symbol(state: 'Player') -> str:
        return {Player.BLACK: "●", Player.WHITE: "○", Player.EMPTY: "┼"}[state]


class Board:
    def __init__(self, size: int):
        if not (8 <= size <= 19):
            raise ValueError("棋盘尺寸需在8-19之间")
        self._size = size
        self._grid = [[Player.EMPTY for _ in range(size)] for _ in range(size)]

    def __deepcopy__(self, memo):
        new_board = Board(self._size)
        new_board._grid = copy.deepcopy(self._grid, memo)
        return new_board

    @property
    def size(self) -> int:
        return self._size

    def get(self, pos: Position) -> Player:
        if not pos.is_valid(self._size):
            raise IndexError("坐标超出棋盘范围")
        return self._grid[pos.x][pos.y]

    def set(self, pos: Position, state: Player):
        if not pos.is_valid(self._size):
            raise IndexError("坐标超出棋盘范围")
        self._grid[pos.x][pos.y] = state

    def clear(self):
        for i in range(self._size):
            for j in range(self._size):
                self._grid[i][j] = Player.EMPTY

    def is_full(self) -> bool:
        return all(cell != Player.EMPTY for row in self._grid for cell in row)

    def get_grid(self) -> List[List[Player]]:
        return copy.deepcopy(self._grid)


# ===================== 2. 备忘录模式：游戏状态存档（完全复用） =====================
@dataclass
class GameMemento:
    board: Board
    current_player: Player
    last_move: Position | None
    pass_count: int
    ko_position: Position | None

    def __post_init__(self):
        self.board = copy.deepcopy(self.board)
        self.last_move = copy.deepcopy(self.last_move)
        self.ko_position = copy.deepcopy(self.ko_position)


# ===================== 3. 模板方法模式：抽象游戏父类（完全复用） =====================
class Game(ABC):
    def __init__(self, board_size: int):
        self._board = Board(board_size)
        self._current_player = Player.BLACK
        self._last_move: Position | None = None
        self._is_over = False
        self._winner = Player.EMPTY
        self._memento_stack: List[GameMemento] = []
        self._pass_count = 0
        self._ko_position: Position | None = None
        self._save_memento()

    def play_turn(self, action: Union[str, Position]) -> bool:
        if self._is_over:
            return False
        
        if isinstance(action, Position):
            return self._handle_place(action)
        elif action == "pass":
            return self._handle_pass()
        elif action == "giveup":
            self._handle_giveup()
            return True
        return False

    def _save_memento(self):
        self._memento_stack.append(GameMemento(
            self._board, self._current_player, self._last_move,
            self._pass_count, self._ko_position
        ))

    def undo(self) -> bool:
        if len(self._memento_stack) <= 1:
            return False
        self._memento_stack.pop()
        m = self._memento_stack[-1]
        self._board = m.board
        self._current_player = m.current_player
        self._last_move = m.last_move
        self._pass_count = m.pass_count
        self._ko_position = m.ko_position
        self._is_over = False
        self._winner = Player.EMPTY
        return True

    def _handle_place(self, pos: Position) -> bool:
        if not self._is_valid_place(pos):
            return False
        self._save_memento()
        self._do_place(pos)
        self._last_move = pos
        self._pass_count = 0
        self._check_end()
        if not self._is_over:
            self._current_player = Player.switch(self._current_player)
        return True

    def _handle_pass(self) -> bool:
        if not self._allow_pass():
            return False
        self._save_memento()
        self._pass_count += 1
        self._last_move = None
        if self._pass_count >= 2:
            self._is_over = True
            self._calculate_winner()
        else:
            self._current_player = Player.switch(self._current_player)
        return True

    def _handle_giveup(self):
        self._is_over = True
        self._winner = Player.switch(self._current_player)

    @abstractmethod
    def _is_valid_place(self, pos: Position) -> bool:
        pass

    @abstractmethod
    def _do_place(self, pos: Position):
        pass

    @abstractmethod
    def _check_end(self):
        pass

    @abstractmethod
    def _calculate_winner(self):
        pass

    @abstractmethod
    def _allow_pass(self) -> bool:
        pass

    @property
    def board(self) -> Board:
        return self._board

    @property
    def current_player(self) -> Player:
        return self._current_player

    @property
    def is_over(self) -> bool:
        return self._is_over

    @property
    def winner(self) -> Player:
        return self._winner

    @property
    def last_move(self) -> Position | None:
        return self._last_move

    def create_memento(self) -> GameMemento:
        return self._memento_stack[-1]

    def restore_memento(self, memento: GameMemento):
        self._board = memento.board
        self._current_player = memento.current_player
        self._last_move = memento.last_move
        self._pass_count = memento.pass_count
        self._ko_position = memento.ko_position
        self._memento_stack.clear()
        self._memento_stack.append(memento)
        self._is_over = False
        self._winner = Player.EMPTY


# ===================== 4. 具体棋类实现（完全复用） =====================
class GobangGame(Game):
    def _is_valid_place(self, pos: Position) -> bool:
        return pos.is_valid(self._board.size) and self._board.get(pos) == Player.EMPTY

    def _do_place(self, pos: Position):
        self._board.set(pos, self._current_player)

    def _check_end(self):
        if not self._last_move:
            return
        x, y = self._last_move.x, self._last_move.y
        color = self._board.get(self._last_move)
        directions = [(1,0), (0,1), (1,1), (1,-1)]
        
        for dx, dy in directions:
            count = 1
            for step in [1, -1]:
                nx, ny = x + dx*step, y + dy*step
                while Position(nx, ny).is_valid(self._board.size) and self._board.get(Position(nx, ny)) == color:
                    count += 1
                    nx += dx*step
                    ny += dy*step
            if count >= 5:
                self._is_over = True
                self._winner = color
                return
        
        if self._board.is_full():
            self._is_over = True
            self._winner = Player.EMPTY

    def _calculate_winner(self):
        pass

    def _allow_pass(self) -> bool:
        return False


class GoGame(Game):
    def _is_valid_place(self, pos: Position) -> bool:
        if not pos.is_valid(self._board.size) or self._board.get(pos) != Player.EMPTY:
            return False
        if pos == self._ko_position:
            return False
        
        temp_board = copy.deepcopy(self._board)
        temp_board.set(pos, self._current_player)
        self_group = self._get_group(temp_board, pos, self._current_player)
        if self._count_liberties(temp_board, self_group) > 0:
            return True
        
        captured = self._get_captured(temp_board, pos, Player.switch(self._current_player))
        return len(captured) > 0

    def _do_place(self, pos: Position):
        temp_board = copy.deepcopy(self._board)
        temp_board.set(pos, self._current_player)
        captured = self._get_captured(temp_board, pos, Player.switch(self._current_player))
        
        self._board.set(pos, self._current_player)
        for p in captured:
            self._board.set(p, Player.EMPTY)
        
        if len(captured) == 1:
            new_group = self._get_group(self._board, pos, self._current_player)
            if self._count_liberties(self._board, new_group) == 1:
                self._ko_position = next(iter(captured))
            else:
                self._ko_position = None
        else:
            self._ko_position = None

    def _check_end(self):
        if self._board.is_full():
            self._is_over = True
            self._calculate_winner()

    def _calculate_winner(self):
        black_count = 0
        white_count = 0
        size = self._board.size
        for i in range(size):
            for j in range(size):
                chess = self._board.get(Position(i, j))
                if chess == Player.BLACK:
                    black_count += 1
                elif chess == Player.WHITE:
                    white_count += 1
        
        black_final = black_count - 3.75
        self._winner = Player.BLACK if black_final > white_count else Player.WHITE
        self._is_over = True

    def _allow_pass(self) -> bool:
        return True

    def _get_group(self, board: Board, pos: Position, color: Player) -> Set[Position]:
        group = set()
        q = deque([pos])
        group.add(pos)
        dirs = [(1,0), (-1,0), (0,1), (0,-1)]
        while q:
            p = q.popleft()
            for dx, dy in dirs:
                np = Position(p.x + dx, p.y + dy)
                if np.is_valid(board.size) and np not in group and board.get(np) == color:
                    group.add(np)
                    q.append(np)
        return group

    def _count_liberties(self, board: Board, group: Set[Position]) -> int:
        liberties = set()
        dirs = [(1,0), (-1,0), (0,1), (0,-1)]
        for p in group:
            for dx, dy in dirs:
                np = Position(p.x + dx, p.y + dy)
                if np.is_valid(board.size) and board.get(np) == Player.EMPTY:
                    liberties.add(np)
        return len(liberties)

    def _get_captured(self, board: Board, pos: Position, enemy_color: Player) -> Set[Position]:
        captured = set()
        dirs = [(1,0), (-1,0), (0,1), (0,-1)]
        for dx, dy in dirs:
            np = Position(pos.x + dx, pos.y + dy)
            if np.is_valid(board.size) and board.get(np) == enemy_color:
                group = self._get_group(board, np, enemy_color)
                if self._count_liberties(board, group) == 0:
                    captured.update(group)
        return captured


# ===================== 5. 工厂模式：游戏实例创建（完全复用） =====================
class GameFactory:
    @staticmethod
    def create_game(game_type: str, board_size: int) -> Game:
        if game_type == "gobang":
            return GobangGame(board_size)
        elif game_type == "go":
            return GoGame(board_size)
        else:
            raise ValueError("不支持的游戏类型，仅支持 gobang/go")


# ===================== 6. 存档读档工具（完全复用） =====================
class FileUtil:
    @staticmethod
    def save(memento: GameMemento, path: str = "chess_save.pkl") -> bool:
        try:
            with open(path, "wb") as f:
                pickle.dump(memento, f)
            return True
        except Exception as e:
            return False

    @staticmethod
    def load(path: str = "chess_save.pkl") -> GameMemento | None:
        try:
            with open(path, "rb") as f:
                return pickle.load(f)
        except:
            return None


# ===================== 7. GUI界面层（新增，Tkinter实现） =====================
class ChessGUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("棋类对战平台 - GUI版")
        self.root.geometry("800x650")
        self.root.resizable(False, False)

        # 游戏状态
        self.game: Game | None = None
        self.cell_size = 30
        self.margin = 40

        # 初始化界面
        self._create_menu()
        self._create_widgets()

    def _create_menu(self):
        """创建菜单栏"""
        menubar = tk.Menu(self.root)
        
        # 游戏菜单
        game_menu = tk.Menu(menubar, tearoff=0)
        game_menu.add_command(label="五子棋对战", command=lambda: self._start_game("gobang"))
        game_menu.add_command(label="围棋对战", command=lambda: self._start_game("go"))
        game_menu.add_separator()
        game_menu.add_command(label="读取存档", command=self._load_game)
        game_menu.add_separator()
        game_menu.add_command(label="退出", command=self.root.quit)
        menubar.add_cascade(label="游戏", menu=game_menu)

        # 帮助菜单
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="操作说明", command=self._show_help)
        menubar.add_cascade(label="帮助", menu=help_menu)

        self.root.config(menu=menubar)

    def _create_widgets(self):
        """创建界面组件"""
        # 顶部状态栏
        self.status_label = tk.Label(
            self.root, text="请从菜单栏选择游戏开始", 
            font=("Arial", 14), pady=10
        )
        self.status_label.pack()

        # 棋盘画布
        self.canvas = tk.Canvas(self.root, bg="#DEB887", width=600, height=600)
        self.canvas.pack(side=tk.LEFT, padx=20, pady=10)
        self.canvas.bind("<Button-1>", self._on_click)

        # 右侧按钮区
        btn_frame = tk.Frame(self.root)
        btn_frame.pack(side=tk.RIGHT, padx=20, pady=20, fill=tk.Y)

        btn_style = {"font": ("Arial", 12), "width": 12, "pady": 5}
        tk.Button(btn_frame, text="悔棋", command=self._undo, **btn_style).pack(pady=5)
        tk.Button(btn_frame, text="认输", command=self._giveup, **btn_style).pack(pady=5)
        tk.Button(btn_frame, text="虚着", command=self._pass, **btn_style).pack(pady=5)
        tk.Button(btn_frame, text="保存对局", command=self._save_game, **btn_style).pack(pady=5)
        tk.Button(btn_frame, text="重新开始", command=self._restart, **btn_style).pack(pady=5)
        tk.Button(btn_frame, text="返回主菜单", command=self._back_to_menu, **btn_style).pack(pady=5)

    def _start_game(self, game_type: str):
        """开始新游戏"""
        size = simpledialog.askinteger(
            "棋盘大小", "请输入棋盘大小(8-19，默认15):", 
            minvalue=8, maxvalue=19, initialvalue=15
        )
        if not size:
            size = 15
        
        self.game = GameFactory.create_game(game_type, size)
        # 调整画布大小
        canvas_size = self.margin * 2 + self.cell_size * (size - 1)
        self.canvas.config(width=canvas_size, height=canvas_size)
        self._update_display()

    def _on_click(self, event):
        """处理鼠标点击落子"""
        if not self.game or self.game.is_over:
            return
        
        # 像素坐标转棋盘坐标
        x = round((event.x - self.margin) / self.cell_size)
        y = round((event.y - self.margin) / self.cell_size)
        pos = Position(x, y)
        
        if pos.is_valid(self.game.board.size):
            if not self.game.play_turn(pos):
                messagebox.showwarning("提示", "非法落子！该位置无法落子")
            self._update_display()
            if self.game.is_over:
                self._show_game_over()

    def _update_display(self):
        """更新界面显示"""
        if not self.game:
            return
        
        self.canvas.delete("all")
        size = self.game.board.size
        # 绘制网格
        for i in range(size):
            start = self.margin
            end = self.margin + self.cell_size * (size - 1)
            step = self.cell_size
            # 横线
            self.canvas.create_line(
                start, start + i * step, 
                end, start + i * step
            )
            # 竖线
            self.canvas.create_line(
                start + i * step, start, 
                start + i * step, end
            )
        
        # 绘制棋子
        for i in range(size):
            for j in range(size):
                pos = Position(i, j)
                chess = self.game.board.get(pos)
                if chess != Player.EMPTY:
                    x = self.margin + i * self.cell_size
                    y = self.margin + j * self.cell_size
                    r = self.cell_size // 2 - 2
                    color = "black" if chess == Player.BLACK else "white"
                    self.canvas.create_oval(x - r, y - r, x + r, y + r, fill=color, outline=color)
                    # 高亮上一步
                    if self.game.last_move == pos:
                        self.canvas.create_oval(x - r//2, y - r//2, x + r//2, y + r//2, fill="red", outline="red")
        
        # 更新状态栏
        if self.game.is_over:
            if self.game.winner == Player.EMPTY:
                status = "🏁 游戏结束：平局！"
            else:
                winner = "黑棋" if self.game.winner == Player.BLACK else "白棋"
                status = f"🏁 游戏结束：{winner}获胜！"
        else:
            current = "黑棋" if self.game.current_player == Player.BLACK else "白棋"
            status = f"👉 当前回合：{current}"
        self.status_label.config(text=status)

    def _undo(self):
        if not self.game:
            return
        if not self.game.undo():
            messagebox.showwarning("提示", "无法悔棋！")
        else:
            self._update_display()

    def _giveup(self):
        if not self.game or self.game.is_over:
            return
        if messagebox.askyesno("确认", "确定要认输吗？"):
            self.game.play_turn("giveup")
            self._update_display()
            self._show_game_over()

    def _pass(self):
        if not self.game or self.game.is_over:
            return
        if not self.game.play_turn("pass"):
            messagebox.showwarning("提示", "五子棋不支持虚着！")
        else:
            self._update_display()
            if self.game.is_over:
                self._show_game_over()

    def _save_game(self):
        if not self.game:
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".pkl", filetypes=[("Pickle Files", "*.pkl"), ("All Files", "*.*")]
        )
        if path:
            if FileUtil.save(self.game.create_memento(), path):
                messagebox.showinfo("成功", "存档保存成功！")
            else:
                messagebox.showerror("错误", "存档保存失败！")

    def _load_game(self):
        path = filedialog.askopenfilename(
            filetypes=[("Pickle Files", "*.pkl"), ("All Files", "*.*")]
        )
        if path:
            memento = FileUtil.load(path)
            if memento:
                # 自动判断游戏类型
                game_type = "gobang"
                test_game = GameFactory.create_game("go", memento.board.size)
                if hasattr(test_game, "_allow_pass") and test_game._allow_pass():
                    game_type = "go"
                self.game = GameFactory.create_game(game_type, memento.board.size)
                self.game.restore_memento(memento)
                # 调整画布大小
                canvas_size = self.margin * 2 + self.cell_size * (memento.board.size - 1)
                self.canvas.config(width=canvas_size, height=canvas_size)
                self._update_display()
                messagebox.showinfo("成功", "存档读取成功！")
            else:
                messagebox.showerror("错误", "存档读取失败！")

    def _restart(self):
        if not self.game:
            return
        game_type = "gobang" if isinstance(self.game, GobangGame) else "go"
        self.game = GameFactory.create_game(game_type, self.game.board.size)
        self._update_display()

    def _back_to_menu(self):
        self.game = None
        self.canvas.delete("all")
        self.status_label.config(text="请从菜单栏选择游戏开始")

    def _show_game_over(self):
        if self.game.winner == Player.EMPTY:
            msg = "本局平局！"
        else:
            winner = "黑棋" if self.game.winner == Player.BLACK else "白棋"
            msg = f"恭喜 {winner} 获胜！"
        messagebox.showinfo("游戏结束", msg)

    def _show_help(self):
        help_text = (
            "操作说明：\n\n"
            "1. 从菜单栏选择「五子棋」或「围棋」开始游戏\n"
            "2. 鼠标左键点击棋盘交叉点落子\n"
            "3. 右侧按钮：悔棋、认输、虚着（仅围棋）、保存对局、重新开始\n"
            "4. 上一步落子位置会有红点标记\n"
            "5. 围棋规则：中国数子法，黑贴3.75子\n"
            "6. 五子棋规则：横/竖/斜向连成五子即获胜"
        )
        messagebox.showinfo("操作说明", help_text)


# ===================== 8. 控制台版（保留，双启动选项） =====================
def run_console():
    # （此处省略控制台版代码，如需完整可参考之前的回复）
    print("控制台版请运行之前的版本，本文件默认启动GUI版")
    input("按回车键退出...")


# ===================== 9. 程序主入口 =====================
if __name__ == "__main__":
    # 默认启动GUI版
    root = tk.Tk()
    app = ChessGUI(root)
    root.mainloop()