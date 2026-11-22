from __future__ import annotations
import math
import random
from agents.base import Agent
from game.rules import apply_move, get_legal_moves, is_terminal
from game.state import WIN_LENGTH, GameState, Move


def _is_winning_move(state: GameState, move: Move, player: int) -> bool:
    """Check a hypothetical move without copying or mutating the board."""
    row, col = move
    if state.board[row][col] != 0:
        return False

    mark = state.mark_for(player)
    size = len(state.board)
    for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
        count = 1
        for direction in (-1, 1):
            r = row + dr * direction
            c = col + dc * direction
            while (
                0 <= r < size
                and 0 <= c < size
                and state.board[r][c] == mark
            ):
                count += 1
                r += dr * direction
                c += dc * direction
        if count >= WIN_LENGTH:
            return True
    return False


def _immediate_winning_moves(
    state: GameState,
    player: int,
    legal_moves: list[Move] | None = None,
) -> list[Move]:
    moves = legal_moves if legal_moves is not None else get_legal_moves(state)
    return [move for move in moves if _is_winning_move(state, move, player)]


def _line_profile_after_move(
    state: GameState,
    move: Move,
    player: int,
    dr: int,
    dc: int,
) -> tuple[int, int]:
    """Return contiguous length and open ends after a hypothetical move."""
    row, col = move
    mark = state.mark_for(player)
    size = len(state.board)
    length = 1
    open_ends = 0

    for direction in (-1, 1):
        r = row + dr * direction
        c = col + dc * direction
        while 0 <= r < size and 0 <= c < size and state.board[r][c] == mark:
            length += 1
            r += dr * direction
            c += dc * direction
        if 0 <= r < size and 0 <= c < size and state.board[r][c] == 0:
            open_ends += 1

    return length, open_ends


def _moves_creating_open_four(
    state: GameState,
    player: int,
    legal_moves: list[Move] | None = None,
) -> list[Move]:
    """Find moves that turn a dangerous three into a four with an open end."""
    moves = legal_moves if legal_moves is not None else get_legal_moves(state)
    forcing_moves: list[Move] = []
    for move in moves:
        for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
            length, open_ends = _line_profile_after_move(
                state, move, player, dr, dc
            )
            if length == WIN_LENGTH - 1 and open_ends > 0:
                forcing_moves.append(move)
                break
    return forcing_moves


