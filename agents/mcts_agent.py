from __future__ import annotations
import math
import random
from agents.base import Agent
from game.rules import apply_move, get_legal_moves, is_terminal
from game.state import GameState, Move

class MCTSNode:
    def __init__(
        self,
        state: GameState,
        parent: MCTSNode | None = None,
        move: Move | None = None,
    ) -> None:
        self.state = state
        self.parent = parent
        self.move = move
        self.children: list[MCTSNode] = []
        self.untried_moves: list[Move] = get_legal_moves(state)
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
    ) -> None:
        if type(iterations) is not int or iterations <= 0:
            raise ValueError("Iterations must be a positive integer.")
        if exploration_constant <= 0:
            raise ValueError("Exploration constant must be greater than zero.")
        self.iterations = iterations
        self.exploration_constant = exploration_constant
    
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

        root = MCTSNode(state)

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