from game.rules import apply_move, create_initial_state
from game.state import GameState, Move


class GameController:
    def __init__(self) -> None:
        self.state = create_initial_state()
        self.history: list[GameState] = []

    def human_move(self, move: Move) -> bool:
        return self.play_move(move)

    def play_move(self, move: Move) -> bool:
        try:
            next_state = apply_move(self.state, move)
        except ValueError:
            return False
        self.history.append(self.state)
        self.state = next_state
        return True

    def new_game(self, size: int = 9, player1_mark: int = 1) -> None:
        self.state = create_initial_state(size, player1_mark)
        self.history.clear()

    @property
    def status(self) -> str:
        if self.state.winner in (1, 2):
            mark = self.state.mark_for(self.state.winner)
            return f"{'X' if mark == 1 else 'O'} wins!"
        if self.state.winner == 0:
            return "Draw - board is full"
        return f"{'X' if self.state.current_mark == 1 else 'O'} to move"
