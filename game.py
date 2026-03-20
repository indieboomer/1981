"""
Main Game class: initialisation, state machine, and the core loop.
"""
import sys
import pygame

from settings import (
    SCREEN_W, SCREEN_H, FPS,
    STATE_MENU, STATE_PLAYING, STATE_PAUSED, STATE_GAME_OVER, STATE_WIN,
)
from map_data   import GameMap
from player     import Player
from raycaster  import Raycaster
from enemies    import spawn_enemies
from objects    import spawn_items
from weapons    import create_weapons
from hud        import HUD
from menu       import Menu
from sounds     import SoundManager
from texture_gen import generate_all


class Game:
    def __init__(self):
        pygame.init()
        pygame.mixer.init()

        # Generate procedural assets on first run
        generate_all(force=False)

        self.screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
        pygame.display.set_caption("1981")
        try:
            icon_surf = pygame.Surface((32, 32))
            icon_surf.fill((160, 20, 20))
            pygame.display.set_icon(icon_surf)
        except Exception:
            pass

        self.clock = pygame.time.Clock()

        # --- Subsystems ---
        self.sounds = SoundManager()
        self.sounds.load_all()

        self.map        = GameMap()
        self.weapons    = create_weapons()
        self.player     = Player(self)
        self.raycaster  = Raycaster(self)
        self.hud        = HUD(self)
        self.menu       = Menu(self)

        # --- Game-level entities (populated in new_game) ---
        self.enemies: list = []
        self.items:   list = []

        # --- State ---
        self.state        = STATE_MENU
        self.running      = True
        self.player_score = 0
        self._win_timer   = 0

        self.current_events: list = []

        pygame.mouse.set_visible(True)
        pygame.event.set_grab(False)

        self.sounds.play_music('music_menu')

    # ------------------------------------------------------------------
    def new_game(self):
        """Reset everything and start a fresh level."""
        # Reload map (doors etc. may have been opened)
        self.map = GameMap()

        # Reset weapons
        self.weapons = create_weapons()

        # Reset player
        self.player.game = self       # re-link (map was replaced)
        self.player.reset()

        # Spawn entities
        data = self.map.spawn_data
        self.enemies = spawn_enemies(data['enemies'])
        self.items   = spawn_items(data['items'], data['exit'])

        self.player_score = 0
        self._win_timer   = 0

        self.state = STATE_PLAYING

        pygame.mouse.set_visible(False)
        pygame.event.set_grab(True)
        pygame.mouse.get_rel()    # flush accumulated delta

        self.sounds.stop_music()
        self.sounds.play_music('music_level')

    # ------------------------------------------------------------------
    def _handle_events(self):
        self.current_events = []
        for ev in pygame.event.get():
            self.current_events.append(ev)
            if ev.type == pygame.QUIT:
                self.running = False
            elif ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_ESCAPE:
                    if self.state == STATE_PLAYING:
                        self.state = STATE_PAUSED
                        pygame.event.set_grab(False)
                        pygame.mouse.set_visible(True)
                    elif self.state == STATE_PAUSED:
                        self.state = STATE_PLAYING
                        pygame.event.set_grab(True)
                        pygame.mouse.set_visible(False)
                        pygame.mouse.get_rel()

            # Pass to menu for state handling
            self.menu.handle_event(ev)

    # ------------------------------------------------------------------
    def _update(self):
        if self.state != STATE_PLAYING:
            return

        # Win delay timer
        if self._win_timer > 0:
            self._win_timer -= 1
            if self._win_timer == 0:
                self.state = STATE_WIN
                pygame.event.set_grab(False)
                pygame.mouse.set_visible(True)
                self.sounds.stop_music()
                return

        # Player
        self.player.update()

        # Weapons
        for w in self.weapons:
            w.update()

        # Check death
        if self.player.health <= 0:
            self.state = STATE_GAME_OVER
            pygame.event.set_grab(False)
            pygame.mouse.set_visible(True)
            self.sounds.stop_music()
            return

        # Enemies
        for e in self.enemies:
            e.update(self)

        # Remove fully-done dead enemies
        self.enemies = [e for e in self.enemies if not e.is_dead_and_done()]

        # Items
        for item in self.items:
            item.update(self)

        # HUD message decay handled in hud.render()

    # ------------------------------------------------------------------
    def _render(self):
        if self.state in (STATE_PLAYING, STATE_PAUSED):
            sprites = (
                [e for e in self.enemies]
                + [it for it in self.items if getattr(it, 'visible', True)]
            )
            self.raycaster.render(self.screen, sprites)
            self.hud.render(self.screen)
            if self.state == STATE_PAUSED:
                self.menu.render_pause(self.screen)
        else:
            self.menu.render(self.screen)

    # ------------------------------------------------------------------
    def run(self):
        while self.running:
            self._handle_events()
            self._update()
            self._render()
            pygame.display.flip()
            self.clock.tick(FPS)

        pygame.quit()
        sys.exit(0)
