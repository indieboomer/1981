"""
Raycaster renderer — DDA wall casting, vectorized floor/ceiling, sprite projection.
Framebuffer is a numpy (H, W, 3) array rendered at RENDER_W×RENDER_H,
then upscaled 4× to SCREEN_W×SCREEN_H via pygame.transform.scale.
"""
import math
import os
import numpy as np
import pygame
from PIL import Image

from settings import (
    RENDER_W, RENDER_H, HALF_RW, HALF_RH, UPSCALE,
    SCREEN_W, SCREEN_H,
    TEX_W, TEX_H,
    FOG_COLOR, FOG_START, FOG_END,
    MAX_DEPTH, MAP_W, MAP_H,
    TEXTURES_DIR,
    DOOR_FREE, DOOR_RED, DOOR_YELLOW,
)

_DOOR_TILES = {DOOR_FREE, DOOR_RED, DOOR_YELLOW}

# ---------------------------------------------------------------------------
# Texture manager
# ---------------------------------------------------------------------------

class TextureStore:
    """Loads PNG files into numpy arrays (TEX_W, TEX_H, 3) for fast column sampling."""

    def __init__(self):
        self._walls: dict   = {}   # tile_id → np.ndarray (TEX_W, TEX_H, 3)
        self._floor: np.ndarray  = None
        self._ceiling: np.ndarray = None
        self._door_tex: dict = {}  # DOOR_* → np.ndarray

    def load_all(self):
        from settings import WALL_TYPES
        name_map = {
            1: 'concrete1.png',
            2: 'concrete2.png',
            3: 'metal.png',
            4: 'brick.png',
            5: 'propaganda.png',
        }
        for tid, fname in name_map.items():
            self._walls[tid] = self._load(fname)

        self._walls[DOOR_FREE]   = self._load('door_free.png')
        self._walls[DOOR_RED]    = self._load('door_red.png')
        self._walls[DOOR_YELLOW] = self._load('door_yellow.png')

        self._floor   = self._load('floor.png')
        self._ceiling = self._load('ceiling.png')

    def _load(self, fname: str) -> np.ndarray:
        path = os.path.join(TEXTURES_DIR, fname)
        if os.path.exists(path):
            img = Image.open(path).convert('RGB').resize((TEX_W, TEX_H), Image.NEAREST)
            arr = np.array(img, dtype=np.uint8)      # (TEX_H, TEX_W, 3)
            return arr.transpose(1, 0, 2)            # → (TEX_W, TEX_H, 3)  [x, y, c]
        # Fallback checkerboard
        arr = np.zeros((TEX_W, TEX_H, 3), dtype=np.uint8)
        for x in range(TEX_W):
            for y in range(TEX_H):
                arr[x, y] = (200, 20, 200) if (x // 8 + y // 8) % 2 == 0 else (20, 20, 20)
        return arr

    def wall(self, tile_id: int) -> np.ndarray:
        return self._walls.get(tile_id, self._walls.get(1))

    @property
    def floor(self) -> np.ndarray:
        return self._floor

    @property
    def ceiling(self) -> np.ndarray:
        return self._ceiling


# ---------------------------------------------------------------------------
# Fog helper
# ---------------------------------------------------------------------------

_FOG = np.array(FOG_COLOR, dtype=np.float32)


def _apply_fog(colors: np.ndarray, dist: float) -> np.ndarray:
    t = max(0.0, min(1.0, (dist - FOG_START) / (FOG_END - FOG_START)))
    if t <= 0.0:
        return colors
    return np.clip(colors.astype(np.float32) * (1.0 - t) + _FOG * t, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------------------
# Raycaster
# ---------------------------------------------------------------------------

class Raycaster:
    def __init__(self, game):
        self.game    = game
        self.textures = TextureStore()
        self.textures.load_all()

        # Z-buffer (perp distance per screen column)
        self.z_buf = np.full(RENDER_W, 1e9, dtype=np.float32)

        # Pre-allocated framebuffer
        self._fb = np.zeros((RENDER_H, RENDER_W, 3), dtype=np.uint8)
        # Render surface (small)
        self._surf = pygame.Surface((RENDER_W, RENDER_H))

    # ------------------------------------------------------------------
    def render(self, screen: pygame.Surface, sprites: list):
        fb = self._fb
        p  = self.game.player
        gm = self.game.map

        # 1. Floor + ceiling (vectorised per row)
        self._render_floor_ceiling(fb, p)

        # 2. Walls (DDA, per column)
        self._render_walls(fb, p, gm)

        # 3. Sprites (enemies + items)
        self._render_sprites(fb, p, sprites)

        # Blit framebuffer → small surface → upscale to screen (top area only)
        pygame.surfarray.blit_array(self._surf, fb.transpose(1, 0, 2))
        view_h = SCREEN_H - 36   # bottom 36px reserved for HUD bar
        scaled = pygame.transform.scale(self._surf, (SCREEN_W, view_h))
        screen.blit(scaled, (0, 0))

    # ------------------------------------------------------------------
    def _render_floor_ceiling(self, fb: np.ndarray, p):
        dir_x, dir_y       = p.dir_x, p.dir_y
        plane_x, plane_y   = p.plane_x, p.plane_y
        pos_x, pos_y       = p.pos_x, p.pos_y

        # Leftmost and rightmost ray directions
        rdx0 = dir_x - plane_x
        rdy0 = dir_y - plane_y
        rdx1 = dir_x + plane_x
        rdy1 = dir_y + plane_y

        floor_tex   = self.textures.floor
        ceiling_tex = self.textures.ceiling

        xs = np.arange(RENDER_W, dtype=np.float32)

        for y in range(HALF_RH, RENDER_H):
            p_below = y - HALF_RH
            if p_below == 0:
                p_below = 0.5
            row_dist = HALF_RH / p_below

            step_x = row_dist * (rdx1 - rdx0) / RENDER_W
            step_y = row_dist * (rdy1 - rdy0) / RENDER_W

            fx = pos_x + row_dist * rdx0 + step_x * xs
            fy = pos_y + row_dist * rdy0 + step_y * xs

            tx = fx.astype(np.int32) & (TEX_W - 1)
            ty = fy.astype(np.int32) & (TEX_H - 1)

            # Clamp (safety)
            np.clip(tx, 0, TEX_W - 1, out=tx)
            np.clip(ty, 0, TEX_H - 1, out=ty)

            f_col = floor_tex[tx, ty].copy()      # (RENDER_W, 3)
            c_col = ceiling_tex[tx, ty].copy()

            # Fog
            t_fog = max(0.0, min(1.0, (row_dist - FOG_START) / (FOG_END - FOG_START)))
            if t_fog > 0:
                f_col = np.clip(
                    f_col.astype(np.float32) * (1.0 - t_fog) + _FOG * t_fog,
                    0, 255
                ).astype(np.uint8)
                c_col = np.clip(
                    c_col.astype(np.float32) * (1.0 - t_fog) + _FOG * t_fog,
                    0, 255
                ).astype(np.uint8)

            fb[y, :]               = f_col
            fb[RENDER_H - 1 - y, :] = c_col

    # ------------------------------------------------------------------
    def _render_walls(self, fb: np.ndarray, p, gm):
        dir_x, dir_y     = p.dir_x, p.dir_y
        plane_x, plane_y = p.plane_x, p.plane_y
        pos_x, pos_y     = p.pos_x, p.pos_y

        self.z_buf[:] = 1e9   # reset Z-buffer

        for x in range(RENDER_W):
            # Camera x ∈ [-1, 1]
            cam_x  = 2.0 * x / RENDER_W - 1.0
            ray_dx = dir_x + plane_x * cam_x
            ray_dy = dir_y + plane_y * cam_x

            map_x = int(pos_x)
            map_y = int(pos_y)

            ddx = 1e30 if ray_dx == 0 else abs(1.0 / ray_dx)
            ddy = 1e30 if ray_dy == 0 else abs(1.0 / ray_dy)

            if ray_dx < 0:
                step_x  = -1
                side_dx = (pos_x - map_x) * ddx
            else:
                step_x  = 1
                side_dx = (map_x + 1.0 - pos_x) * ddx

            if ray_dy < 0:
                step_y  = -1
                side_dy = (pos_y - map_y) * ddy
            else:
                step_y  = 1
                side_dy = (map_y + 1.0 - pos_y) * ddy

            hit   = False
            side  = 0
            tile  = 0

            for _ in range(MAX_DEPTH):
                if side_dx < side_dy:
                    side_dx += ddx
                    map_x   += step_x
                    side     = 0
                else:
                    side_dy += ddy
                    map_y   += step_y
                    side     = 1

                if not (0 <= map_x < MAP_W and 0 <= map_y < MAP_H):
                    break
                tile = gm.get_tile(map_x, map_y)
                if tile > 0:
                    hit = True
                    break

            if not hit:
                continue

            # Perpendicular distance (removes fisheye)
            perp = (side_dx - ddx) if side == 0 else (side_dy - ddy)
            perp = max(0.0001, perp)
            self.z_buf[x] = perp

            line_h = int(RENDER_H / perp)
            draw_s = max(0,         HALF_RH - line_h // 2)
            draw_e = min(RENDER_H,  HALF_RH + line_h // 2)
            col_h  = draw_e - draw_s
            if col_h <= 0:
                continue

            # Texture
            tex = self.textures.wall(tile)

            # Wall hit X coordinate
            if side == 0:
                wall_x = pos_y + perp * ray_dy
            else:
                wall_x = pos_x + perp * ray_dx
            wall_x -= math.floor(wall_x)

            tex_x = int(wall_x * TEX_W)
            if tex_x < 0:
                tex_x = 0
            if tex_x >= TEX_W:
                tex_x = TEX_W - 1
            # Mirror correction
            if (side == 0 and ray_dx > 0) or (side == 1 and ray_dy < 0):
                tex_x = TEX_W - 1 - tex_x

            # Sample texture column  (linear interpolation)
            ty_start = (draw_s - HALF_RH + line_h // 2)
            ty_step  = TEX_H / line_h
            ty_off   = ty_start * ty_step

            ty_idx = (ty_off + np.arange(col_h, dtype=np.float32) * ty_step).astype(np.int32)
            np.clip(ty_idx, 0, TEX_H - 1, out=ty_idx)

            colors = tex[tex_x, ty_idx].copy()   # (col_h, 3)

            # Side-wall darkening
            if side == 1:
                colors = (colors.astype(np.float32) * 0.55).astype(np.uint8)

            # Fog
            t_fog = max(0.0, min(1.0, (perp - FOG_START) / (FOG_END - FOG_START)))
            if t_fog > 0:
                colors = np.clip(
                    colors.astype(np.float32) * (1.0 - t_fog) + _FOG * t_fog,
                    0, 255
                ).astype(np.uint8)

            fb[draw_s:draw_e, x] = colors

    # ------------------------------------------------------------------
    def _render_sprites(self, fb: np.ndarray, p, sprites: list):
        """Billboard sprite rendering with Z-buffer occlusion."""
        if not sprites:
            return

        pos_x, pos_y     = p.pos_x, p.pos_y
        dir_x, dir_y     = p.dir_x, p.dir_y
        plane_x, plane_y = p.plane_x, p.plane_y

        # Inverse determinant of camera matrix
        det = plane_x * dir_y - dir_x * plane_y
        if abs(det) < 1e-6:
            return
        inv_det = 1.0 / det

        # Sort sprites back-to-front
        def _dist2(spr):
            dx = spr.x - pos_x
            dy = spr.y - pos_y
            return dx * dx + dy * dy

        sprites_sorted = sorted(
            [s for s in sprites if getattr(s, 'visible', True)],
            key=_dist2, reverse=True
        )

        for spr in sprites_sorted:
            dx = spr.x - pos_x
            dy = spr.y - pos_y

            # Transform to camera space
            transform_x = inv_det * (dir_y * dx - dir_x * dy)
            transform_y = inv_det * (-plane_y * dx + plane_x * dy)

            if transform_y <= 0.05:   # behind or too close
                continue

            scale = getattr(spr, 'sprite_scale', 1.0)

            # Screen X
            spr_screen_x = int((RENDER_W / 2) * (1.0 + transform_x / transform_y))

            # Size on screen
            spr_h = abs(int(RENDER_H / transform_y * scale))
            spr_w = spr_h

            draw_sx = spr_screen_x - spr_w // 2
            draw_ex = spr_screen_x + spr_w // 2
            draw_sy = max(0,         HALF_RH - spr_h // 2)
            draw_ey = min(RENDER_H,  HALF_RH + spr_h // 2)
            col_h   = draw_ey - draw_sy
            if col_h <= 0:
                continue

            # Get sprite pixel data
            surf = spr.current_sprite()
            sw, sh = surf.get_size()

            try:
                spr_arr = pygame.surfarray.array3d(surf)     # (W, H, 3)
                spr_alp = pygame.surfarray.array_alpha(surf) # (W, H)
            except Exception:
                continue

            # Y sample indices (into sprite texture)
            screen_ys = np.arange(draw_sy, draw_ey)
            ty_spr = ((screen_ys - (HALF_RH - spr_h // 2)) * sh // spr_h).clip(0, sh - 1)

            for stripe in range(max(0, draw_sx), min(RENDER_W, draw_ex)):
                if transform_y >= self.z_buf[stripe]:
                    continue   # occluded by wall

                tx_spr = int((stripe - draw_sx) * sw / spr_w)
                tx_spr = max(0, min(sw - 1, tx_spr))

                colors = spr_arr[tx_spr, ty_spr]     # (col_h, 3)
                alphas = spr_alp[tx_spr, ty_spr]     # (col_h,)
                mask   = alphas > 64

                if not np.any(mask):
                    continue

                # Fog on sprites
                t_fog = max(0.0, min(1.0, (transform_y - FOG_START) / (FOG_END - FOG_START)))
                if t_fog > 0:
                    colors = np.clip(
                        colors.astype(np.float32) * (1.0 - t_fog) + _FOG * t_fog,
                        0, 255
                    ).astype(np.uint8)

                fb[screen_ys[mask], stripe] = colors[mask]
