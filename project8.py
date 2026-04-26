# 定义接口
class Prototype:
    def clone(self):
        raise NotImplementedError("子类必须实现clone方法")

class GameState:
    def handle_command(self, cmd, params):
        raise NotImplementedError("子类必须实现handle_command方法")
    
    def set_context(self, context):
        self.context = context

class Observer:
    def update(self):
        raise NotImplementedError("子类必须实现update方法")

class Subject:
    def attach(self, observer):
        raise NotImplementedError("子类必须实现attach方法")
    
    def detach(self, observer):
        raise NotImplementedError("子类必须实现detach方法")
    
    def notify_observers(self):
        raise NotImplementedError("子类必须实现notify_observers方法")

class WinJudgeStrategy:
    def judge_win(self, board, current_player):
        raise NotImplementedError("子类必须实现judge_win方法")

class GameFactory:
    def create_game(self):
        raise NotImplementedError("子类必须实现create_game方法")

class BoardIterator:
    def has_next(self):
        raise NotImplementedError("子类必须实现has_next方法")
    
    def next(self):
        raise NotImplementedError("子类必须实现next方法")

# ===================== 享元模式：棋子模块 =====================
class ChessFlyweight:
    def get_color(self):
        raise NotImplementedError()
    
    def render(self):
        raise NotImplementedError()

class BlackChess(ChessFlyweight):
    def get_color(self):
        return "B"
    
    def render(self):
        return "X"

class WhiteChess(ChessFlyweight):
    def get_color(self):
        return "W"
    
    def render(self):
        return "O"

class ChessFlyweightFactory:
    _instance = None
    _chess_pool = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def get_chess(self, color):
        if color not in self._chess_pool:
            if color == "B":
                self._chess_pool[color] = BlackChess()
            elif color == "W":
                self._chess_pool[color] = WhiteChess()
        return self._chess_pool[color]

# ===================== 棋盘模块：原型模式+迭代器模式 =====================
class Board(Prototype):
    def __init__(self, size):
        self.size = size
        self.grid = [[None for _ in range(size)] for _ in range(size)]
    
    def clone(self):
        import copy
        new_board = Board(self.size)
        new_board.grid = [row.copy() for row in self.grid]
        return new_board
    
    def place_chess(self, x, y, chess):
        if not self.is_position_valid(x, y):
            return False
        if not self.is_position_empty(x, y):
            return False
        self.grid[x][y] = chess
        return True
    
    def remove_chess(self, x, y):
        if self.is_position_valid(x, y):
            self.grid[x][y] = None
    
    def get_chess(self, x, y):
        if self.is_position_valid(x, y):
            return self.grid[x][y]
        return None
    
    def is_position_valid(self, x, y):
        return 0 <= x < self.size and 0 <= y < self.size
    
    def is_position_empty(self, x, y):
        return self.grid[x][y] is None
    
    def get_iterator(self):
        return BoardPositionIterator(self)

class BoardPositionIterator(BoardIterator):
    def __init__(self, board):
        self.board = board
        self.current_x = 0
        self.current_y = 0
        self.size = board.size
    
    def has_next(self):
        return self.current_x < self.size
    
    def next(self):
        if not self.has_next():
            return None
        result = (self.current_x, self.current_y)
        self.current_y += 1
        if self.current_y >= self.size:
            self.current_y = 0
            self.current_x += 1
        return result

# ===================== 策略模式：围棋胜负判断 =====================
class AreaCountStrategy(WinJudgeStrategy):
    def judge_win(self, board, current_player):
        black_area = 0
        white_area = 0
        iterator = board.get_iterator()
        while iterator.has_next():
            x, y = iterator.next()
            chess = board.get_chess(x, y)
            if chess is None:
                continue
            if chess.get_color() == "B":
                black_area += 1
            else:
                white_area += 1
        komi = 3.75
        black_total = black_area
        white_total = white_area + komi
        if black_total > white_total:
            return True, "B"
        else:
            return True, "W"

