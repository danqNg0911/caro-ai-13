import math
import os
from time import perf_counter

import pygame

from agents.base import AGENT_TYPES, GAME_MODES
from agents.mcts_agent import MCTSAgent
from agents.minimax import MiniMaxAgent
from agents.random_agent import RandomAgent
from game.controller import GameController
from game.rules import get_winning_cells, is_terminal

BACKGROUND = (244, 245, 247)
INK = (39, 46, 58)
MUTED = (85, 94, 108)
RED = (151, 51, 58)
BLUE = (42, 83, 137)
BOARD = (239, 222, 192)
GRID = (196, 175, 145)
WIN_HIGHLIGHT = (178, 218, 166)
BOARD_RECT = pygame.Rect(62, 132, 540, 540)
SIZE_SELECT = pygame.Rect(740, 155, 274, 32)
MODE_BUTTONS = [pygame.Rect(660, 220, 140, 34), pygame.Rect(808, 220, 120, 34), pygame.Rect(936, 220, 78, 34)]
MARK_BUTTONS = [pygame.Rect(820 + i * 100, 270, 94, 32) for i in range(2)]
AI_BUTTONS = [pygame.Rect(660, 375 + i * 52, 262, 34) for i in range(2)]
PARAM_BUTTONS = [pygame.Rect(930, 375 + i * 52, 84, 34) for i in range(2)]
PARAM_POPUP = pygame.Rect(285, 125, 530, 440)
PARAM_SAVE = pygame.Rect(665, 515, 125, 32)
PARAM_CANCEL = pygame.Rect(525, 515, 125, 32)
# key, label, type, minimum, maximum. Các giới hạn này chỉ áp dụng cho giao diện.
PARAM_FIELDS = {
    "MiniMax + Alpha-Beta": [
        ("depth", "Depth (1-3)", int, 1, 3),
        ("use_alpha_beta", "Alpha-Beta", bool, None, None),
    ],
    "MCTS + UCT": [
        ("iterations", "Iterations (1-700)", int, 1, 700),
        ("exploration_constant", "Exploration c (>0)", float, 0, None),
        ("candidate_radius", "Radius (1-15)", int, 1, 15),
        ("rollout_policy", "Rollout", str, None, None),
    ],
}
START_GAME = pygame.Rect(660, 559, 354, 46)
NEW_GAME = pygame.Rect(660, 615, 354, 42)
HISTORY_BUTTON = pygame.Rect(934, 531, 80, 25)
HISTORY_POPUP = pygame.Rect(115, 80, 870, 560)
HISTORY_CLOSE = pygame.Rect(900, 95, 66, 30)
HISTORY_UP = pygame.Rect(760, 590, 60, 28)
HISTORY_DOWN = pygame.Rect(830, 590, 60, 28)
HISTORY_ROWS = 14


