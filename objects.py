"""
Interactive world objects: doors (handled via map tiles), collectible items,
and the exit switch.
All renderable objects expose .x, .y, .current_sprite() for the raycaster.
"""
import os
import pygame

from settings import SPRITES_DIR


# ---------------------------------------------------------------------------
# Sprite loader
# ---------------------------------------------------------------------------

_cache: dict = {}

def _load(name: str) -> pygame.Surface:
    if name in _cache:
        return _cache[name]
    path = os.path.join(SPRITES_DIR, name)
    if os.path.exists(path):
        s = pygame.image.load(path)
        try:
            s = s.convert_alpha()
        except pygame.error:
            pass
    else:
        s = pygame.Surface((32, 32), pygame.SRCALPHA)
        s.fill((100, 200, 100, 200))
    _cache[name] = s
    return s


# ---------------------------------------------------------------------------
# Base pickable item
# ---------------------------------------------------------------------------

class Item:
    sprite_name   = 'health.png'
    sprite_scale  = 0.55
    visible       = True
    collected     = False

    def __init__(self, x: float, y: float):
        self.x       = x
        self.y       = y
        self._sprite = _load(self.sprite_name)

    def current_sprite(self) -> pygame.Surface:
        return self._sprite

    def update(self, game):
        if self.collected:
            return
        # Auto-collect when player is close enough
        px, py = game.player.pos_x, game.player.pos_y
        dist2  = (px - self.x) ** 2 + (py - self.y) ** 2
        if dist2 < 0.45 ** 2:
            self._on_collect(game)
            self.collected = True
            self.visible   = False

    def _on_collect(self, game):
        pass   # override


class HealthPack(Item):
    sprite_name  = 'health.png'
    sprite_scale = 0.55

    def _on_collect(self, game):
        game.player.pick_up_health(30)
        game.hud.show_message("MEDKIT +30", 1.5)


class AmmoPack(Item):
    sprite_name  = 'ammo.png'
    sprite_scale = 0.55

    def _on_collect(self, game):
        game.player.pick_up_ammo(20)
        game.hud.show_message("AMUNICJA +20", 1.5)


class KeyItem(Item):
    sprite_scale = 0.5

    def __init__(self, x: float, y: float, color: str):
        self.color = color
        self.sprite_name = f'key_{color}.png'
        super().__init__(x, y)

    def _on_collect(self, game):
        game.player.pick_up_key(self.color)


class ExitSwitch(Item):
    sprite_name  = 'exit_switch.png'
    sprite_scale = 0.6

    def _on_collect(self, game):
        from settings import STATE_WIN
        game.sounds.play('switch_activate')
        game.hud.show_message("WYJŚCIE AKTYWOWANE!", 3.0)
        game._win_timer = 90   # 1.5 s delay before win screen


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------

def spawn_items(item_list: list, exit_pos: tuple) -> list:
    result = []
    for col, row, kind in item_list:
        x = col + 0.5
        y = row + 0.5
        if kind == 'health':
            result.append(HealthPack(x, y))
        elif kind == 'ammo':
            result.append(AmmoPack(x, y))
        elif kind == 'key_red':
            result.append(KeyItem(x, y, 'red'))
        elif kind == 'key_yellow':
            result.append(KeyItem(x, y, 'yellow'))

    # Exit switch
    ex, ey = exit_pos
    result.append(ExitSwitch(ex + 0.5, ey + 0.5))

    return result
