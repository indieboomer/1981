"""
Weapon classes: Pistol, Shotgun, MachineGun.
Each weapon handles its own ammo, cooldown, and damage calculation.
Raycasting hit detection is done here via hitscan.
"""
import math
import random
import os
import pygame

from settings import SPRITES_DIR, RENDER_W, RENDER_H, MAX_DEPTH


def _load_weapon_surf(name: str) -> pygame.Surface:
    path = os.path.join(SPRITES_DIR, name)
    if os.path.exists(path):
        s = pygame.image.load(path)
        try:
            s = s.convert_alpha()
        except pygame.error:
            pass
        return s
    # Fallback: blank grey surface
    s = pygame.Surface((160, 100), pygame.SRCALPHA)
    s.fill((60, 60, 60, 200))
    return s


# ---------------------------------------------------------------------------
# Hitscan ray  (check enemies along the crosshair ray)
# ---------------------------------------------------------------------------

def _hitscan(game, spread: float = 0.0) -> list:
    """
    Cast a ray from the player centre with optional spread (radians).
    Returns list of (distance, enemy) sorted nearest-first.
    """
    player = game.player
    angle  = spread * (random.random() * 2 - 1)
    cos_a  = math.cos(angle)
    sin_a  = math.sin(angle)

    dir_x = player.dir_x * cos_a - player.dir_y * sin_a
    dir_y = player.dir_x * sin_a + player.dir_y * cos_a

    hits = []
    for enemy in game.enemies:
        if enemy.is_dead():
            continue
        ex = enemy.x - player.pos_x
        ey = enemy.y - player.pos_y
        dist = math.sqrt(ex * ex + ey * ey)
        if dist < 0.3:
            continue
        # Dot product — check enemy is roughly in front
        dot  = ex * dir_x + ey * dir_y
        if dot <= 0:
            continue
        # Perpendicular distance (how far off the ray)
        cross = ex * dir_y - ey * dir_x
        half_size = 0.5 / dist    # apparent half-width of enemy at distance
        if abs(cross) > half_size * dist:
            continue
        # Check line-of-sight (wall not blocking)
        if _los_blocked(game, player.pos_x, player.pos_y, enemy.x, enemy.y):
            continue
        hits.append((dist, enemy))

    hits.sort(key=lambda h: h[0])
    return hits


def _los_blocked(game, x0, y0, x1, y1) -> bool:
    """Simple DDA check — returns True if a wall tile lies between (x0,y0) and (x1,y1)."""
    dx = x1 - x0
    dy = y1 - y0
    dist = math.sqrt(dx * dx + dy * dy)
    if dist < 0.01:
        return False
    steps = int(dist * 8)
    for i in range(1, steps):
        t  = i / steps
        cx = x0 + dx * t
        cy = y0 + dy * t
        if game.map.get_tile(int(cx), int(cy)) not in (0,):
            return True
    return False


# ---------------------------------------------------------------------------
# Base weapon
# ---------------------------------------------------------------------------

class Weapon:
    name        = 'Weapon'
    damage      = 20
    cooldown    = 12    # frames between shots
    spread      = 0.0   # radians random spread
    pellets     = 1
    ammo        = 30
    max_ammo    = 999
    fire_sound  = 'shoot'

    def __init__(self):
        self._idle_surf = None
        self._fire_surf = None
        self._fire_timer = 0

    def _load(self):
        pass   # subclass sets sprite names

    def get_surface(self) -> pygame.Surface:
        if self._fire_timer > 0:
            return self._fire_surf
        return self._idle_surf

    def shoot(self, game) -> bool:
        """Returns True if actually fired."""
        if self.ammo <= 0:
            game.sounds.play('empty')
            return False
        self.ammo -= 1
        self._fire_timer = 4
        game.sounds.play(self.fire_sound)

        for _ in range(self.pellets):
            hits = _hitscan(game, self.spread)
            if hits:
                dist, enemy = hits[0]
                dmg = max(1, int(self.damage * (1.0 / (1.0 + dist * 0.15))))
                enemy.take_damage(dmg, game)

        return True

    def update(self):
        if self._fire_timer > 0:
            self._fire_timer -= 1


class Pistol(Weapon):
    name       = 'PISTOLET TT'
    damage     = 22
    cooldown   = 14
    spread     = 0.04
    pellets    = 1
    ammo       = 15
    max_ammo   = 60
    fire_sound = 'shoot'

    def __init__(self):
        super().__init__()
        self._idle_surf = _load_weapon_surf('weapon_pistol_idle.png')
        self._fire_surf = _load_weapon_surf('weapon_pistol_fire.png')


class Shotgun(Weapon):
    name       = 'STRZELBA'
    damage     = 15
    cooldown   = 28
    spread     = 0.12
    pellets    = 7
    ammo       = 8
    max_ammo   = 40
    fire_sound = 'shoot_shotgun'

    def __init__(self):
        super().__init__()
        self._idle_surf = _load_weapon_surf('weapon_shotgun_idle.png')
        self._fire_surf = _load_weapon_surf('weapon_shotgun_fire.png')


class MachineGun(Weapon):
    name       = 'PM-84'
    damage     = 14
    cooldown   = 5
    spread     = 0.06
    pellets    = 1
    ammo       = 30
    max_ammo   = 120
    fire_sound = 'shoot'

    def __init__(self):
        super().__init__()
        self._idle_surf = _load_weapon_surf('weapon_machinegun_idle.png')
        self._fire_surf = _load_weapon_surf('weapon_machinegun_fire.png')


def create_weapons() -> list:
    """Returns the starting weapon loadout."""
    return [Pistol(), Shotgun(), MachineGun()]
