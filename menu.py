"""
Menu screens: Main Menu, Pause, Game Over, Victory.
Rendered at full 1280×720.
"""
import pygame
import math

from settings import (
    SCREEN_W, SCREEN_H,
    BLACK, WHITE, RED_ACCENT, DARK_RED, DARK_GRAY,
    YELLOW_ACCENT, GRAY, LIGHT_GRAY, CONCRETE_MID,
    STATE_PLAYING, STATE_MENU, STATE_GAME_OVER, STATE_WIN,
)

# ---------------------------------------------------------------------------
# Font helpers
# ---------------------------------------------------------------------------

_FONT_CACHE: dict = {}


def _font(size: int, bold: bool = False) -> pygame.font.Font:
    key = (size, bold)
    if key not in _FONT_CACHE:
        try:
            f = pygame.font.SysFont('courier', size, bold=bold)
        except Exception:
            f = pygame.font.Font(None, size)
        _FONT_CACHE[key] = f
    return _FONT_CACHE[key]


def _blit_centered(screen, surf, y):
    x = (SCREEN_W - surf.get_width()) // 2
    screen.blit(surf, (x, y))


def _text(txt, size, color, bold=False):
    return _font(size, bold).render(txt, True, color)


# ---------------------------------------------------------------------------
# Scanline / CRT overlay effect
# ---------------------------------------------------------------------------

_scanline_surf: pygame.Surface = None


def _get_scanline(w, h):
    global _scanline_surf
    if _scanline_surf is None or _scanline_surf.get_size() != (w, h):
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        for y in range(0, h, 2):
            pygame.draw.line(s, (0, 0, 0, 40), (0, y), (w, y))
        _scanline_surf = s
    return _scanline_surf


# ---------------------------------------------------------------------------
# Static "noise" background  (concrete-like)
# ---------------------------------------------------------------------------

def _draw_bg(screen, tick: int):
    screen.fill((18, 16, 14))
    # Grid lines
    for x in range(0, SCREEN_W, 64):
        pygame.draw.line(screen, (28, 26, 24), (x, 0), (x, SCREEN_H))
    for y in range(0, SCREEN_H, 64):
        pygame.draw.line(screen, (28, 26, 24), (0, y), (SCREEN_W, y))
    # Animated scan bar
    bar_y = (tick * 2) % SCREEN_H
    pygame.draw.rect(screen, (30, 28, 24), (0, bar_y, SCREEN_W, 3))


def _draw_logo(screen, y0: int, tick: int):
    """Draw the '1981' title with a flickering red glow."""
    pulse = 0.5 + 0.5 * math.sin(tick * 0.05)
    r = int(160 + pulse * 60)
    g = int(20 + pulse * 10)
    b = int(20)

    title = _text("1  9  8  1", 110, (r, g, b), bold=True)
    shadow = _text("1  9  8  1", 110, (30, 10, 10), bold=True)

    _blit_centered(screen, shadow, y0 + 4)
    _blit_centered(screen, title,  y0)

    sub = _text("STAN WOJENNY", 28, (140, 130, 110))
    _blit_centered(screen, sub, y0 + 120)


def _draw_separator(screen, y: int):
    pygame.draw.line(screen, (80, 70, 60), (80, y), (SCREEN_W - 80, y), 1)


# ---------------------------------------------------------------------------
# Menu class
# ---------------------------------------------------------------------------

