import unittest
from agents.mcts_agent import MCTSAgent, MCTSNode
from game.rules import apply_move, create_initial_state, get_legal_moves


class MCTSAgentTests(unittest.TestCase):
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

    def test_invalid_parameters(self):
        with self.assertRaises(ValueError):
            MCTSAgent(iterations=0)

        with self.assertRaises(ValueError):
            MCTSAgent(iterations=-1)

        with self.assertRaises(ValueError):
            MCTSAgent(exploration_constant=0)

        with self.assertRaises(ValueError):
            MCTSAgent(exploration_constant=-1)


if __name__ == "__main__":
    unittest.main()