class TerritoryCountStrategy(WinJudgeStrategy):
    def judge_win(self, board, current_player):
        return AreaCountStrategy().judge_win(board, current_player)

# ===================== 游戏模板：模板方法模式+观察者模式 =====================
class AbstractGame(Subject):
    def __init__(self):
        self.board = None
        self.current_player = "B"
        self.game_over = False
        self.winner = None
        self.observers = []
        self.history = []
        self.game_type = "abstract"
    
    def init_game(self, board_size):
        self.board = Board(board_size)
        self.current_player = "B"
        self.game_over = False
        self.winner = None
        self.history = []
        self.notify_observers()
    
    def play_move(self, x, y, is_pass=False):
        if self.game_over:
            return False, "游戏已结束，无法落子"
        if is_pass:
            return self._handle_pass()
        if not self.board.is_position_valid(x, y):
            return False, f"坐标({x},{y})超出棋盘范围，棋盘大小为{self.board.size}*{self.board.size}，坐标范围0-{self.board.size-1}"
        valid, msg = self._check_move_valid(x, y, self.current_player)
        if not valid:
            return False, msg
        self.history.append(self.board.clone())
        self.board.place_chess(x, y, ChessFlyweightFactory().get_chess(self.current_player))
        self._handle_after_move(x, y, self.current_player)
        game_end, winner = self._check_game_end()
        if game_end:
            self.game_over = True
            self.winner = winner
        else:
            self._switch_player()
        self.notify_observers()
        return True, f"{self._get_player_name(self.current_player)}在({x},{y})落子"
    
    def undo_move(self):
        if len(self.history) == 0:
            return False, "没有可悔棋的步骤"
        if self.game_over:
            return False, "游戏已结束，无法悔棋"
        self.board = self.history.pop()
        self._switch_player()
        self.notify_observers()
        return True, "悔棋完成，已恢复到上一步局面"
    
    def surrender(self):
        if self.game_over:
            return False, "游戏已结束，无法投子认负"
        self.game_over = True
        self.winner = "W" if self.current_player == "B" else "B"
        self.notify_observers()
        return True, f"{self._get_player_name(self.current_player)}投子认负，{self._get_player_name(self.winner)}获胜"
    
    def _switch_player(self):
        self.current_player = "W" if self.current_player == "B" else "B"
    
    def _get_player_name(self, color):
        return "黑方" if color == "B" else "白方"
    
    def attach(self, observer):
        self.observers.append(observer)
    
    def detach(self, observer):
        if observer in self.observers:
            self.observers.remove(observer)
    
    def notify_observers(self):
        for observer in self.observers:
            observer.update()
    
    def _handle_pass(self):
        return False, "当前游戏不支持虚着"
    
    def _check_move_valid(self, x, y, player):
        raise NotImplementedError("子类必须实现落子校验方法")
    
    def _handle_after_move(self, x, y, player):
        raise NotImplementedError("子类必须实现落子后处理方法")
    
    def _check_game_end(self):
        raise NotImplementedError("子类必须实现终局判断方法")

class GomokuGame(AbstractGame):
    def __init__(self):
        super().__init__()
        self.game_type = "gomoku"
    
    def _check_move_valid(self, x, y, player):
        if not self.board.is_position_empty(x, y):
            return False, f"位置({x},{y})已有棋子，无法落子"
        return True, "落子合法"
    
    def _handle_after_move(self, x, y, player):
        pass
    
    def _check_game_end(self):
        directions = [(1,0), (0,1), (1,1), (1,-1)]
        color = self.current_player
        size = self.board.size
        for dx, dy in directions:
            count = 1
            nx, ny = x + dx, y + dy
            while 0 <= nx < size and 0 <= ny < size:
                chess = self.board.get_chess(nx, ny)
                if chess and chess.get_color() == color:
                    count += 1
                    nx += dx
                    ny += dy
                else:
                    break
            nx, ny = x - dx, y - dy
            while 0 <= nx < size and 0 <= ny < size:
                chess = self.board.get_chess(nx, ny)
                if chess and chess.get_color() == color:
                    count += 1
                    nx -= dx
                    ny -= dy
                else:
                    break
            if count >= 5:
                return True, color
        iterator = self.board.get_iterator()
        is_full = True
        while iterator.has_next():
            x, y = iterator.next()
            if self.board.is_position_empty(x, y):
                is_full = False
                break
        if is_full:
            return True, "draw"
        return False, None

