"""
Player: position, direction, camera plane, movement, and shooting.
Uses the camera-plane raycasting convention (avoids fisheye).
"""
import math
import pygame

from settings import (
    PLAYER_SPEED, PLAYER_ROT_SPEED, PLAYER_MAX_HEALTH,
    PLAYER_RADIUS, MOUSE_SENSITIVITY,
)


class Player:
    def __init__(self, game):
        self.game = game
        # Position and direction are set in reset()
        self.pos_x = 2.5
        self.pos_y = 2.5
        # Direction vector (faces east = +x initially)
        self.dir_x = 1.0
        self.dir_y = 0.0
        # Camera plane (perpendicular to dir, |plane| = tan(FOV/2) ≈ 0.577)
        self.plane_x = 0.0
        self.plane_y = 0.66

        self.health     = PLAYER_MAX_HEALTH
        self.max_health = PLAYER_MAX_HEALTH

        self.keys       = set()     # 'red', 'yellow'
        self.weapon_idx = 0         # index into game.weapons

        # Shooting state
        self._shoot_cooldown = 0    # frames remaining

        # Bob state (visual weapon bob when moving)
        self.bob_phase = 0.0
        self.is_moving = False

        # Damage flash timer
        self.pain_flash = 0

    # ------------------------------------------------------------------
    def reset(self):
        sx, sy = self.game.map.spawn_data['player_start']
        self.pos_x = sx
        self.pos_y = sy
        # Spawn facing east
        self.dir_x   =  1.0
        self.dir_y   =  0.0
        self.plane_x =  0.0
        self.plane_y =  0.66

        self.health     = PLAYER_MAX_HEALTH
        self.keys       = set()
        self.weapon_idx = 0
        self._shoot_cooldown = 0
        self.bob_phase  = 0.0
        self.pain_flash = 0

    # ------------------------------------------------------------------
    def rotate(self, angle_delta: float):
        """Rotate player and camera plane by angle_delta (radians)."""
        cos_a = math.cos(angle_delta)
        sin_a = math.sin(angle_delta)

        old_dx       = self.dir_x
        self.dir_x   = old_dx * cos_a - self.dir_y * sin_a
        self.dir_y   = old_dx * sin_a + self.dir_y * cos_a

        old_px        = self.plane_x
        self.plane_x  = old_px * cos_a - self.plane_y * sin_a
        self.plane_y  = old_px * sin_a + self.plane_y * cos_a

    # ------------------------------------------------------------------
    def _try_move(self, dx: float, dy: float):
        """Move with wall-sliding collision (checks each axis independently)."""
        r = PLAYER_RADIUS
        game_map = self.game.map

        new_x = self.pos_x + dx
        if game_map.get_tile(int(new_x + r * math.copysign(1, dx)),
                              int(self.pos_y)) == 0 and \
           game_map.get_tile(int(new_x + r * math.copysign(1, dx)),
                              int(self.pos_y + r)) == 0 and \
           game_map.get_tile(int(new_x + r * math.copysign(1, dx)),
                              int(self.pos_y - r)) == 0:
            self.pos_x = new_x

        new_y = self.pos_y + dy
        if game_map.get_tile(int(self.pos_x),
                              int(new_y + r * math.copysign(1, dy))) == 0 and \
           game_map.get_tile(int(self.pos_x + r),
                              int(new_y + r * math.copysign(1, dy))) == 0 and \
           game_map.get_tile(int(self.pos_x - r),
                              int(new_y + r * math.copysign(1, dy))) == 0:
            self.pos_y = new_y

    # ------------------------------------------------------------------
    def _interact(self):
        """Try to open a door immediately in front of the player."""
        reach = PLAYER_RADIUS + 0.8
        fx = self.pos_x + self.dir_x * reach
        fy = self.pos_y + self.dir_y * reach
        col, row = int(fx), int(fy)
        tile = self.game.map.get_tile(col, row)

        from settings import DOOR_FREE, DOOR_RED, DOOR_YELLOW
        if tile == DOOR_FREE:
            self.game.map.set_tile(col, row, 0)
            self.game.sounds.play('door_open')
        elif tile == DOOR_RED:
            if 'red' in self.keys:
                self.game.map.set_tile(col, row, 0)
                self.game.sounds.play('door_open')
            else:
                self.game.hud.show_message("RED KEY REQUIRED", 2.0)
        elif tile == DOOR_YELLOW:
            if 'yellow' in self.keys:
                self.game.map.set_tile(col, row, 0)
                self.game.sounds.play('door_open')
            else:
                self.game.hud.show_message("YELLOW KEY REQUIRED", 2.0)

    # ------------------------------------------------------------------
    def update(self):
        keys   = pygame.key.get_pressed()
        events = self.game.current_events

        # ---- Mouse rotation ----
        mouse_dx, _ = pygame.mouse.get_rel()
        if mouse_dx:
            self.rotate(-mouse_dx * MOUSE_SENSITIVITY)

        # ---- Keyboard rotation ----
        if keys[pygame.K_LEFT]:
            self.rotate(PLAYER_ROT_SPEED * 3)
        if keys[pygame.K_RIGHT]:
            self.rotate(-PLAYER_ROT_SPEED * 3)

        # ---- Movement ----
        speed   = PLAYER_SPEED
        move_dx = 0.0
        move_dy = 0.0
        moving  = False

        if keys[pygame.K_w] or keys[pygame.K_UP]:
            move_dx += self.dir_x * speed
            move_dy += self.dir_y * speed
            moving = True
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            move_dx -= self.dir_x * speed
            move_dy -= self.dir_y * speed
            moving = True
        if keys[pygame.K_a]:
            move_dx += self.dir_y * speed      # strafe left
            move_dy -= self.dir_x * speed
            moving = True
        if keys[pygame.K_d]:
            move_dx -= self.dir_y * speed      # strafe right
            move_dy += self.dir_x * speed
            moving = True

        self.is_moving = moving
        if move_dx or move_dy:
            self._try_move(move_dx, move_dy)

        # Bob
        if moving:
            self.bob_phase += 0.18
        else:
            self.bob_phase *= 0.85

        # ---- Interact (E) ----
        for ev in events:
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_e:
                    self._interact()

        # ---- Weapon switch ----
        for ev in events:
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_1:
                    self.weapon_idx = 0
                elif ev.key == pygame.K_2:
                    self.weapon_idx = min(1, len(self.game.weapons) - 1)
                elif ev.key == pygame.K_3:
                    self.weapon_idx = min(2, len(self.game.weapons) - 1)
            if ev.type == pygame.MOUSEWHEEL:
                n = len(self.game.weapons)
                self.weapon_idx = (self.weapon_idx - ev.y) % n

        # ---- Shooting ----
        if self._shoot_cooldown > 0:
            self._shoot_cooldown -= 1

        shoot = (pygame.mouse.get_pressed()[0] or keys[pygame.K_SPACE])
        if shoot and self._shoot_cooldown == 0:
            weapon = self.game.weapons[self.weapon_idx]
            if weapon.shoot(self.game):
                self._shoot_cooldown = weapon.cooldown

        # ---- Pain flash decay ----
        if self.pain_flash > 0:
            self.pain_flash -= 1

    # ------------------------------------------------------------------
    def take_damage(self, amount: int):
        self.health -= amount
        self.pain_flash = 8
        self.game.sounds.play('player_pain')
        if self.health <= 0:
            self.health = 0

    def pick_up_key(self, key_color: str):
        self.keys.add(key_color)
        self.game.sounds.play('item_pickup')
        self.game.hud.show_message(f"{key_color.upper()} KEY ACQUIRED", 2.5)

    def pick_up_health(self, amount: int):
        old = self.health
        self.health = min(self.max_health, self.health + amount)
        if self.health > old:
            self.game.sounds.play('item_pickup')

    def pick_up_ammo(self, amount: int):
        weapon = self.game.weapons[self.weapon_idx]
        weapon.ammo += amount
        self.game.sounds.play('item_pickup')

    # ------------------------------------------------------------------
    @property
    def current_weapon(self):
        return self.game.weapons[self.weapon_idx]
