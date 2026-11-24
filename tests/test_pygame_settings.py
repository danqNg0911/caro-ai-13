import os
import unittest
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
from ui.pygame_ui import PygameUI, PARAM_CANCEL


class PygameSettingsTests(unittest.TestCase):
    def setUp(self):
        self.ui = PygameUI()
        self.ui.mode = 2

    def tearDown(self):
        pygame.quit()

    def click(self, position):
        self.ui.handle_event(pygame.event.Event(
            pygame.MOUSEBUTTONDOWN, button=1, pos=position))

    def edit(self, row, value):
        self.click((600, 235 + row * 55))
        self.ui.handle_event(pygame.event.Event(pygame.TEXTINPUT, text=value))

    def test_minimax_input_limits_and_toggle(self):
        self.ui.ai_choices[1] = "MiniMax + Alpha-Beta"
        self.ui.open_parameters(1)
        self.edit(0, "4")
        self.assertFalse(self.ui.save_parameters())
        self.assertEqual(self.ui.agent_settings[1]["MiniMax + Alpha-Beta"]["depth"], 2)
        self.edit(0, "3")
        self.click((600, 290))
        self.assertTrue(self.ui.save_parameters())
        settings = self.ui.agent_settings[1]["MiniMax + Alpha-Beta"]
        self.assertEqual(settings, dict(depth=3, use_alpha_beta=False))

    def test_mcts_limits_and_invalid_number(self):
        self.ui.ai_choices[1] = "MCTS + UCT"
        self.ui.open_parameters(1)
        for invalid in ("0", "701", "", "1.5"):
            self.ui.param_draft["iterations"] = invalid
            self.assertFalse(self.ui.save_parameters())
        self.edit(0, "700")
        self.edit(1, "0")
        self.assertFalse(self.ui.save_parameters())
        self.edit(1, "1,4")
        self.edit(2, "0")
        self.assertFalse(self.ui.save_parameters())
        self.edit(2, "2")
        self.click((600, 400))
        self.assertTrue(self.ui.save_parameters())
        settings = self.ui.agent_settings[1]["MCTS + UCT"]
        self.assertEqual(settings["iterations"], 700)
        self.assertEqual(settings["rollout_policy"], "random")

    def test_cancel_discards_draft(self):
        self.ui.ai_choices[2] = "MCTS + UCT"
        self.ui.open_parameters(2)
        self.edit(0, "500")
        self.click(PARAM_CANCEL.center)
        self.assertIsNone(self.ui.param_player)
        self.assertEqual(self.ui.agent_settings[2]["MCTS + UCT"]["iterations"], 300)

    def test_same_algorithm_uses_independent_player_settings(self):
        for p in (1, 2):
            self.ui.ai_choices[p] = "MiniMax + Alpha-Beta"
        self.ui.open_parameters(1)
        self.edit(0, "1")
        self.click((600, 290))
        self.ui.save_parameters()
        with patch.object(self.ui.controller, "save_log"):
            self.ui.start_game()
        self.assertEqual(self.ui.agents[1].depth, 1)
        self.assertFalse(self.ui.agents[1].use_alpha_beta)
        self.assertEqual(self.ui.agents[2].depth, 2)
        self.assertTrue(self.ui.agents[2].use_alpha_beta)
        self.assertIsNot(self.ui.agents[1], self.ui.agents[2])
        self.ui.open_parameters(1)
        self.assertIsNone(self.ui.param_player)

    def test_mcts_agent_receives_saved_parameters(self):
        self.ui.ai_choices[2] = "MCTS + UCT"
        self.ui.open_parameters(2)
        self.ui.param_draft.update(iterations="700", exploration_constant="2.0",
                                   candidate_radius="2", rollout_policy="random")
        self.assertTrue(self.ui.save_parameters())
        with patch.object(self.ui.controller, "save_log"):
            self.ui.start_game()
        agent = self.ui.agents[2]
        self.assertEqual((agent.iterations, agent.exploration_constant,
                          agent.candidate_radius, agent.rollout_policy),
                         (700, 2.0, 2, "random"))


if __name__ == "__main__":
    unittest.main()
