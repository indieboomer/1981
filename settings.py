import math
import os

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR      = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR    = os.path.join(BASE_DIR, 'assets')
TEXTURES_DIR  = os.path.join(ASSETS_DIR, 'textures')
SPRITES_DIR   = os.path.join(ASSETS_DIR, 'sprites')
SOUNDS_DIR    = os.path.join(ASSETS_DIR, 'sounds')

# ---------------------------------------------------------------------------
# Display
# ---------------------------------------------------------------------------
SCREEN_W  = 1280
SCREEN_H  = 720
FPS       = 60

# Internal (retro) render resolution  — scaled 4× to fill screen
RENDER_W  = 320
RENDER_H  = 180
HALF_RW   = RENDER_W // 2
HALF_RH   = RENDER_H // 2
UPSCALE   = SCREEN_W // RENDER_W   # = 4

# ---------------------------------------------------------------------------
# Raycaster
# ---------------------------------------------------------------------------
FOV             = math.pi / 3       # 60 degrees horizontal
HALF_FOV        = FOV / 2
NUM_RAYS        = RENDER_W
MAX_DEPTH       = 22                # max DDA steps
DIST_PROJ_PLANE = HALF_RW / math.tan(HALF_FOV)

# Texture dimensions (must be power-of-2 for fast & modulo)
TEX_W = 64
TEX_H = 64

# ---------------------------------------------------------------------------
# Fog
# ---------------------------------------------------------------------------
FOG_COLOR = (20, 18, 15)
FOG_START = 3.0
FOG_END   = 14.0

# ---------------------------------------------------------------------------
# Player
# ---------------------------------------------------------------------------
PLAYER_SPEED      = 0.055
PLAYER_ROT_SPEED  = 0.002
PLAYER_MAX_HEALTH = 100
PLAYER_RADIUS     = 0.25   # collision radius in map units
MOUSE_SENSITIVITY = 0.0003

# ---------------------------------------------------------------------------
# Map
# ---------------------------------------------------------------------------
MAP_W = 28
MAP_H = 28

# Wall type → texture key
WALL_TYPES = {
    1: 'concrete1',
    2: 'concrete2',
    3: 'metal',
    4: 'brick',
    5: 'propaganda',
}

# Door tile IDs (in the numeric map)
DOOR_FREE   = 10   # auto-opens on touch
DOOR_RED    = 11   # requires red key
DOOR_YELLOW = 12   # requires yellow key

# ---------------------------------------------------------------------------
# Colours (PRL brutalist palette)
# ---------------------------------------------------------------------------
BLACK        = (0,   0,   0)
WHITE        = (255, 255, 255)
CONCRETE_MID = (75,  70,  65)
CONCRETE_LT  = (95,  90,  82)
FLOOR_COL    = (50,  46,  42)
CEIL_COL     = (38,  35,  32)
RED_ACCENT   = (180, 25,  20)
DARK_RED     = (100, 10,  10)
YELLOW_ACCENT= (200, 170, 20)
GREEN_DIM    = (40,  80,  40)
GRAY         = (80,  80,  80)
DARK_GRAY    = (32,  32,  32)
LIGHT_GRAY   = (150, 150, 150)
ORANGE       = (200, 120, 20)

# ---------------------------------------------------------------------------
# Game states
# ---------------------------------------------------------------------------
STATE_MENU     = 'menu'
STATE_PLAYING  = 'playing'
STATE_PAUSED   = 'paused'
STATE_GAME_OVER= 'game_over'
STATE_WIN      = 'win'

# ---------------------------------------------------------------------------
# Enemy constants
# ---------------------------------------------------------------------------
ENEMY_DETECTION_RANGE = 12.0   # map units
ENEMY_ATTACK_RANGE    = 5.0
ENEMY_MELEE_RANGE     = 1.2

# ---------------------------------------------------------------------------
# HUD
# ---------------------------------------------------------------------------
HUD_H            = 36   # pixels on 1280×720 screen (not scaled)
MINIMAP_SIZE     = 120  # pixels
MINIMAP_TILE     = 4    # pixels per map tile on minimap
