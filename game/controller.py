import json
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from game.rules import apply_move, create_initial_state
from game.state import GameState, Move

LOG_DIRECTORY = Path(__file__).resolve().parents[1] / "logs"


@dataclass(frozen=True)
class MoveLogEntry:
    move_number: int
    player: int
    mark: str
    move: Move
    agent: str
    depth: int | None
    time_ms: float | None
    nodes_traversed: int | None


class GameController:
    def __init__(self) -> None:
        self.state = create_initial_state()
        self.history: list[GameState] = []
        self.move_log: list[MoveLogEntry] = []
        self._reset_log_metadata()

    def human_move(self, move: Move) -> bool:
        return self.play_move(move)

    def play_move(
        self,
        move: Move,
        *,
        agent: str = "Human",
        depth: int | None = None,
        time_ms: float | None = None,
        nodes_traversed: int | None = None,
    ) -> bool:
        player = self.state.current_player
        mark = self.state.current_mark
        try:
            next_state = apply_move(self.state, move)
        except ValueError:
            return False
        self.history.append(self.state)
        self.state = next_state
        self.move_log.append(
            MoveLogEntry(
                move_number=next_state.move_count,
                player=player,
                mark="X" if mark == 1 else "O",
                move=move,
                agent=agent,
                depth=depth,
                time_ms=time_ms,
                nodes_traversed=nodes_traversed,
            )
        )
        return True

    def new_game(self, size: int = 9, player1_mark: int = 1) -> None:
        self.state = create_initial_state(size, player1_mark)
        self.history.clear()
        self.move_log.clear()
        self._reset_log_metadata()

    def _reset_log_metadata(self) -> None:
        self.game_id = uuid4().hex
        self.started_at = datetime.now().astimezone().isoformat(timespec="seconds")
        self.log_path: Path | None = None

    def save_log(self, log_directory: Path = LOG_DIRECTORY) -> Path:
        log_directory.mkdir(parents=True, exist_ok=True)
        if self.log_path is None:
            timestamp = datetime.now().astimezone().strftime("%Y%m%d_%H%M%S")
            self.log_path = log_directory / f"game_{timestamp}_{self.game_id}.json"

        payload = {
            "game_id": self.game_id,
            "started_at": self.started_at,
            "board_size": len(self.state.board),
            "player1_mark": "X" if self.state.player1_mark == 1 else "O",
            "completed": self.state.winner != -1,
            "winner": None if self.state.winner == -1 else self.state.winner,
            "status": self.status,
            "moves": [asdict(entry) for entry in self.move_log],
        }
        self.log_path.write_text(
            json.dumps(payload, indent=2) + "\n",
            encoding="utf-8",
        )
        return self.log_path

    @property
    def status(self) -> str:
        if self.state.winner in (1, 2):
            mark = self.state.mark_for(self.state.winner)
            return f"{'X' if mark == 1 else 'O'} wins!"
        if self.state.winner == 0:
            return "Draw - board is full"
        return f"{'X' if self.state.current_mark == 1 else 'O'} to move"
