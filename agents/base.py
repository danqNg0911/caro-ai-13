from abc import ABC, abstractmethod
from dataclasses import dataclass

from game.state import GameState, Move

AGENT_TYPES = ("Human", "Random", "MiniMax + Alpha-Beta", "MCTS + UCT")
GAME_MODES = ("Human vs Human", "Human vs AI", "AI vs AI")
MCTS_ITERATIONS = (100, 300, 500)
EXPLORATION_CONSTANTS = (0.5, 1.0, 1.4, 2.0)


@dataclass
class AgentConfig:
    agent_type: str = "Human"
    depth: int = 2
    iterations: int = 100
    exploration_constant: float = 1.4


class Agent(ABC):
    @abstractmethod
    def choose_move(self, state: GameState) -> Move:
        raise NotImplementedError
