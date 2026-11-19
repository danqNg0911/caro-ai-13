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
AI_BUTTONS = [pygame.Rect(660, 375 + i * 52, 354, 34) for i in range(2)]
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
        self.agents = {
            "Random": RandomAgent(),
            "MCTS + UCT": MCTSAgent(
                iterations=100,
                exploration_constant=1.4,
            ),
            "MiniMax + Alpha-Beta": MiniMaxAgent(),
        }
        self.last_ai_ms: float | None = None
        self.next_ai_tick = 0
        self.show_history = False
        self.history_offset = 0

    def is_ai(self, player: int) -> bool:
        return self.mode == 2 or (self.mode == 1 and player == 2)

    def can_start(self) -> bool:
        return all(self.ai_choices[p] in self.agents for p in (1, 2) if self.is_ai(p))
        # return all(self.ai_choices[p] == "Random" for p in (1, 2) if self.is_ai(p))
        return all(self.ai_choices[p] in self.ai_agents for p in (1, 2) if self.is_ai(p))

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
        self.controller.new_game(self.size, self.player1_mark)
        self.controller.save_log()
        self.phase = "PLAYING"
        self.last_ai_ms = None
        self.next_ai_tick = pygame.time.get_ticks() + 300

    def handle_event(self, event: pygame.event.Event) -> None:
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
                    # choices = AGENT_TYPES[1:]
                    choices = tuple(name for name in AGENT_TYPES[1:] if name in self.ai_agents)
                    index = choices.index(self.ai_choices[p])
                    self.ai_choices[p] = choices[(index + 1) % len(choices)]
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
        agent = self.agents[agent_name]
        move = agent.choose_move(state)
        agent_name = self.ai_choices[self.current_player_id()]
        agent = self.ai_agents[agent_name]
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
            pygame.draw.rect(self.screen, (241, 242, 244), (660, 465, 354, 30), border_radius=6)
            label = "Parameters: reserved" if self.can_start() else "Selected algorithm is not implemented"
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