class GoGame(AbstractGame):
    def __init__(self):
        super().__init__()
        self.game_type = "go"
        self.win_strategy = AreaCountStrategy()
        self.pass_count = 0
    
    def set_win_strategy(self, strategy):
        self.win_strategy = strategy
    
    def _check_move_valid(self, x, y, player):
        if not self.board.is_position_empty(x, y):
            return False, f"位置({x},{y})已有棋子，无法落子"
        temp_board = self.board.clone()
        temp_board.place_chess(x, y, ChessFlyweightFactory().get_chess(player))
        opponent = "W" if player == "B" else "B"
        captured = self._capture_stones(temp_board, opponent)
        if not self._has_liberty(temp_board, x, y) and len(captured) == 0:
            return False, f"位置({x},{y})为禁着点，落子后无气且无法提子"
        return True, "落子合法"
    
    def _handle_after_move(self, x, y, player):
        opponent = "W" if player == "B" else "B"
        captured = self._capture_stones(self.board, opponent)
        if len(captured) > 0:
            for cx, cy in captured:
                self.board.remove_chess(cx, cy)
        self.pass_count = 0
    
    def _check_game_end(self):
        if self.pass_count >= 2:
            return self.win_strategy.judge_win(self.board, self.current_player)
        return False, None
    
    def _handle_pass(self):
        if self.game_over:
            return False, "游戏已结束，无法虚着"
        self.pass_count += 1
        self.history.append(self.board.clone())
        game_end, winner = self._check_game_end()
        if game_end:
            self.game_over = True
            self.winner = winner
        else:
            self._switch_player()
        self.notify_observers()
        return True, f"{self._get_player_name(self.current_player)}选择虚着"
    
    def _has_liberty(self, board, x, y):
        color = board.get_chess(x, y).get_color()
        visited = set()
        queue = [(x, y)]
        visited.add((x, y))
        directions = [(1,0), (-1,0), (0,1), (0,-1)]
        while queue:
            cx, cy = queue.pop(0)
            for dx, dy in directions:
                nx, ny = cx + dx, cy + dy
                if not board.is_position_valid(nx, ny):
                    continue
                if board.is_position_empty(nx, ny):
                    return True
                chess = board.get_chess(nx, ny)
                if chess.get_color() == color and (nx, ny) not in visited:
                    visited.add((nx, ny))
                    queue.append((nx, ny))
        return False
    
    def _capture_stones(self, board, opponent_color):
        captured = []
        visited = set()
        iterator = board.get_iterator()
        directions = [(1,0), (-1,0), (0,1), (0,-1)]
        while iterator.has_next():
            x, y = iterator.next()
            chess = board.get_chess(x, y)
            if chess and chess.get_color() == opponent_color and (x, y) not in visited:
                group = []
                queue = [(x, y)]
                visited.add((x, y))
                group.append((x, y))
                has_liberty = False
                while queue:
                    cx, cy = queue.pop(0)
                    for dx, dy in directions:
                        nx, ny = cx + dx, cy + dy
                        if not board.is_position_valid(nx, ny):
                            continue
                        if board.is_position_empty(nx, ny):
                            has_liberty = True
                        chess = board.get_chess(nx, ny)
                        if chess and chess.get_color() == opponent_color and (nx, ny) not in visited:
                            visited.add((nx, ny))
                            group.append((nx, ny))
                            queue.append((nx, ny))
                if not has_liberty:
                    captured.extend(group)
        return captured

