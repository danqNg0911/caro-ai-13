from dataclasses import dataclass

BOARD_SIZE = 9
WIN_LENGTH = 5
Move = tuple[int, int]

@dataclass
class GameState:
    board: list[list[int]]
    current_player: int = 1
    winner: int = -1
    move_count: int = 0
    last_move: Move | None = None
    player1_mark: int = 1

    def mark_for(self, player: int) -> int:
        """Return the board mark (1=X, -1=O) for player 1 or 2."""
        return self.player1_mark if player == 1 else -self.player1_mark

    @property
    def current_mark(self) -> int:
        return self.mark_for(self.current_player)
