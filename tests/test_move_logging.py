import json
import tempfile
import unittest
from pathlib import Path

from agents.minimax import MiniMaxAgent
from game.controller import GameController
from game.rules import create_initial_state


class MoveLoggingTests(unittest.TestCase):
    def test_minimax_reports_depth_and_traversed_nodes(self):
        decision = MiniMaxAgent(depth=1).choose_move_with_stats(
            create_initial_state()
        )

        self.assertEqual(decision.move, (4, 4))
        self.assertEqual(decision.depth, 1)
        self.assertEqual(decision.nodes_traversed, 2)

    def test_game_log_is_saved_and_reset_for_each_game(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_directory = Path(temporary_directory)
            controller = GameController()
            controller.new_game()
            first_log = controller.save_log(log_directory)

            self.assertTrue(controller.human_move((0, 0)))
            self.assertTrue(
                controller.play_move(
                    (0, 1),
                    agent="MiniMax + Alpha-Beta",
                    depth=2,
                    time_ms=1.25,
                    nodes_traversed=17,
                )
            )
            controller.save_log(log_directory)

            payload = json.loads(first_log.read_text(encoding="utf-8"))
            self.assertEqual(payload["board_size"], 9)
            self.assertFalse(payload["completed"])
            self.assertEqual(len(payload["moves"]), 2)
            self.assertEqual(payload["moves"][0]["move"], [0, 0])
            self.assertIsNone(payload["moves"][0]["depth"])
            self.assertEqual(payload["moves"][1]["depth"], 2)
            self.assertEqual(payload["moves"][1]["time_ms"], 1.25)
            self.assertEqual(payload["moves"][1]["nodes_traversed"], 17)

            controller.new_game()
            second_log = controller.save_log(log_directory)
            self.assertNotEqual(first_log, second_log)
            self.assertEqual(json.loads(second_log.read_text())["moves"], [])
            self.assertEqual(len(json.loads(first_log.read_text())["moves"]), 2)


if __name__ == "__main__":
    unittest.main()
