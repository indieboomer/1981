"""
Level map definition and entity spawn data.
Map is 28 columns × 28 rows.
All positions are (col, row) = (x, y) in map units.
"""
from settings import (
    MAP_W, MAP_H,
    DOOR_FREE, DOOR_RED, DOOR_YELLOW,
)

# ---------------------------------------------------------------------------
# Raw ASCII layout
# Legend:
#   #  concrete wall (type 1)
#   %  metal wall   (type 3)
#   @  propaganda   (type 5)
#   .  floor
#   D  auto door
#   R  red door  (red key required)
#   Y  yellow door (yellow key required)
#   S  player start  → parsed, becomes floor
#   r  red key item  → parsed, becomes floor
#   y  yellow key    → parsed, becomes floor
#   h  health pack   → parsed, becomes floor
#   a  ammo pack     → parsed, becomes floor
#   X  exit switch   → parsed, becomes floor
# ---------------------------------------------------------------------------
RAW_MAP = [
    "############################",  # 0
    "#..........................#",  # 1
    "#.S........................#",  # 2
    "#..........................#",  # 3
    "######.#######D#############",  # 4
    "#....#.......#.............#",  # 5
    "#....#.......#.............#",  # 6
    "#....#.......#.............#",  # 7
    "#....########..............#",  # 8
    "#..........................#",  # 9
    "#..........................#",  # 10
    "#..........................#",  # 11
    "#####.######.###############",  # 12
    "#...#.....#.#..............#",  # 13
    "#...#.....#.#..............#",  # 14
    "#...#.....###..............#",  # 15
    "#...#.....D................#",  # 16
    "#...#.....#................#",  # 17
    "#####.####R#################",  # 18
    "#..........................#",  # 19
    "#..........................#",  # 20
    "#..........................#",  # 21
    "####Y#######################",  # 22
    "#..........................#",  # 23
    "#..........................#",  # 24
    "#......................X...#",  # 25
    "#..........................#",  # 26
    "############################",  # 27
]

assert all(len(r) == MAP_W for r in RAW_MAP), \
    f"Map row width mismatch: {[len(r) for r in RAW_MAP]}"
assert len(RAW_MAP) == MAP_H, \
    f"Map height mismatch: {len(RAW_MAP)} vs {MAP_H}"

# ---------------------------------------------------------------------------
# Wall-char → numeric type  (0 = floor/walkable)
# ---------------------------------------------------------------------------
_CHAR_TO_WALL = {
    '#': 1,   # concrete
    '%': 3,   # metal
    '@': 5,   # propaganda
    'D': DOOR_FREE,
    'R': DOOR_RED,
    'Y': DOOR_YELLOW,
}

# Characters that should become floor in the numeric map
_FLOOR_CHARS = set('.SryhaxX ')

# Entity spawn chars
_ENTITY_CHARS = set('SryhaxX')


# ---------------------------------------------------------------------------
# Entity spawn definitions
# (col, row, type, subtype)
# ---------------------------------------------------------------------------
ENEMY_SPAWNS = [
    # --- Zone A (rows 0-11): Guards ---
    (15, 2,  'guard',    None),
    (23, 2,  'guard',    None),
    (8,  5,  'guard',    None),
    (18, 5,  'guard',    None),
    (10, 9,  'guard',    None),
    (21, 9,  'guard',    None),
    # --- Zone B (rows 12-18): Guards + Heavies ---
    (8,  13, 'guard',    None),
    (20, 14, 'guard',    None),
    (6,  16, 'heavy',    None),
    (22, 16, 'heavy',    None),
    # --- Zone C (rows 18-21): Fast + Heavies ---
    (10, 20, 'fast',     None),
    (19, 20, 'fast',     None),
    (14, 19, 'heavy',    None),
    # --- Final zone (rows 22-27): Operators + Guards ---
    (14, 24, 'operator', None),
    (22, 24, 'operator', None),
    (8,  25, 'guard',    None),
]

ITEM_SPAWNS = [
    # (col, row, type)
    (2,  6,  'key_red'),      # inside the side pocket — find the red key
    (13, 14, 'key_yellow'),   # inside Zone B sub-room
    # Health packs
    (22, 5,  'health'),
    (12, 19, 'health'),
    (8,  23, 'health'),
    # Ammo packs
    (16, 9,  'ammo'),
    (8,  21, 'ammo'),
    (20, 23, 'ammo'),
]

EXIT_SPAWN = (23, 25)   # (col, row) of the exit switch

PLAYER_START = (2, 2)   # (col, row) — player spawns at centre of this tile


# ---------------------------------------------------------------------------
# Build numeric map array + collect parsed entities
# ---------------------------------------------------------------------------

def build_map():
    """
    Returns:
        grid      : list[list[int]]  — MAP_H rows × MAP_W cols, value = wall type
        entities  : list[dict]       — player_start, enemies, items, exit
    """
    grid = []
    entities = {}

    player_col, player_row = PLAYER_START

    for row_i, row_str in enumerate(RAW_MAP):
        num_row = []
        for col_i, ch in enumerate(row_str):
            if ch in _CHAR_TO_WALL:
                num_row.append(_CHAR_TO_WALL[ch])
            else:
                num_row.append(0)   # floor (walkable)
        grid.append(num_row)

    entities['player_start'] = (player_col + 0.5, player_row + 0.5)
    entities['enemies']      = ENEMY_SPAWNS
    entities['items']        = ITEM_SPAWNS
    entities['exit']         = EXIT_SPAWN

    return grid, entities


# ---------------------------------------------------------------------------
# GameMap helper class
# ---------------------------------------------------------------------------

class GameMap:
    def __init__(self):
        self.grid, self.spawn_data = build_map()

    def get_tile(self, col: int, row: int) -> int:
        if 0 <= col < MAP_W and 0 <= row < MAP_H:
            return self.grid[row][col]
        return 1  # out-of-bounds → treat as wall

    def set_tile(self, col: int, row: int, value: int):
        if 0 <= col < MAP_W and 0 <= row < MAP_H:
            self.grid[row][col] = value

    def is_wall(self, col: int, row: int) -> bool:
        t = self.get_tile(col, row)
        return t != 0

    def is_solid(self, col: int, row: int) -> bool:
        """Walls and locked doors are solid; open floor and open doors are not."""
        return self.is_wall(col, row)

    def tile_at_pos(self, x: float, y: float) -> int:
        return self.get_tile(int(x), int(y))

    def is_walkable(self, x: float, y: float) -> bool:
        return self.tile_at_pos(x, y) == 0