class Menu:
    def __init__(self, game):
        self.game      = game
        self._selected = 0
        self._tick     = 0

        self._main_items = [
            ("NOWA GRA",       self._start_game),
            ("WYJDŹ",          self._quit),
        ]

    # ------------------------------------------------------------------
    def handle_event(self, event: pygame.event.Event):
        if self.game.state == STATE_MENU:
            self._handle_main(event)
        elif self.game.state == STATE_GAME_OVER:
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    self._restart()
                elif event.key == pygame.K_ESCAPE:
                    self.game.state = STATE_MENU
        elif self.game.state == STATE_WIN:
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_ESCAPE):
                    self.game.state = STATE_MENU

    def _handle_main(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_w):
                self._selected = (self._selected - 1) % len(self._main_items)
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self._selected = (self._selected + 1) % len(self._main_items)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self._main_items[self._selected][1]()

    # ------------------------------------------------------------------
    def render(self, screen: pygame.Surface):
        self._tick += 1
        state = self.game.state

        if state == STATE_MENU:
            self._render_main(screen)
        elif state == STATE_GAME_OVER:
            self._render_game_over(screen)
        elif state == STATE_WIN:
            self._render_win(screen)
        elif state == STATE_PLAYING:
            pass   # raycaster handles this

    # ------------------------------------------------------------------
    def render_pause(self, screen: pygame.Surface):
        """Overlay drawn on top of the game view during pause."""
        overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 140))
        screen.blit(overlay, (0, 0))

        y = SCREEN_H // 2 - 100
        _blit_centered(screen, _text("– PAUZA –", 56, WHITE, bold=True), y)
        y += 80
        _blit_centered(screen, _text("[ESC] POWRÓT DO GRY", 28, LIGHT_GRAY), y)
        y += 40
        _blit_centered(screen, _text("[Q]   MENU GŁÓWNE",   28, LIGHT_GRAY), y)

        # Handle Q in pause
        keys = pygame.key.get_pressed()
        if keys[pygame.K_q]:
            self.game.state = STATE_MENU
            pygame.event.set_grab(False)
            pygame.mouse.set_visible(True)

    # ------------------------------------------------------------------
    def _render_main(self, screen):
        _draw_bg(screen, self._tick)
        _draw_logo(screen, 100, self._tick)
        _draw_separator(screen, 260)

        # Menu items
        y = 290
        for i, (label, _) in enumerate(self._main_items):
            selected = (i == self._selected)
            color    = YELLOW_ACCENT if selected else LIGHT_GRAY
            prefix   = "▶  " if selected else "   "
            s = _text(prefix + label, 34, color, bold=selected)
            _blit_centered(screen, s, y)
            y += 54

        _draw_separator(screen, y + 10)

        # Controls
        ctrl_lines = [
            "WASD / STRZAŁKI — RUCH       MYSZ — OBRÓT",
            "E — DRZWI     1/2/3 — BROŃ   LPM — OGIEŃ",
            "ESC — PAUZA",
        ]
        yc = SCREEN_H - 100
        for line in ctrl_lines:
            _blit_centered(screen, _text(line, 16, GRAY), yc)
            yc += 22

        # CRT overlay
        screen.blit(_get_scanline(SCREEN_W, SCREEN_H), (0, 0))

    # ------------------------------------------------------------------
    def _render_game_over(self, screen):
        _draw_bg(screen, self._tick)

        y = 160
        _blit_centered(screen, _text("ZLIKWIDOWANY", 80, RED_ACCENT, bold=True), y)
        _blit_centered(screen, _text("AGENT UNIESZKODLIWIONY", 26, GRAY), y + 96)

        _draw_separator(screen, y + 140)

        score = getattr(self.game, 'player_score', 0)
        _blit_centered(screen, _text(f"WYNIK:  {score:06d}", 36, WHITE, bold=True), y + 170)

        _draw_separator(screen, y + 230)

        y2 = y + 270
        _blit_centered(screen, _text("[ENTER]  NOWA GRA", 28, YELLOW_ACCENT), y2)
        _blit_centered(screen, _text("[ESC]    MENU GŁÓWNE", 28, LIGHT_GRAY), y2 + 42)

        screen.blit(_get_scanline(SCREEN_W, SCREEN_H), (0, 0))

    # ------------------------------------------------------------------
    def _render_win(self, screen):
        _draw_bg(screen, self._tick)
        pulse = 0.5 + 0.5 * math.sin(self._tick * 0.06)

        y = 130
        g = int(120 + pulse * 80)
        _blit_centered(screen, _text("UCIECZKA UDANA", 72,
                                     (30, g, 30), bold=True), y)
        _blit_centered(screen, _text("OBIEKT 81 OPUSZCZONY", 28, GRAY), y + 88)
        _draw_separator(screen, y + 130)

        score = getattr(self.game, 'player_score', 0)
        _blit_centered(screen, _text(f"WYNIK KOŃCOWY:  {score:06d}", 40,
                                     YELLOW_ACCENT, bold=True), y + 160)

        _draw_separator(screen, y + 224)
        y2 = y + 264
        _blit_centered(screen, _text("DONOSY MELDUJCIE NA KOMENDZIE", 18, GRAY), y2)
        y2 += 50
        _blit_centered(screen, _text("[ENTER]  MENU GŁÓWNE", 28, LIGHT_GRAY), y2)

        screen.blit(_get_scanline(SCREEN_W, SCREEN_H), (0, 0))

    # ------------------------------------------------------------------
    def _start_game(self):
        self.game.new_game()

    def _restart(self):
        self.game.new_game()

    def _quit(self):
        self.game.running = False