# ===================== 工厂方法模式：游戏工厂 =====================
class GomokuGameFactory(GameFactory):
    def create_game(self):
        return GomokuGame()

class GoGameFactory(GameFactory):
    def create_game(self):
        return GoGame()

# ===================== 状态模式：游戏状态管理 =====================
class GameContext:
    def __init__(self, facade):
        self.current_state = None
        self.facade = facade
    
    def set_state(self, state):
        self.current_state = state
        self.current_state.set_context(self)
    
    def handle_command(self, cmd, params):
        if self.current_state is None:
            return False, "游戏状态未初始化"
        return self.current_state.handle_command(cmd, params)

class IdleState(GameState):
    def handle_command(self, cmd, params):
        valid_cmds = ["help", "exit", "type", "start", "load"]
        if cmd not in valid_cmds:
            return False, f"当前为空闲状态，仅支持指令：{','.join(valid_cmds)}"
        facade = self.context.facade
        if cmd == "type":
            if len(params) < 1:
                return False, "请指定游戏类型：gomoku(五子棋) 或 go(围棋)"
            return facade.select_game_type(params[0])
        elif cmd == "start":
            if len(params) < 1:
                return False, "请指定棋盘大小(8-19)"
            try:
                size = int(params[0])
                return facade.start_game(size)
            except ValueError:
                return False, "棋盘大小必须为整数"
        elif cmd == "load":
            if len(params) < 1:
                return False, "请指定存档文件路径"
            return facade.load_game(params[0])
        return True, ""

class PlayingState(GameState):
    def handle_command(self, cmd, params):
        valid_cmds = ["help", "exit", "play", "pass", "undo", "surrender", "restart", "save"]
        if cmd not in valid_cmds:
            return False, f"当前为游戏中状态，仅支持指令：{','.join(valid_cmds)}"
        facade = self.context.facade
        if cmd == "play":
            if len(params) < 2:
                return False, "请指定落子坐标，格式：play x y"
            try:
                x = int(params[0])
                y = int(params[1])
                return facade.play_move(x, y)
            except ValueError:
                return False, "坐标必须为整数"
        elif cmd == "pass":
            return facade.play_move(0, 0, is_pass=True)
        elif cmd == "undo":
            return facade.undo_move()
        elif cmd == "surrender":
            return facade.surrender()
        elif cmd == "restart":
            return facade.restart_game()
        elif cmd == "save":
            if len(params) < 1:
                return False, "请指定存档文件路径"
            return facade.save_game(params[0])
        return True, ""

class EndState(GameState):
    def handle_command(self, cmd, params):
        valid_cmds = ["help", "exit", "restart", "load"]
        if cmd not in valid_cmds:
            return False, f"当前为游戏结束状态，仅支持指令：{','.join(valid_cmds)}"
        facade = self.context.facade
        if cmd == "restart":
            return facade.restart_game()
        elif cmd == "load":
            if len(params) < 1:
                return False, "请指定存档文件路径"
            return facade.load_game(params[0])
        return True, ""

