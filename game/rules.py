from game.state import BOARD_SIZE, WIN_LENGTH, GameState, Move


def create_initial_state(size: int = BOARD_SIZE, player1_mark: int = 1) -> GameState:
    if type(size) is not int or not 9 <= size <= 15:
        raise ValueError("Board size must be between 9 and 15.")
    if type(player1_mark) is not int or player1_mark not in (1, -1):
        raise ValueError("Player 1 mark must be 1 (X) or -1 (O).")
    return GameState(
        [[0] * size for _ in range(size)],
        current_player=1 if player1_mark == 1 else 2,
        player1_mark=player1_mark
    )


def get_legal_moves(state: GameState) -> list[Move]:
    if is_terminal(state):
        return []
    return [
        (r, c) for r in range(len(state.board)) for c in range(len(state.board))
        if state.board[r][c] == 0
    ]


def check_winner(state: GameState) -> int:
    for row in range(len(state.board)):
        for col in range(len(state.board)):
            player = state.board[row][col]
            if player == 0:
                continue
            for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
                count = 0
                r, c = row, col
                while (0 <= r < len(state.board) 
                       and 0 <= c < len(state.board)
                       and state.board[r][c] == player):
                    count += 1
                    if count >= WIN_LENGTH:
                        return 1 if player == state.player1_mark else 2
                    r, c = r + dr, c + dc
    return 0 if all(cell != 0 for row in state.board for cell in row) else -1


def is_terminal(state: GameState) -> bool:
    return state.winner != -1


def get_winning_cells(state: GameState) -> set[Move]:
    cells: set[Move] = set()
    if state.winner not in (1, 2):
        return cells
    mark = state.mark_for(state.winner)
    size = len(state.board)
    for row in range(size):
        for col in range(size):
            if state.board[row][col] != mark:
                continue
            for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
                r, c = row - dr, col - dc
                if (0 <= r < size and 0 <= c < size and state.board[r][c] == mark):
                    continue
                line = []
                r, c = row, col
                while (0 <= r < size and 0 <= c < size and state.board[r][c] == mark):
                    line.append((r, c))
                    r, c = r + dr, c + dc
                if len(line) >= WIN_LENGTH:
                    cells.update(line)
    return cells


def apply_move(state: GameState, move: Move) -> GameState:
    if is_terminal(state):
        raise ValueError("The game is over.")
    if (not isinstance(move, tuple) or len(move) != 2 or any(type(value) is not int for value in move)):
        raise ValueError("A move must be a (row, col) pair of integers.")
    row, col = move
    if not (0 <= row < len(state.board) and 0 <= col < len(state.board)):
        raise ValueError("The move is outside the board.")
    if state.board[row][col] != 0:
        raise ValueError("The cell is occupied.")
    board = [line[:] for line in state.board]
    board[row][col] = state.current_mark
    result = GameState(board, 
                       3 - state.current_player,
                       move_count=state.move_count + 1, 
                       last_move=move,
                       player1_mark=state.player1_mark
                       )
    result.winner = check_winner(result)
    return result
