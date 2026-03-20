"""
HUD — health bar, ammo counter, keys, weapon name, minimap, messages.
Rendered directly onto the 1280×720 screen surface (not on the 320×180 render buffer).
The bottom 36 px strip is the HUD bar; minimap is top-right corner.
"""
import math
import pygame

from settings import (
    SCREEN_W, SCREEN_H,
    BLACK, WHITE, RED_ACCENT, DARK_RED, DARK_GRAY,
    YELLOW_ACCENT, GRAY, LIGHT_GRAY, CONCRETE_MID,
    MAP_W, MAP_H, MINIMAP_SIZE, MINIMAP_TILE,
)

_FONT_CACHE: dict = {}


def _font(size: int, bold: bool = False) -> pygame.font.Font:
    key = (size, bold)
    if key not in _FONT_CACHE:
        try:
            # Prefer a monospace system font for the retro look
            f = pygame.font.SysFont('courier', size, bold=bold)
        except Exception:
            f = pygame.font.Font(None, size)
        _FONT_CACHE[key] = f
    return _FONT_CACHE[key]


class HUD:
    def __init__(self, game):
        self.game = game
        self._message      = ''
        self._message_timer = 0.0   # seconds remaining
        self._clock_ref    = None

    # ------------------------------------------------------------------
    def show_message(self, text: str, duration: float = 2.0):
        self._message       = text
        self._message_timer = duration * 60   # convert to frames

    # ------------------------------------------------------------------
    def render(self, screen: pygame.Surface):
        p = self.game.player
        w = SCREEN_W

        # ── HUD bar (bottom strip) ───────────────────────────────────
        BAR_Y  = SCREEN_H - 36
        BAR_H  = 36
        bar_rect = pygame.Rect(0, BAR_Y, w, BAR_H)
        pygame.draw.rect(screen, (22, 20, 18), bar_rect)
        pygame.draw.line(screen, (60, 55, 50), (0, BAR_Y), (w, BAR_Y), 2)

        # Health bar
        hp_pct  = max(0, p.health) / p.max_health
        hp_col  = _health_color(hp_pct)
        bar_w   = 200
        pygame.draw.rect(screen, (40, 35, 30), (10, BAR_Y + 8, bar_w, 18))
        pygame.draw.rect(screen, hp_col,      (10, BAR_Y + 8, int(bar_w * hp_pct), 18))
        pygame.draw.rect(screen, GRAY,        (10, BAR_Y + 8, bar_w, 18), 1)

        hp_surf = _font(16, bold=True).render(f"HP {p.health:03d}", True, WHITE)
        screen.blit(hp_surf, (220, BAR_Y + 10))

        # Weapon + ammo
        weapon = p.current_weapon
        wname  = _font(15, bold=True).render(weapon.name, True, YELLOW_ACCENT)
        screen.blit(wname, (340, BAR_Y + 4))
        ammo_surf = _font(20, bold=True).render(f"{weapon.ammo:03d}", True, WHITE)
        screen.blit(ammo_surf, (340, BAR_Y + 18))

        # Keys
        _draw_keys(screen, p.keys, 500, BAR_Y + 8)

        # Score
        score = getattr(self.game, 'player_score', 0)
        sc_surf = _font(14).render(f"SCORE: {score:06d}", True, LIGHT_GRAY)
        screen.blit(sc_surf, (w - sc_surf.get_width() - 10, BAR_Y + 4))

        # Enemies remaining
        alive = sum(1 for e in self.game.enemies if not e.is_dead())
        en_surf = _font(12).render(f"WROGOWIE: {alive}", True, GRAY)
        screen.blit(en_surf, (w - en_surf.get_width() - 10, BAR_Y + 20))

        # ── Pain flash overlay ───────────────────────────────────────
        if p.pain_flash > 0:
            alpha = min(180, p.pain_flash * 22)
            flash = pygame.Surface((w, SCREEN_H - BAR_H), pygame.SRCALPHA)
            flash.fill((180, 20, 20, alpha))
            screen.blit(flash, (0, 0))

        # ── Crosshair ───────────────────────────────────────────────
        cx = w // 2
        cy = (SCREEN_H - BAR_H) // 2
        pygame.draw.line(screen, (200, 200, 200), (cx - 8, cy), (cx + 8, cy), 1)
        pygame.draw.line(screen, (200, 200, 200), (cx, cy - 8), (cx, cy + 8), 1)
        pygame.draw.circle(screen, (180, 180, 180), (cx, cy), 4, 1)

        # ── Minimap ──────────────────────────────────────────────────
        _draw_minimap(screen, self.game)

        # ── HUD message ─────────────────────────────────────────────
        if self._message_timer > 0:
            self._message_timer -= 1
            alpha = min(255, int(self._message_timer * 8))
            msg_surf = _font(20, bold=True).render(self._message, True, YELLOW_ACCENT)
            bx = (w - msg_surf.get_width()) // 2
            by = 20
            # Shadow
            shadow = _font(20, bold=True).render(self._message, True, BLACK)
            screen.blit(shadow, (bx + 2, by + 2))
            screen.blit(msg_surf, (bx, by))

        # ── Weapon sprite (bottom centre) ───────────────────────────
        _draw_weapon(screen, p, SCREEN_H - BAR_H)

    # ------------------------------------------------------------------
    def update(self):
        pass   # timer decremented in render()