# ===================== 持久化模块：DAO =====================
class GameDAO:
    def save_game(self, game, file_path):
        import json
        try:
            data = {
                "game_type": game.game_type,
                "board_size": game.board.size,
                "current_player": game.current_player,
                "game_over": game.game_over,
                "winner": game.winner,
                "grid": []
            }
            iterator = game.board.get_iterator()
            grid = [[None for _ in range(game.board.size)] for _ in range(game.board.size)]
            while iterator.has_next():
                x, y = iterator.next()
                chess = game.board.get_chess(x, y)
                grid[x][y] = chess.get_color() if chess else None
            data["grid"] = grid
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            return True, f"存档已保存到{file_path}"
        except Exception as e:
            return False, f"存档失败：{str(e)}"
    
    def load_game(self, file_path):
        import json
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            factory = None
            if data["game_type"] == "gomoku":
                factory = GomokuGameFactory()
            elif data["game_type"] == "go":
                factory = GoGameFactory()
            else:
                return None, "无效的游戏类型"
            game = factory.create_game()
            game.init_game(data["board_size"])
            game.current_player = data["current_player"]
            game.game_over = data["game_over"]
            game.winner = data["winner"]
            chess_factory = ChessFlyweightFactory()
            for x in range(data["board_size"]):
                for y in range(data["board_size"]):
                    color = data["grid"][x][y]
                    if color:
                        game.board.place_chess(x, y, chess_factory.get_chess(color))
            return game, "存档加载成功"
        except Exception as e:
            return None, f"读档失败：{str(e)}"

# ===================== 外观模式：游戏外观 =====================
class GameFacade:
    def __init__(self):
        self.current_game = None
        self.game_factory = None
        self.dao = GameDAO()
        self.game_context = GameContext(self)
        self.game_context.set_state(IdleState())
        self.show_help = True
    
    def select_game_type(self, game_type):
        if game_type == "gomoku":
            self.game_factory = GomokuGameFactory()
            return True, "已选择五子棋游戏"
        elif game_type == "go":
            self.game_factory = GoGameFactory()
            return True, "已选择围棋游戏，默认采用数子法胜负判断"
        else:
            return False, "无效的游戏类型，仅支持gomoku(五子棋)和go(围棋)"
    
    def start_game(self, board_size):
        if self.game_factory is None:
            return False, "请先选择游戏类型"
        if not 8 <= board_size <= 19:
            return False, "棋盘大小必须在8-19之间"
        self.current_game = self.game_factory.create_game()
        self.current_game.init_game(board_size)
        self.game_context.set_state(PlayingState())
        return True, f"游戏已开始，棋盘大小{board_size}*{board_size}，黑方先行"
    
    def restart_game(self):
        if self.current_game is None:
            return False, "没有正在进行的游戏"
        size = self.current_game.board.size
        self.current_game.init_game(size)
        self.game_context.set_state(PlayingState())
        return True, "游戏已重新开始"
    
    def play_move(self, x, y, is_pass=False):
        if self.current_game is None:
            return False, "没有正在进行的游戏"
        success, msg = self.current_game.play_move(x, y, is_pass)
        if success and self.current_game.game_over:
            self.game_context.set_state(EndState())
        return success, msg
    
    def undo_move(self):
        if self.current_game is None:
            return False, "没有正在进行的游戏"
        return self.current_game.undo_move()
    
    def surrender(self):
        if self.current_game is None:
            return False, "没有正在进行的游戏"
        success, msg = self.current_game.surrender()
        if success:
            self.game_context.set_state(EndState())
        return success, msg
    
    def save_game(self, file_path):
        if self.current_game is None:
            return False, "没有正在进行的游戏"
        return self.dao.save_game(self.current_game, file_path)
    
    def load_game(self, file_path):
        game, msg = self.dao.load_game(file_path)
        if game is None:
            return False, msg
        self.current_game = game
        if game.game_type == "gomoku":
            self.game_factory = GomokuGameFactory()
        else:
            self.game_factory = GoGameFactory()
        if game.game_over:
            self.game_context.set_state(EndState())
        else:
            self.game_context.set_state(PlayingState())
        return True, msg
    
    def get_board_info(self):
        if self.current_game is None:
            return None
        return self.current_game.board
    
    def get_game_status(self):
        if self.current_game is None:
            return {
                "game_type": "未选择",
                "current_player": None,
                "game_over": True,
                "winner": None
            }
        return {
            "game_type": "五子棋" if self.current_game.game_type == "gomoku" else "围棋",
            "current_player": self.current_game.current_player,
            "game_over": self.current_game.game_over,
            "winner": self.current_game.winner
        }
    
    def handle_user_command(self, input_str):
        input_str = input_str.strip()
        if not input_str:
            return False, "请输入有效指令"
        parts = input_str.split()
        cmd = parts[0].lower()
        params = parts[1:]
        if cmd == "help":
            self.show_help = not self.show_help
            return True, "帮助信息已" + ("显示" if self.show_help else "隐藏")
        elif cmd == "exit":
            exit(0)
        return self.game_context.handle_command(cmd, params)

