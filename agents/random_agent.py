import random

from agents.base import Agent
from game.rules import get_legal_moves
from game.state import GameState, Move


class RandomAgent(Agent):
    def choose_move(self, state: GameState) -> Move:
        moves = get_legal_moves(state)
        if not moves:
            raise ValueError("No legal moves available.")
        return random.choice(moves)
