"""
Sound manager.  Loads OGG/WAV files from assets/sounds/.
Gracefully falls back to silence if a file is missing.
The user supplies the actual audio files; this module only handles playback.

Expected filenames (all optional):
  shoot.ogg          — pistol / machine-gun shot
  shoot_shotgun.ogg  — shotgun blast
  empty.ogg          — dry-fire click
  door_open.ogg      — door opens
  item_pickup.ogg    — picked up item
  switch_activate.ogg— exit switch activated
  enemy_alert.ogg    — enemy spots player
  enemy_pain.ogg     — enemy hit
  enemy_die.ogg      — enemy dies
  player_pain.ogg    — player takes damage
  music_menu.ogg     — main-menu background music
  music_level.ogg    — in-game music
"""
import os
import pygame

from settings import SOUNDS_DIR


class SoundManager:
    def __init__(self):
        self._sounds:  dict = {}
        self._music_playing = None
        self._enabled = pygame.mixer.get_init() is not None

    def load_all(self):
        if not self._enabled:
            return
        names = [
            'shoot', 'shoot_shotgun', 'empty',
            'door_open', 'item_pickup', 'switch_activate',
            'enemy_alert', 'enemy_pain', 'enemy_die',
            'player_pain',
        ]
        for name in names:
            self._try_load(name)

    def _try_load(self, name: str):
        for ext in ('ogg', 'wav', 'mp3'):
            path = os.path.join(SOUNDS_DIR, f'{name}.{ext}')
            if os.path.exists(path):
                try:
                    self._sounds[name] = pygame.mixer.Sound(path)
                    return
                except Exception:
                    pass
        # No file found — silently skip

    def play(self, name: str, volume: float = 1.0):
        if not self._enabled:
            return
        snd = self._sounds.get(name)
        if snd:
            snd.set_volume(volume)
            snd.play()

    def play_music(self, name: str, loop: bool = True):
        if not self._enabled:
            return
        if self._music_playing == name:
            return
        for ext in ('ogg', 'wav', 'mp3'):
            path = os.path.join(SOUNDS_DIR, f'{name}.{ext}')
            if os.path.exists(path):
                try:
                    pygame.mixer.music.load(path)
                    pygame.mixer.music.set_volume(0.5)
                    pygame.mixer.music.play(-1 if loop else 0)
                    self._music_playing = name
                    return
                except Exception:
                    pass

    def stop_music(self):
        if not self._enabled:
            return
        pygame.mixer.music.stop()
        self._music_playing = None