# ---------------------------------------------------------------------------
# Sub-draw helpers
# ---------------------------------------------------------------------------

def _health_color(pct: float):
    if pct > 0.6:
        return (30, 170, 30)
    elif pct > 0.3:
        return (180, 140, 20)
    else:
        return (180, 25, 25)


def _draw_keys(screen, keys: set, x: int, y: int):
    colors = {'red': (200, 30, 30), 'yellow': (210, 180, 20)}
    for i, (name, col) in enumerate(colors.items()):
        kx = x + i * 30
        if name in keys:
            pygame.draw.rect(screen, col, (kx, y, 20, 20))
            pygame.draw.rect(screen, WHITE, (kx, y, 20, 20), 1)
            txt = _font(11, bold=True).render(name[0].upper(), True, WHITE)
            screen.blit(txt, (kx + 5, y + 4))
        else:
            pygame.draw.rect(screen, (40, 38, 35), (kx, y, 20, 20))
            pygame.draw.rect(screen, (70, 65, 60), (kx, y, 20, 20), 1)


def _draw_minimap(screen: pygame.Surface, game):
    mm_x = SCREEN_W - MINIMAP_SIZE - 8
    mm_y = 8
    TILE = MINIMAP_TILE
    gm   = game.map

    # Background
    pygame.draw.rect(screen, (10, 10, 10), (mm_x - 2, mm_y - 2,
                                             MINIMAP_SIZE + 4, MINIMAP_SIZE + 4))

    # Map tiles
    visible_w = MINIMAP_SIZE // TILE
    visible_h = MINIMAP_SIZE // TILE
    px, py    = int(game.player.pos_x), int(game.player.pos_y)
    off_x     = px - visible_w // 2
    off_y     = py - visible_h // 2

    for row in range(visible_h):
        for col in range(visible_w):
            mx = off_x + col
            my = off_y + row
            tile = gm.get_tile(mx, my)
            rx = mm_x + col * TILE
            ry = mm_y + row * TILE
            if tile == 0:
                col_val = (45, 42, 38)
            elif tile in (10, 11, 12):   # doors
                col_val = (80, 60, 20)
            else:
                col_val = (80, 75, 70)
            pygame.draw.rect(screen, col_val, (rx, ry, TILE - 1, TILE - 1))

    # Player dot (always centre of minimap)
    pdx = (MINIMAP_SIZE // 2)
    pdy = (MINIMAP_SIZE // 2)
    pygame.draw.circle(screen, (20, 200, 20),
                       (mm_x + pdx, mm_y + pdy), 3)
    # Player direction line
    flen = 6
    dx = int(game.player.dir_x * flen)
    dy = int(game.player.dir_y * flen)
    pygame.draw.line(screen, (20, 200, 20),
                     (mm_x + pdx, mm_y + pdy),
                     (mm_x + pdx + dx, mm_y + pdy + dy), 1)

    # Enemy dots
    for e in game.enemies:
        if e.is_dead():
            continue
        ex = int((e.x - off_x) * TILE)
        ey = int((e.y - off_y) * TILE)
        rx = mm_x + ex
        ry = mm_y + ey
        if mm_x <= rx < mm_x + MINIMAP_SIZE and mm_y <= ry < mm_y + MINIMAP_SIZE:
            pygame.draw.circle(screen, (200, 30, 30), (rx, ry), 2)

    # Border
    pygame.draw.rect(screen, GRAY, (mm_x - 2, mm_y - 2,
                                    MINIMAP_SIZE + 4, MINIMAP_SIZE + 4), 1)


def _draw_weapon(screen: pygame.Surface, player, view_h: int):
    weapon = player.current_weapon
    surf   = weapon.get_surface()
    if surf is None:
        return

    # Bob offset
    bob_y = int(math.sin(player.bob_phase) * 4)
    w_w   = surf.get_width()  * 2
    w_h   = surf.get_height() * 2
    wx    = (SCREEN_W - w_w) // 2
    wy    = view_h - w_h - 10 + bob_y

    scaled = pygame.transform.scale(surf, (w_w, w_h))
    screen.blit(scaled, (wx, wy))