def get_candidate_moves(state: GameState, radius: int = 2) -> list[Move]:
    """Return tactical and nearby moves used only for tree expansion."""
    if type(radius) is not int or radius < 1:
        raise ValueError("Candidate radius must be a positive integer.")

    legal_moves = get_legal_moves(state)
    if not legal_moves:
        return []

    size = len(state.board)
    occupied = [
        (row, col)
        for row in range(size)
        for col in range(size)
        if state.board[row][col] != 0
    ]
    if not occupied:
        center = (size // 2, size // 2)
        return [center] if center in legal_moves else [legal_moves[0]]

    candidates: set[Move] = set()
    for row, col in occupied:
        for candidate_row in range(max(0, row - radius), min(size, row + radius + 1)):
            for candidate_col in range(max(0, col - radius), min(size, col + radius + 1)):
                if state.board[candidate_row][candidate_col] == 0:
                    candidates.add((candidate_row, candidate_col))

    # Never remove an immediate win or block even if the candidate policy changes.
    candidates.update(_immediate_winning_moves(state, state.current_player, legal_moves))
    candidates.update(_immediate_winning_moves(state, 3 - state.current_player, legal_moves))

    return sorted(candidates) if candidates else legal_moves

class MCTSNode:
    def __init__(
        self,
        state: GameState,
        parent: MCTSNode | None = None,
        move: Move | None = None,
        candidate_radius: int = 1,
        candidate_moves: list[Move] | None = None,
    ) -> None:
        self.state = state
        self.parent = parent
        self.move = move
        self.candidate_radius = candidate_radius
        self.children: list[MCTSNode] = []
        self.untried_moves = (
            list(candidate_moves)
            if candidate_moves is not None
            else get_candidate_moves(state, candidate_radius)
        )
        self.visits = 0
        self.total_reward = 0.0

        # apply_move() luôn đổi current_player sang người kế tiếp.
        # Vì vậy đây là người vừa đánh để tạo ra node này.
        self.player_just_moved = 3 - state.current_player
    @property
    def is_fully_expanded(self) -> bool:
        return len(self.untried_moves) == 0

class MCTSAgent(Agent):
    def __init__(
        self,
        iterations: int = 10000,
        exploration_constant: float = 1.4,
        candidate_radius: int = 1,
    ) -> None:
        if type(iterations) is not int or iterations <= 0:
            raise ValueError("Iterations must be a positive integer.")
        if exploration_constant <= 0:
            raise ValueError("Exploration constant must be greater than zero.")
        if type(candidate_radius) is not int or candidate_radius < 1:
            raise ValueError("Candidate radius must be a positive integer.")
        self.iterations = iterations
        self.exploration_constant = exploration_constant
        self.candidate_radius = candidate_radius
    
    def _select_child(self, node: MCTSNode) -> MCTSNode:
        def uct_value(child: MCTSNode) -> float:
            if child.visits == 0:
                return float("inf")
            exploitation = child.total_reward / child.visits
            exploration = self.exploration_constant * math.sqrt(
                math.log(max(1, node.visits)) / child.visits
            )
            return exploitation + exploration
        return max(node.children, key=uct_value)

    def _expand(self, node: MCTSNode) -> MCTSNode:
        move_index = random.randrange(len(node.untried_moves))
        move = node.untried_moves.pop(move_index)
        child_state = apply_move(node.state, move)
        child = MCTSNode(
            state=child_state,
            parent=node,
            move=move,
            candidate_radius=node.candidate_radius,
        )
        node.children.append(child)
        return child

    def _rollout(self, state: GameState) -> int:
        rollout_state = state
        while not is_terminal(rollout_state):
            legal_moves = get_legal_moves(rollout_state)
            move = random.choice(legal_moves)
            rollout_state = apply_move(rollout_state, move)
        return rollout_state.winner
    
    def _backpropagate(self, node: MCTSNode, winner: int) -> None:
        while node is not None:
            node.visits += 1
            if winner == 0:
                node.total_reward += 0.5
            elif winner == node.player_just_moved:
                node.total_reward += 1.0
            node = node.parent
    
    def choose_move(self, state: GameState) -> Move:
        legal_moves = get_legal_moves(state)

        if not legal_moves:
            raise ValueError("No legal moves available.")

        if len(legal_moves) == 1:
            return legal_moves[0]

        winning_moves = _immediate_winning_moves(
            state, state.current_player, legal_moves
        )
        if winning_moves:
            return winning_moves[0]

        blocking_moves = _immediate_winning_moves(
            state, 3 - state.current_player, legal_moves
        )
        if blocking_moves:
            return blocking_moves[0]

        # Keep MCTS/UCT and random rollout, but restrict the root to moves that
        # stop the opponent from turning a dangerous three into an open four.
        dangerous_three_blocks = _moves_creating_open_four(
            state, 3 - state.current_player, legal_moves
        )
        root = MCTSNode(
            state,
            candidate_radius=self.candidate_radius,
            candidate_moves=dangerous_three_blocks or None,
        )

        for _ in range(self.iterations):
            node = root

            # 1. Selection:
            # Đi xuống bằng UCT khi node đã expansion hết.
            while (
                not is_terminal(node.state)
                and node.is_fully_expanded
                and node.children
            ):
                node = self._select_child(node)

            # 2. Expansion:
            # Nếu chưa terminal và còn nước chưa thử, mở một child.
            if not is_terminal(node.state) and node.untried_moves:
                node = self._expand(node)

            # 3. Simulation/Rollout:
            winner = self._rollout(node.state)

            # 4. Backpropagation:
            self._backpropagate(node, winner)

        # Chọn nước được thăm nhiều nhất, không chọn UCT lớn nhất.
        best_child = max(root.children, key=lambda child: child.visits)

        if best_child.move is None:
            raise RuntimeError("MCTS selected a child without a move.")

        return best_child.move
