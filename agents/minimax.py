from agents.base import Agent
from game.rules import apply_move, get_legal_moves, is_terminal
from game.state import GameState, Move, WIN_LENGTH

WIN_SCORE = 1_000_000_000_000
LINE_WEIGHTS = (0, 1, 10, 100, 10_000, 1_000_000)
DIRECTIONS = ((0, 1), (1, 0), (1, 1), (1, -1))


class MiniMaxAgent(Agent):
    def __init__(self, depth: int = 2) -> None:
        if type(depth) is not int or depth < 1:
            raise ValueError("Search depth must be a positive integer.")
        self.depth = depth

    def choose_move(self, state: GameState) -> Move:
        moves = self._candidate_moves(state)
        if not moves:
            raise ValueError("No legal moves available.")

        maximizing_mark = state.current_mark
        best_move = moves[0]
        best_score = float("-inf")
        alpha = float("-inf")
        beta = float("inf")

        for move in moves:
            next_state = apply_move(state, move)
            score = self._search(
                next_state, self.depth - 1, alpha, beta, maximizing_mark
            )
            if score > best_score:
                best_score = score
                best_move = move
            alpha = max(alpha, best_score)

        return best_move

    def _search(
        self,
        state: GameState,
        depth: int,
        alpha: float,
        beta: float,
        maximizing_mark: int,
    ) -> int | float:
        if is_terminal(state):
            if state.winner == 0:
                return 0
            winner_mark = state.mark_for(state.winner)
            if winner_mark == maximizing_mark:
                return WIN_SCORE + depth
            return -WIN_SCORE - depth
        if depth == 0:
            return self._evaluate(state, maximizing_mark)

        moves = self._candidate_moves(state)
        if not moves:
            return 0

        if state.current_mark == maximizing_mark:
            best_score = float("-inf")
            for move in moves:
                score = self._search(
                    apply_move(state, move), depth - 1, alpha, beta, maximizing_mark
                )
                best_score = max(best_score, score)
                alpha = max(alpha, best_score)
                if alpha >= beta:
                    break
            return best_score

        best_score = float("inf")
        for move in moves:
            score = self._search(
                apply_move(state, move), depth - 1, alpha, beta, maximizing_mark
            )
            best_score = min(best_score, score)
            beta = min(beta, best_score)
            if alpha >= beta:
                break
        return best_score

    @staticmethod
    def _candidate_moves(state: GameState) -> list[Move]:
        legal_moves = get_legal_moves(state)
        if not legal_moves:
            return []

        occupied = [
            (row, col)
            for row, line in enumerate(state.board)
            for col, mark in enumerate(line)
            if mark != 0
        ]
        if not occupied:
            center = len(state.board) // 2
            return [(center, center)]

        size = len(state.board)
        candidates: set[Move] = set()
        for row, col in occupied:
            for row_offset in (-1, 0, 1):
                for col_offset in (-1, 0, 1):
                    candidate = (row + row_offset, col + col_offset)
                    candidate_row, candidate_col = candidate
                    if (0 <= candidate_row < size and 0 <= candidate_col < size
                            and state.board[candidate_row][candidate_col] == 0):
                        candidates.add(candidate)

        nearby_moves = [move for move in legal_moves if move in candidates]
        return nearby_moves or legal_moves

    @staticmethod
    def _evaluate(state: GameState, maximizing_mark: int) -> int:
        size = len(state.board)
        score = 0
        for row in range(size):
            for col in range(size):
                for row_step, col_step in DIRECTIONS:
                    end_row = row + (WIN_LENGTH - 1) * row_step
                    end_col = col + (WIN_LENGTH - 1) * col_step
                    if not (0 <= end_row < size and 0 <= end_col < size):
                        continue

                    maximizing_count = 0
                    minimizing_count = 0
                    for offset in range(WIN_LENGTH):
                        mark = state.board[row + offset * row_step][col + offset * col_step]
                        if mark == maximizing_mark:
                            maximizing_count += 1
                        elif mark == -maximizing_mark:
                            minimizing_count += 1
                    if maximizing_count and minimizing_count:
                        continue
                    if not maximizing_count and not minimizing_count:
                        continue

                    own_count = maximizing_count or minimizing_count
                    line_score = LINE_WEIGHTS[own_count]
                    if own_count == WIN_LENGTH - 1:
                        before = (row - row_step, col - col_step)
                        after = (end_row + row_step, end_col + col_step)
                        open_ends = sum(
                            1 for r, c in (before, after)
                            if 0 <= r < size and 0 <= c < size
                            and state.board[r][c] == 0
                        )
                        line_score *= 1 + open_ends

                    score += line_score if maximizing_count else -line_score

        return score

# In the current flow, PygameUI.update_ai() calls RandomAgent.choose_move(), 
# measures the time, 
# then passes the move to GameController.play_move(). 
# RandomAgent picks from legal moves; 
# the game rules validate the move 
# and create the next state.

# To plug in MiniMax later, 
# import and instantiate it in the UI, 
# select the agent using ai_choices[current_player] in update_ai(), 
# and update can_start() to allow implemented agent types. 
# The UI currently hardcodes RandomAgent and prevents starting with non-Random choices.