# ===================== 视图模块：控制台视图+观察者 =====================
class ConsoleView(Observer):
    def __init__(self, facade):
        self.game_facade = facade
        self.show_help = True
        if facade.current_game:
            facade.current_game.attach(self)
    
    def update(self):
        self.render_board()
        self.show_game_info()
    
    def render_board(self):
        board = self.game_facade.get_board_info()
        if board is None:
            return
        size = board.size
        print("===== 当前棋局 =====")
        header = "   " + " ".join([str(i) for i in range(size)])
        print(header)
        for i in range(size):
            row = [str(i)]
            for j in range(size):
                chess = board.get_chess(i, j)
                row.append(chess.render() if chess else "-")
            print(" ".join(row))
    
    def show_game_info(self):
        status = self.game_facade.get_game_status()
        if status["game_over"]:
            if status["winner"]:
                if status["winner"] == "draw":
                    print("[游戏结束] 棋盘已满，双方平局！")
                else:
                    winner = "黑方" if status["winner"] == "B" else "白方"
                    print(f"[游戏结束] {winner}获得胜利！")
            return
        player = "黑方(X)" if status["current_player"] == "B" else "白方(O)"
        print(f"当前游戏：{status['game_type']} | 当前回合：{player}")
    
    def show_help_info(self):
        if not self.game_facade.show_help:
            return
        print("===== 操作指令帮助 =====")
        print("基础指令：")
        print("  help          显示/隐藏帮助信息")
        print("  exit          退出程序")
        print("游戏选择与开局：")
        print("  type [gomoku/go]  选择游戏类型：gomoku=五子棋，go=围棋")
        print("  start [size]      开始游戏，size为棋盘大小(8-19)")
        print("  restart           重新开始当前游戏")
        print("对局操作：")
        print("  play [x] [y]      在(x,y)位置落子，坐标从0开始")
        print("  pass              围棋虚着，仅围棋对局可用")
        print("  undo              悔棋一步")
        print("  surrender         投子认负")
        print("存档操作：")
        print("  save [file_path]  保存当前局面到指定文件")
        print("  load [file_path]  从指定文件读取存档")
        print("========================")
    
    def parse_command(self, input_str):
        input_str = input_str.strip()
        if not input_str:
            return "", []
        parts = input_str.split()
        cmd = parts[0].lower()
        params = parts[1:]
        return cmd, params
    
    def run(self):
        print("===== 棋类对战平台 =====")
        print("输入help查看指令帮助，输入exit退出程序")
        self.show_help_info()
        while True:
            try:
                input_str = input("> ")
                success, msg = self.game_facade.handle_user_command(input_str)
                if msg:
                    prefix = "[成功]" if success else "[失败]"
                    print(f"{prefix} {msg}")
                cmd, _ = self.parse_command(input_str)
                if cmd in ["start", "restart", "load"] and success:
                    old_game = self.game_facade.current_game
                    if old_game:
                        old_game.attach(self)
                        self.update()
                self.show_help_info()
            except KeyboardInterrupt:
                print("\n程序退出")
                break
            except Exception as e:
                print(f"[错误] 程序异常：{str(e)}")

# ===================== 程序入口 =====================
if __name__ == "__main__":
    facade = GameFacade()
    view = ConsoleView(facade)
    view.run()