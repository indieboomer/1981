"""
Enemy classes — Guard, Heavy, Fast, Operator.
State machine: IDLE → ALERT → ATTACK → PAIN → DEAD
All enemies use billboard sprite rendering (handled by raycaster).
"""
import math
import random
import os
import pygame

from settings import (
    SPRITES_DIR, ENEMY_DETECTION_RANGE, ENEMY_ATTACK_RANGE, ENEMY_MELEE_RANGE,
)

# ---------------------------------------------------------------------------
# Sprite loader helper
# ---------------------------------------------------------------------------

_sprite_cache: dict = {}


def _load_sprite(name: str) -> pygame.Surface:
    if name in _sprite_cache:
        return _sprite_cache[name]
    path = os.path.join(SPRITES_DIR, name)
    if os.path.exists(path):
        surf = pygame.image.load(path)
        try:
            surf = surf.convert_alpha()
        except pygame.error:
            pass   # display not yet initialised; convert later
    else:
        surf = pygame.Surface((64, 64), pygame.SRCALPHA)
        surf.fill((180, 20, 20, 200))
    _sprite_cache[name] = surf
    return surf


# ---------------------------------------------------------------------------
# State constants
# ---------------------------------------------------------------------------
S_IDLE   = 'idle'
S_ALERT  = 'alert'
S_ATTACK = 'attack'
S_PAIN   = 'pain'
S_DEAD   = 'dead'

# ---------------------------------------------------------------------------
# Base enemy
# ---------------------------------------------------------------------------

