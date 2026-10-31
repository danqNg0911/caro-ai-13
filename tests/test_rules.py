import unittest

from game.controller import GameController
from game.rules import (apply_move, check_winner, create_initial_state,
                        get_legal_moves, get_winning_cells, is_terminal)
from game.state import GameState


class RulesTests(unittest.TestCase):
    def test_player_ids_and_swapped_marks(self):
        for mark in (1, -1):
            state = create_initial_state(player1_mark=mark)
            self.assertEqual(state.winner, -1)
            self.assertEqual(state.current_player, 1 if mark == 1 else 2)
            self.assertEqual(state.current_mark, 1)
            first = apply_move(state, (0, 0))
            self.assertEqual(first.current_player, 3 - state.current_player)
            self.assertEqual(first.current_mark, -1)
            for player in (1, 2):
                controller = GameController()
                controller.new_game(9, mark)
                controller.state.current_player = player
                for col in range(4):
                    controller.state.board[0][col] = controller.state.mark_for(player)
                self.assertTrue(controller.play_move((0, 4)))
                self.assertEqual(controller.state.winner, player)
                self.assertTrue(is_terminal(controller.state))
                self.assertEqual(get_winning_cells(controller.state), {(0, c) for c in range(5)})
                self.assertFalse(controller.play_move((8, 8)))
        with self.assertRaises(ValueError):
            create_initial_state(player1_mark=2)

    def test_winning_cells(self):
        self.assertEqual(get_winning_cells(create_initial_state()), set())
        for size in (9, 15):
            for player in (1, -1):
                for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
                    for length in (5, 6):
                        with self.subTest(size=size, player=player,
                                          direction=(dr, dc), length=length):
                            state = create_initial_state(size)
                            expected = {(1 + i * dr, 7 + i * dc)
                                        for i in range(length)} if dc == -1 else {
                                            (1 + i * dr, 1 + i * dc)
                                            for i in range(length)}
                            for r, c in expected:
                                state.board[r][c] = player
                            state.board[-1][0] = player
                            state.winner = 1 if player == 1 else 2
                            self.assertEqual(get_winning_cells(state), expected)

    def test_variable_board_sizes(self):
        for size in range(9, 16):
            with self.subTest(size=size):
                state = create_initial_state(size)
                self.assertEqual(len(get_legal_moves(state)), size * size)
                result = apply_move(state, (size - 1, size - 1))
                self.assertEqual(result.board[-1][-1], 1)
                self.assertEqual(state.board[-1][-1], 0)
                for col in range(size - 5, size - 1):
                    state.board[-1][col] = 1
                self.assertEqual(apply_move(state, (size - 1, size - 1)).winner, 1)
                with self.assertRaises(ValueError):
                    apply_move(state, (size, 0))
                controller = GameController()
                controller.new_game(size)
                self.assertEqual(len(controller.state.board), size)
        for size in (8, 16, 9.5):
            with self.assertRaises(ValueError):
                create_initial_state(size)

    def test_random_agent(self):
        from agents.random_agent import RandomAgent
        state = create_initial_state(15)
        original = [row[:] for row in state.board]
        move = RandomAgent().choose_move(state)
        self.assertIn(move, get_legal_moves(state))
        self.assertEqual(state.board, original)
        state.winner = 0
        with self.assertRaises(ValueError):
            RandomAgent().choose_move(state)

    def test_initial_state(self):
        state = create_initial_state()
        self.assertEqual(state.board, [[0] * 9 for _ in range(9)])
        self.assertEqual(state.current_player, 1)
        self.assertEqual(len(get_legal_moves(state)), 81)
        self.assertFalse(is_terminal(state))
        self.assertEqual(state.move_count, 0)
        self.assertIsNone(state.last_move)

    def test_turns_and_immutability(self):
        initial = create_initial_state()
        first = apply_move(initial, (2, 3))
        second = apply_move(first, (3, 4))
        self.assertEqual(initial, create_initial_state())
        self.assertIsNot(first.board[0], initial.board[0])
        self.assertEqual(first.board[2][3], 1)
        self.assertEqual(first.current_player, 2)
        self.assertEqual(first.move_count, 1)
        self.assertEqual(first.last_move, (2, 3))
        self.assertEqual(second.board[3][4], -1)
        self.assertEqual(second.current_player, 1)
        self.assertEqual(first.board[3][4], 0)

    def test_invalid_moves(self):
        state = apply_move(create_initial_state(), (0, 0))
        for move in ((0, 0), (-1, 0), (0, -1), (9, 0), (0, 9), (1.5, 0)):
            with self.subTest(move=move), self.assertRaises(ValueError):
                apply_move(state, move)

    def test_wins_all_directions_and_players(self):
        for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
            for player in (1, -1):
                with self.subTest(direction=(dr, dc), player=player):
                    state = create_initial_state()
                    state.current_player = 1 if player == 1 else 2
                    start_col = 6 if dc == -1 else 1
                    for i in range(4):
                        state.board[1 + i * dr][start_col + i * dc] = player
                    state.move_count = 4
                    result = apply_move(state, (1 + 4 * dr, start_col + 4 * dc))
                    self.assertEqual(result.winner, 1 if player == 1 else 2)
                    self.assertTrue(is_terminal(result))
                    self.assertEqual(get_legal_moves(result), [])
                    with self.assertRaises(ValueError):
                        apply_move(result, (8, 8))

    def test_more_than_five_and_blocked_ends(self):
        state = create_initial_state()
        state.board[4] = [-1, 1, 1, 0, 1, 1, 1, -1, 0]
        result = apply_move(state, (4, 3))
        self.assertEqual(result.winner, 1)

    def test_draw(self):
        board = [[1 if (r + 2 * c) % 4 < 2 else -1 for c in range(9)]
                 for r in range(9)]
        player = board[8][8]
        board[8][8] = 0
        state = GameState(board, current_player=1 if player == 1 else 2, move_count=80)
        self.assertEqual(check_winner(state), -1)
        result = apply_move(state, (8, 8))
        self.assertEqual(result.winner, 0)
        self.assertTrue(is_terminal(result))
        self.assertEqual(get_legal_moves(result), [])
        with self.assertRaises(ValueError):
            apply_move(result, (0, 0))

    def test_history_and_reset(self):
        controller = GameController()
        controller.human_move((0, 0))
        previous = controller.state
        controller.human_move((0, 1))
        self.assertFalse(controller.human_move((0, 1)))
        self.assertEqual(len(controller.history), 2)
        self.assertEqual(controller.history, [create_initial_state(), previous])
        controller.new_game()
        self.assertEqual(controller.state, create_initial_state())
        self.assertEqual(controller.history, [])


if __name__ == "__main__":
    unittest.main()