class PygameUI:
    def __init__(self) -> None:
        os.environ.setdefault("SDL_WINDOWS_DPI_AWARENESS", "permonitorv2")
        pygame.init()
        self.screen = pygame.display.set_mode((1100, 720))
        pygame.display.set_caption("Caro AI")
        self.font = pygame.font.Font(None, 24)
        self.small = pygame.font.Font(None, 21)
        self.title = pygame.font.Font(None, 40)
        self.bold = pygame.font.Font(None, 28)
        self.controller = GameController()
        self.phase = "SETUP"
        self.size = 9
        self.mode = 0
        self.player1_mark = 1
        self.ai_choices = {1: "Random", 2: "Random"}
        # Mỗi người chơi có tham số riêng, kể cả khi cùng dùng một thuật toán.
        self.agent_settings = {p: {
            "MiniMax + Alpha-Beta": dict(depth=2, use_alpha_beta=True),
            "MCTS + UCT": dict(iterations=300, exploration_constant=1.4,
                               candidate_radius=1, rollout_policy="heuristic"),
        } for p in (1, 2)}
        self.agents = {}
        self.param_player = None
        self.param_draft = {}
        self.param_focus = None
        self.param_select_all = False
        self.param_error = ""
        self.last_ai_ms: float | None = None
        self.next_ai_tick = 0
        self.show_history = False
        self.history_offset = 0

    def is_ai(self, player: int) -> bool:
        return self.mode == 2 or (self.mode == 1 and player == 2)

    def can_start(self) -> bool:
        return all(self.ai_choices[p] in AGENT_TYPES[1:] for p in (1, 2) if self.is_ai(p))

    def open_parameters(self, player: int) -> None:
        algorithm = self.ai_choices[player]
        if self.phase != "SETUP" or not self.is_ai(player) or algorithm not in PARAM_FIELDS:
            return
        self.param_player = player
        self.param_draft = {key: str(value) if type(value) in (int, float) else value
                            for key, value in self.agent_settings[player][algorithm].items()}
        self.param_focus = None
        self.param_error = ""

    def save_parameters(self) -> bool:
        algorithm = self.ai_choices[self.param_player]
        settings = {}
        for key, label, kind, minimum, maximum in PARAM_FIELDS[algorithm]:
            value = self.param_draft[key]
            if kind in (int, float):
                try:
                    value = kind(value)
                    valid = math.isfinite(value) and value >= minimum
                    if kind is float:
                        valid = valid and value > 0
                    if maximum is not None:
                        valid = valid and value <= maximum
                    if not valid:
                        raise ValueError
                except (ValueError, OverflowError):
                    self.param_error = f"Invalid value: {label}"
                    self.param_focus = key
                    self.param_select_all = True
                    return False
            settings[key] = value
        self.agent_settings[self.param_player][algorithm] = settings
        self.param_player = None
        return True

    def handle_parameter_event(self, event: pygame.event.Event) -> None:
        fields = PARAM_FIELDS[self.ai_choices[self.param_player]]
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.param_player = None
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.save_parameters()
            elif event.key == pygame.K_TAB:
                numeric = [key for key, _, kind, _, _ in fields if kind in (int, float)]
                step = -1 if event.mod & pygame.KMOD_SHIFT else 1
                index = numeric.index(self.param_focus) if self.param_focus in numeric else (-1 if step == 1 else 0)
                self.param_focus = numeric[(index + step) % len(numeric)]
                self.param_select_all = True
            elif self.param_focus is not None:
                if event.key == pygame.K_a and event.mod & pygame.KMOD_CTRL:
                    self.param_select_all = True
                elif event.key in (pygame.K_BACKSPACE, pygame.K_DELETE):
                    value = self.param_draft[self.param_focus]
                    self.param_draft[self.param_focus] = "" if self.param_select_all else value[:-1]
                    self.param_select_all = False
                    self.param_error = ""
        elif event.type == pygame.TEXTINPUT and self.param_focus is not None:
            text = event.text.replace(",", ".")
            if text and all(char in "0123456789.-" for char in text):
                value = "" if self.param_select_all else self.param_draft[self.param_focus]
                self.param_draft[self.param_focus] = (value + text)[:12]
                self.param_select_all = False
                self.param_error = ""
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if PARAM_CANCEL.collidepoint(event.pos):
                self.param_player = None
                return
            if PARAM_SAVE.collidepoint(event.pos):
                self.save_parameters()
                return
            self.param_focus = None
            for index, (key, _, kind, _, _) in enumerate(fields):
                rect = pygame.Rect(580, 220 + index * 55, 210, 36)
                if rect.collidepoint(event.pos):
                    if kind is bool:
                        self.param_draft[key] = not self.param_draft[key]
                    elif kind is str:
                        self.param_draft[key] = ("random" if self.param_draft[key] == "heuristic"
                                                 else "heuristic")
                    else:
                        self.param_focus = key
                        self.param_select_all = True
                    self.param_error = ""
                    break

    def current_player_id(self) -> int:
        return self.controller.state.current_player

    def text(self, text: str, position: tuple[int, int],
             color: tuple[int, int, int] = INK,
             font: pygame.font.Font | None = None) -> None:
        self.screen.blit((font or self.font).render(text, True, color), position)

    def button(self, rect: pygame.Rect, label: str, enabled: bool = True,
               selected: bool = False) -> None:
        color = BLUE if selected else (232, 236, 242)
        if not enabled:
            color = (224, 228, 235) if selected else (241, 242, 244)
        pygame.draw.rect(self.screen, color, rect, border_radius=8)
        rendered = self.small.render(label, True,
                                    (255, 255, 255) if selected and enabled else
                                    (INK if enabled else MUTED))
        self.screen.blit(rendered, rendered.get_rect(center=rect.center))

    def start_game(self) -> None:
        if self.phase != "SETUP" or not self.can_start():
            return
        factories = {"Random": RandomAgent, "MiniMax + Alpha-Beta": MiniMaxAgent,
                     "MCTS + UCT": MCTSAgent}
        self.agents = {p: factories[self.ai_choices[p]](
            **self.agent_settings[p].get(self.ai_choices[p], {}))
            for p in (1, 2) if self.is_ai(p)}
        self.controller.new_game(self.size, self.player1_mark)
        self.controller.save_log()
        self.phase = "PLAYING"
        self.last_ai_ms = None
        self.next_ai_tick = pygame.time.get_ticks() + 300

    def handle_event(self, event: pygame.event.Event) -> None:
        if self.param_player is not None:
            self.handle_parameter_event(event)
            return
        if self.show_history:
            max_offset = max(0, self.controller.state.move_count - HISTORY_ROWS)
            if event.type == pygame.MOUSEWHEEL:
                self.history_offset = max(0, min(max_offset, self.history_offset - event.y))
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.show_history = False
                elif event.key in (pygame.K_UP, pygame.K_DOWN):
                    step = -1 if event.key == pygame.K_UP else 1
                    self.history_offset = max(0, min(max_offset, self.history_offset + step))
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if HISTORY_CLOSE.collidepoint(event.pos):
                    self.show_history = False
                elif HISTORY_UP.collidepoint(event.pos):
                    self.history_offset = max(0, self.history_offset - 1)
                elif HISTORY_DOWN.collidepoint(event.pos):
                    self.history_offset = min(max_offset, self.history_offset + 1)
            return
        if event.type == pygame.MOUSEWHEEL and self.phase == "SETUP":
            if SIZE_SELECT.collidepoint(pygame.mouse.get_pos()):
                self.size = max(9, min(15, self.size + event.y))
            return
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return
        pos = event.pos
        if (self.phase == "PLAYING" and self.controller.state.move_count
                and HISTORY_BUTTON.collidepoint(pos)):
            self.show_history = True
            self.history_offset = 0
            return
        if NEW_GAME.collidepoint(pos):
            self.controller.new_game(self.size, self.player1_mark)
            self.phase = "SETUP"
            self.last_ai_ms = None
            return
        if START_GAME.collidepoint(pos):
            self.start_game()
            return
        if self.phase == "SETUP":
            if SIZE_SELECT.collidepoint(pos):
                # Click either arrow, or scroll over the field.
                step = -1 if pos[0] < SIZE_SELECT.centerx else 1
                self.size = max(9, min(15, self.size + step))
            for i, rect in enumerate(MODE_BUTTONS):
                if rect.collidepoint(pos):
                    self.mode = i
            for i, rect in enumerate(MARK_BUTTONS):
                if rect.collidepoint(pos):
                    self.player1_mark = 1 if i == 0 else -1
            for p, rect in enumerate(AI_BUTTONS, start=1):
                if self.is_ai(p) and rect.collidepoint(pos):
                    choices = AGENT_TYPES[1:]
                    index = choices.index(self.ai_choices[p])
                    self.ai_choices[p] = choices[(index + 1) % len(choices)]
                if PARAM_BUTTONS[p - 1].collidepoint(pos):
                    self.open_parameters(p)
            return
        if BOARD_RECT.collidepoint(pos) and not self.is_ai(self.current_player_id()):
            x, y = pos
            # Integer mapping also handles sizes that do not divide 558 evenly.
            col = ((x - BOARD_RECT.x + 1) * self.size - 1) // BOARD_RECT.width
            row = ((y - BOARD_RECT.y + 1) * self.size - 1) // BOARD_RECT.height
            if self.controller.human_move((row, col)):
                self.controller.save_log()
                self.next_ai_tick = pygame.time.get_ticks() + 300

    def update_ai(self) -> None:
        state = self.controller.state
        if (self.phase != "PLAYING" or is_terminal(state)
                or not self.is_ai(self.current_player_id())
                or pygame.time.get_ticks() < self.next_ai_tick):
            return
        start = perf_counter()
        agent_name = self.ai_choices[self.current_player_id()]
        agent = self.agents[self.current_player_id()]
        decision = agent.choose_move_with_stats(state)
        self.last_ai_ms = (perf_counter() - start) * 1000
        if self.controller.play_move(
            decision.move,
            agent=agent_name,
            depth=decision.depth,
            time_ms=self.last_ai_ms,
            nodes_traversed=decision.nodes_traversed,
        ):
            self.controller.save_log()
        self.next_ai_tick = pygame.time.get_ticks() + 300

    def draw_board(self) -> None:
        pygame.draw.rect(self.screen, (255, 255, 255), (30, 100, 590, 590), border_radius=16)
        pygame.draw.rect(self.screen, BOARD, BOARD_RECT, border_radius=8)
        if self.phase == "SETUP":
            self.text("Configure the game, then press Start Game.", (125, 380), MUTED)
            return
        state = self.controller.state
        winning_cells = get_winning_cells(state)
        for i in range(self.size):
            start = i * BOARD_RECT.width // self.size
            end = (i + 1) * BOARD_RECT.width // self.size
            center = (start + end) // 2
            label = self.small.render(str(i), True, MUTED)
            self.screen.blit(label, label.get_rect(center=(BOARD_RECT.x + center, BOARD_RECT.y - 13)))
            self.screen.blit(label, label.get_rect(center=(BOARD_RECT.x - 17, BOARD_RECT.y + center)))
        for row in range(self.size):
            for col in range(self.size):
                left = BOARD_RECT.x + col * BOARD_RECT.width // self.size
                top = BOARD_RECT.y + row * BOARD_RECT.height // self.size
                right = BOARD_RECT.x + (col + 1) * BOARD_RECT.width // self.size
                bottom = BOARD_RECT.y + (row + 1) * BOARD_RECT.height // self.size
                rect = pygame.Rect(left, top, right - left, bottom - top)
                if (row, col) in winning_cells:
                    pygame.draw.rect(self.screen, WIN_HIGHLIGHT, rect.inflate(-3, -3))
                elif state.last_move == (row, col):
                    pygame.draw.rect(self.screen, (248, 237, 205), rect.inflate(-3, -3))
                cx, cy = rect.center
                radius = rect.width // 3
                if state.board[row][col] == 1:
                    pygame.draw.line(self.screen, RED, (cx-radius, cy-radius), (cx+radius, cy+radius), 3)
                    pygame.draw.line(self.screen, RED, (cx+radius, cy-radius), (cx-radius, cy+radius), 3)
                elif state.board[row][col] == -1:
                    pygame.draw.circle(self.screen, BLUE, rect.center, radius, 3)
        for i in range(1, self.size):
            x = BOARD_RECT.x + i * BOARD_RECT.width // self.size
            y = BOARD_RECT.y + i * BOARD_RECT.height // self.size
            pygame.draw.line(self.screen, GRID, (x, BOARD_RECT.top), (x, BOARD_RECT.bottom-1))
            pygame.draw.line(self.screen, GRID, (BOARD_RECT.left, y), (BOARD_RECT.right-1, y))

    def draw(self) -> None:
        self.screen.fill(BACKGROUND)
        self.text("CARO GAME", (40, 24), font=self.title)
        board_label = f"{self.size} x {self.size}" if self.phase == "PLAYING" else "_ x _"
        self.text(f"Board ({board_label})", (42, 70), MUTED)
        self.text(self.phase, (490, 70), BLUE)
        self.draw_board()
        pygame.draw.rect(self.screen, (255, 255, 255), (640, 100, 394, 590), border_radius=16)
        setup = self.phase == "SETUP"
        self.text("Game setup", (660, 117), font=self.bold)
        self.text("Board", (660, 162))
        self.button(SIZE_SELECT, f"<     {self.size} x {self.size}     >", setup)
        self.text("MODE", (660, 197), MUTED, self.small)
        for i, rect in enumerate(MODE_BUTTONS):
            self.button(rect, GAME_MODES[i], setup, self.mode == i)
        self.text("Player 1", (660, 277))
        for i, rect in enumerate(MARK_BUTTONS):
            self.button(rect, "X" if i == 0 else "O", setup, self.player1_mark == (1 if i == 0 else -1))
        p2_mark = "O" if self.player1_mark == 1 else "X"
        self.text(f"Player 2: {p2_mark}", (660, 317))
        self.text("AI" if self.is_ai(2) else "Human", (770, 317), MUTED, self.small)
        self.text("AI" if self.is_ai(1) else "Human", (740, 277), MUTED, self.small)
        first_player = 1 if self.player1_mark == 1 else 2
        first_label = f"Player {first_player} goes first"
        self.text(first_label, (1014 - self.small.size(first_label)[0], 317), BLUE, self.small)
        if self.mode:
            self.text("AI SETTINGS (click to change)", (660, 350), MUTED, self.small)
            for p, rect in enumerate(AI_BUTTONS, start=1):
                if self.is_ai(p):
                    mark = self.player1_mark if p == 1 else -self.player1_mark
                    label = f"Player {p} ({'X' if mark == 1 else 'O'}): {self.ai_choices[p]}"
                    self.button(rect, label, setup)
                    self.button(PARAM_BUTTONS[p - 1], "Params", setup and
                                self.ai_choices[p] in PARAM_FIELDS)
            pygame.draw.rect(self.screen, (241, 242, 244), (660, 465, 354, 30), border_radius=6)
            label = "Params: edit before Start Game"
            self.text(label, (670, 473), MUTED, self.small)
        state = self.controller.state
        color = RED if state.current_mark == 1 else BLUE
        self.text(self.controller.status, (660, 507), color, self.bold)
        count = state.move_count if not setup else 0
        self.text(f"Moves: {count}/{self.size*self.size}", (660, 538), MUTED, self.small)
        timing = "-" if self.last_ai_ms is None else f"{self.last_ai_ms:.2f} ms"
        self.text(f"AI time: {timing}", (785, 538), MUTED, self.small)
        if not setup and state.move_count:
            self.button(HISTORY_BUTTON, "History")
        self.button(START_GAME, "Start Game", setup and self.can_start(), setup and self.can_start())
        self.button(NEW_GAME, "New Game", True)
        if self.show_history:
            self.draw_history()
        if self.param_player is not None:
            self.draw_parameters()

    def draw_parameters(self) -> None:
        overlay = pygame.Surface(self.screen.get_size(), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 130))
        self.screen.blit(overlay, (0, 0))
        pygame.draw.rect(self.screen, (255, 255, 255), PARAM_POPUP, border_radius=14)
        algorithm = self.ai_choices[self.param_player]
        self.text(f"Player {self.param_player} - {algorithm}", (310, 148), font=self.bold)
        self.text("Click a number to type. Click a switch to toggle.", (310, 182), MUTED, self.small)
        for index, (key, label, kind, _, _) in enumerate(PARAM_FIELDS[algorithm]):
            y = 220 + index * 55
            rect = pygame.Rect(580, y, 210, 36)
            self.text(label, (310, y + 10))
            value = self.param_draft[key]
            if kind is bool:
                self.button(rect, "ON" if value else "OFF", selected=value)
            elif kind is str:
                self.button(rect, "Heuristic" if value == "heuristic" else "Random",
                            selected=value == "heuristic")
            else:
                active = self.param_focus == key
                pygame.draw.rect(self.screen, (232, 236, 242), rect, border_radius=6)
                pygame.draw.rect(self.screen, BLUE if active else GRID, rect, 2, border_radius=6)
                if active and self.param_select_all and value:
                    pygame.draw.rect(self.screen, (190, 212, 243),
                                     (rect.x + 8, rect.y + 7, self.font.size(value)[0], 23))
                self.text(value + ("|" if active and not self.param_select_all else ""),
                          (rect.x + 8, rect.y + 9))
        self.text(self.param_error, (310, 460), RED, self.small)
        self.text("Enter: save   Esc: cancel   Tab: next field", (310, 487), MUTED, self.small)
        self.button(PARAM_CANCEL, "Cancel")
        self.button(PARAM_SAVE, "Save", selected=True)

    def draw_history(self) -> None:
        overlay = pygame.Surface(self.screen.get_size(), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 130))
        self.screen.blit(overlay, (0, 0))
        pygame.draw.rect(self.screen, (255, 255, 255), HISTORY_POPUP, border_radius=14)
        self.text("Move log", (135, 100), font=self.bold)
        self.button(HISTORY_CLOSE, "Close")
        columns = (
            ("Move", 135), ("Player", 190), ("Chosen (row, col)", 290),
            ("Agent", 430), ("Depth", 625), ("Time ms", 690), ("Nodes", 800),
        )
        for label, x in columns:
            self.text(label, (x, 145), MUTED, self.small)
        entries = self.controller.move_log[
            self.history_offset:self.history_offset + HISTORY_ROWS
        ]
        for index, entry in enumerate(entries):
            y = 178 + index * 26
            values = (
                (str(entry.move_number), 135),
                (f"P{entry.player} / {entry.mark}", 190),
                (f"({entry.move[0]}, {entry.move[1]})", 290),
                (entry.agent, 430),
                ("N/A" if entry.depth is None else str(entry.depth), 625),
                ("N/A" if entry.time_ms is None else f"{entry.time_ms:.2f}", 690),
                ("N/A" if entry.nodes_traversed is None else str(entry.nodes_traversed), 800),
            )
            color = RED if entry.mark == "X" else BLUE
            for value, x in values:
                self.text(value, (x, y), color, self.small)
        total = len(self.controller.move_log)
        first = self.history_offset + 1 if total else 0
        self.text(f"{first}-{min(total, self.history_offset + HISTORY_ROWS)} / {total}  |  Scroll to view",
                  (135, 595), MUTED, self.small)
        self.button(HISTORY_UP, "Up", self.history_offset > 0)
        self.button(HISTORY_DOWN, "Down", self.history_offset + HISTORY_ROWS < total)

    def run(self) -> None:
        clock = pygame.time.Clock()
        running = True
        try:
            while running:
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        running = False
                    else:
                        self.handle_event(event)
                self.update_ai()
                self.draw()
                pygame.display.flip()
                clock.tick(60)
        finally:
            pygame.quit()