class Enemy:
    # Override in subclasses
    kind          = 'enemy'
    max_health    = 60
    speed         = 0.025
    attack_damage = 8
    attack_rate   = 60    # frames between attacks
    detection_range = ENEMY_DETECTION_RANGE
    attack_range  = ENEMY_ATTACK_RANGE
    score         = 100

    # Sprite frame names  (prefix_state.png)
    _prefix       = 'guard'

    def __init__(self, x: float, y: float):
        self.x        = x
        self.y        = y
        self.health   = self.max_health

        self.state    = S_IDLE
        self._anim_t  = 0          # frame counter within current state
        self._walk_t  = 0          # walk cycle frame (0/1)
        self._atk_cd  = 0          # attack cooldown frames

        # Patrol direction
        self._patrol_dx = random.choice([-1, 0, 1]) * 0.01
        self._patrol_dy = random.choice([-1, 0, 1]) * 0.01

        # Load sprites
        self._sprites = {
            S_IDLE:   _load_sprite(f'{self._prefix}_idle.png'),
            'walk1':  _load_sprite(f'{self._prefix}_walk1.png'),
            'walk2':  _load_sprite(f'{self._prefix}_walk2.png'),
            S_ATTACK: _load_sprite(f'{self._prefix}_attack.png'),
            S_DEAD:   _load_sprite(f'{self._prefix}_dead.png'),
        }

    # --- Sprite selection ---
    def current_sprite(self) -> pygame.Surface:
        if self.state == S_DEAD:
            return self._sprites[S_DEAD]
        if self.state == S_ATTACK:
            return self._sprites[S_ATTACK]
        if self.state in (S_ALERT, S_PAIN):
            # Alternate walk frames
            key = 'walk1' if (self._anim_t // 8) % 2 == 0 else 'walk2'
            return self._sprites[key]
        return self._sprites[S_IDLE]

    # --- Hit box size (for sprite scaling) ---
    @property
    def sprite_scale(self) -> float:
        return 1.0

    # --- Public interface ---
    def is_dead(self) -> bool:
        return self.state == S_DEAD

    def is_dead_and_done(self) -> bool:
        return self.state == S_DEAD and self._anim_t > 60

    def take_damage(self, amount: int, game):
        if self.state == S_DEAD:
            return
        self.health -= amount
        game.sounds.play('enemy_pain')
        if self.health <= 0:
            self.health = 0
            self.state  = S_DEAD
            self._anim_t = 0
            game.sounds.play('enemy_die')
            game.player_score = getattr(game, 'player_score', 0) + self.score
        else:
            self.state   = S_PAIN
            self._anim_t = 0

    # --- LOS check ---
    def _can_see_player(self, game) -> bool:
        px, py = game.player.pos_x, game.player.pos_y
        dx = px - self.x
        dy = py - self.y
        dist = math.sqrt(dx * dx + dy * dy)
        if dist > self.detection_range:
            return False
        # Simple LOS raycast
        steps = max(1, int(dist * 6))
        for i in range(1, steps):
            t  = i / steps
            cx = self.x + dx * t
            cy = self.y + dy * t
            if game.map.get_tile(int(cx), int(cy)) not in (0,):
                return False
        return True

    # --- Movement with sliding collision ---
    def _move_toward(self, tx: float, ty: float, game):
        dx = tx - self.x
        dy = ty - self.y
        dist = math.sqrt(dx * dx + dy * dy)
        if dist < 0.01:
            return
        dx /= dist
        dy /= dist

        spd = self.speed
        nx  = self.x + dx * spd
        ny  = self.y + dy * spd

        gm = game.map
        # Separate axes to allow sliding
        if gm.get_tile(int(nx), int(self.y)) == 0:
            self.x = nx
        if gm.get_tile(int(self.x), int(ny)) == 0:
            self.y = ny

    def _dist_to_player(self, game) -> float:
        px, py = game.player.pos_x, game.player.pos_y
        return math.sqrt((px - self.x) ** 2 + (py - self.y) ** 2)

    # --- AI update ---
    def update(self, game):
        self._anim_t += 1

        if self.state == S_DEAD:
            return

        if self.state == S_PAIN:
            if self._anim_t > 10:
                self.state   = S_ALERT
                self._anim_t = 0
            return

        dist = self._dist_to_player(game)

        # Transition: idle → alert
        if self.state == S_IDLE:
            if self._can_see_player(game):
                self.state   = S_ALERT
                self._anim_t = 0
                game.sounds.play('enemy_alert')
        # Alert: move toward player
        elif self.state == S_ALERT:
            if not self._can_see_player(game) and dist > self.detection_range * 1.5:
                self.state = S_IDLE
            elif dist <= self.attack_range:
                self.state   = S_ATTACK
                self._anim_t = 0
            else:
                self._move_toward(game.player.pos_x, game.player.pos_y, game)

        # Attack
        elif self.state == S_ATTACK:
            if dist > self.attack_range * 1.4:
                self.state = S_ALERT
            else:
                if self._atk_cd <= 0:
                    self._do_attack(game)
                    self._atk_cd = self.attack_rate
            if self._atk_cd > 0:
                self._atk_cd -= 1

    def _do_attack(self, game):
        game.player.take_damage(self.attack_damage)

    def _dist_to_player(self, game) -> float:
        px, py = game.player.pos_x, game.player.pos_y
        return math.sqrt((px - self.x) ** 2 + (py - self.y) ** 2)


# ---------------------------------------------------------------------------
# Concrete enemy types
# ---------------------------------------------------------------------------

class Guard(Enemy):
    """MILICJA FUNKCJONARIUSZ — standard armed guard."""
    kind          = 'guard'
    max_health    = 50
    speed         = 0.030
    attack_damage = 8
    attack_rate   = 55
    attack_range  = ENEMY_ATTACK_RANGE
    score         = 100
    _prefix       = 'guard'


class Heavy(Enemy):
    """ZOMO — riot-gear heavy, slow but high damage."""
    kind          = 'heavy'
    max_health    = 130
    speed         = 0.018
    attack_damage = 18
    attack_rate   = 70
    attack_range  = ENEMY_ATTACK_RANGE * 0.9
    score         = 250
    _prefix       = 'heavy'

    @property
    def sprite_scale(self) -> float:
        return 1.25   # appears larger


class Fast(Enemy):
    """AGITATOR — fast melee attacker, low HP."""
    kind          = 'fast'
    max_health    = 35
    speed         = 0.055
    attack_damage = 12
    attack_rate   = 35
    attack_range  = ENEMY_MELEE_RANGE * 1.5
    score         = 150
    _prefix       = 'fast'


class Operator(Enemy):
    """FUNKCJONARIUSZ POLITYCZNY — support operator, hangs back and fires."""
    kind          = 'operator'
    max_health    = 80
    speed         = 0.022
    attack_damage = 10
    attack_rate   = 80
    attack_range  = ENEMY_DETECTION_RANGE * 0.85
    detection_range = ENEMY_DETECTION_RANGE * 1.2
    score         = 200
    _prefix       = 'operator'

    def update(self, game):
        """Operator tries to maintain distance while shooting."""
        self._anim_t += 1

        if self.state == S_DEAD:
            return
        if self.state == S_PAIN:
            if self._anim_t > 10:
                self.state   = S_ALERT
                self._anim_t = 0
            return

        dist = self._dist_to_player(game)

        if self.state == S_IDLE:
            if self._can_see_player(game):
                self.state   = S_ALERT
                self._anim_t = 0
                game.sounds.play('enemy_alert')

        elif self.state == S_ALERT:
            if not self._can_see_player(game) and dist > self.detection_range * 1.5:
                self.state = S_IDLE
            elif dist <= self.attack_range:
                self.state   = S_ATTACK
                self._anim_t = 0
            else:
                self._move_toward(game.player.pos_x, game.player.pos_y, game)

        elif self.state == S_ATTACK:
            # Preferred engagement distance: 4-7 tiles
            ideal_dist = 5.0
            if dist < ideal_dist - 1.0:
                # Back away
                px, py = game.player.pos_x, game.player.pos_y
                self._move_toward(self.x * 2 - px, self.y * 2 - py, game)
            elif dist > self.attack_range * 1.6:
                self.state = S_ALERT
            if self._can_see_player(game):
                if self._atk_cd <= 0:
                    self._do_attack(game)
                    self._atk_cd = self.attack_rate
            if self._atk_cd > 0:
                self._atk_cd -= 1


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------

_KIND_MAP = {
    'guard':    Guard,
    'heavy':    Heavy,
    'fast':     Fast,
    'operator': Operator,
}


def spawn_enemies(spawn_list: list) -> list:
    result = []
    for col, row, kind, _ in spawn_list:
        cls = _KIND_MAP.get(kind, Guard)
        result.append(cls(col + 0.5, row + 0.5))
    return result
