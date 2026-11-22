import unittest
from agents.mcts_agent import (
    MCTSAgent,
    MCTSNode,
    _moves_creating_open_four,
    get_candidate_moves,
)
from game.rules import apply_move, create_initial_state, get_legal_moves


class MCTSAgentTests(unittest.TestCase):
    @staticmethod
    def play_moves(state, moves):
        for move in moves:
            state = apply_move(state, move)
        return state

    def test_choose_move_returns_legal_move(self):
        state = create_initial_state()
        original_board = [row[:] for row in state.board]

        agent = MCTSAgent(
            iterations=5,
            exploration_constant=1.4,
        )
        move = agent.choose_move(state)

        self.assertIn(move, get_legal_moves(state))
        self.assertEqual(state.board, original_board)

    def test_backpropagation_uses_player_just_moved(self):
        root_state = create_initial_state()
        root = MCTSNode(root_state)

        child_state = apply_move(root_state, (0, 0))
        child = MCTSNode(
            state=child_state,
            parent=root,
            move=(0, 0),
        )

        agent = MCTSAgent(iterations=1)
        agent._backpropagate(child, winner=1)

        self.assertEqual(child.player_just_moved, 1)
        self.assertEqual(child.visits, 1)
        self.assertEqual(child.total_reward, 1.0)

        self.assertEqual(root.visits, 1)
        self.assertEqual(root.total_reward, 0.0)

    def test_draw_reward(self):
        root = MCTSNode(create_initial_state())
        agent = MCTSAgent(iterations=1)

        agent._backpropagate(root, winner=0)

        self.assertEqual(root.visits, 1)
        self.assertEqual(root.total_reward, 0.5)

    def test_empty_board_uses_center_as_only_candidate(self):
        state = create_initial_state()

        self.assertEqual(get_candidate_moves(state), [(4, 4)])
        self.assertEqual(MCTSAgent(iterations=1).choose_move(state), (4, 4))

    def test_candidate_moves_stay_near_existing_stones(self):
        state = apply_move(create_initial_state(), (4, 4))
        candidates = get_candidate_moves(state, radius=2)

        self.assertEqual(len(candidates), 24)
        self.assertTrue(all(max(abs(row - 4), abs(col - 4)) <= 2
                            for row, col in candidates))
        self.assertNotIn((4, 4), candidates)

    def test_choose_immediate_winning_move_before_search(self):
        state = self.play_moves(
            create_initial_state(),
            [(0, 0), (8, 0), (0, 1), (8, 2),
             (0, 2), (7, 0), (0, 3), (7, 2)],
        )

        self.assertEqual(MCTSAgent(iterations=1).choose_move(state), (0, 4))

    def test_block_opponents_immediate_winning_move_before_search(self):
        state = self.play_moves(
            create_initial_state(),
            [(8, 0), (0, 0), (8, 2), (0, 1),
             (7, 0), (0, 2), (7, 2), (0, 3)],
        )

        self.assertEqual(MCTSAgent(iterations=1).choose_move(state), (0, 4))

    def test_immediate_win_when_player_one_uses_o(self):
        state = self.play_moves(
            create_initial_state(player1_mark=-1),
            [(8, 0), (0, 0), (8, 2), (0, 1), (7, 0),
             (0, 2), (7, 2), (0, 3), (6, 0)],
        )

        self.assertEqual(state.current_player, 1)
        self.assertEqual(MCTSAgent(iterations=1).choose_move(state), (0, 4))

    def test_prioritize_blocking_dangerous_open_three(self):
        state = self.play_moves(
            create_initial_state(),
            [(8, 0), (4, 3), (8, 2), (4, 4), (7, 0), (4, 5)],
        )
        expected_blocks = {(4, 2), (4, 6)}

        self.assertEqual(
            set(_moves_creating_open_four(state, player=2)),
            expected_blocks,
        )
        self.assertIn(
            MCTSAgent(iterations=1).choose_move(state),
            expected_blocks,
        )

    def test_block_broken_three_that_can_create_open_four(self):
        state = self.play_moves(
            create_initial_state(),
            [(8, 0), (4, 2), (8, 2), (4, 3), (7, 0), (4, 5)],
        )

        self.assertEqual(
            _moves_creating_open_four(state, player=2),
            [(4, 4)],
        )
        self.assertEqual(MCTSAgent(iterations=1).choose_move(state), (4, 4))

    def test_fully_blocked_three_is_not_treated_as_dangerous(self):
        state = self.play_moves(
            create_initial_state(),
            [(4, 2), (4, 3), (4, 6), (4, 4), (8, 0), (4, 5)],
        )

        self.assertEqual(_moves_creating_open_four(state, player=2), [])

    def test_invalid_parameters(self):
        with self.assertRaises(ValueError):
            MCTSAgent(iterations=0)

        with self.assertRaises(ValueError):
            MCTSAgent(iterations=-1)

        with self.assertRaises(ValueError):
            MCTSAgent(exploration_constant=0)

        with self.assertRaises(ValueError):
            MCTSAgent(exploration_constant=-1)

        with self.assertRaises(ValueError):
            MCTSAgent(candidate_radius=0)


if __name__ == "__main__":
    unittest.main()
