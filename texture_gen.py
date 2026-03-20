"""
Procedural texture + sprite generation for 1981.
Run once at first launch; skips files that already exist.
All assets saved under assets/textures/ and assets/sprites/.
"""
import os
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

from settings import (
    TEXTURES_DIR, SPRITES_DIR,
    TEX_W, TEX_H,
    BASE_DIR,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _ensure_dirs():
    os.makedirs(TEXTURES_DIR, exist_ok=True)
    os.makedirs(SPRITES_DIR, exist_ok=True)


def _save(img: Image.Image, path: str):
    img.save(path)


def _noise(w, h, lo=0, hi=255, seed=0):
    rng = np.random.default_rng(seed)
    return rng.integers(lo, hi, (h, w), dtype=np.uint8)


def _fbm(w, h, octaves=4, seed=0):
    """Fractal brownian-motion noise, values 0-255."""
    rng = np.random.default_rng(seed)
    result = np.zeros((h, w), dtype=np.float32)
    amp = 1.0
    freq = 1
    total_amp = 0.0
    for _ in range(octaves):
        n = rng.random((h // freq + 1, w // freq + 1)).astype(np.float32)
        # Stretch to (h, w)
        from PIL import Image as _I
        n_img = _I.fromarray((n * 255).astype(np.uint8), 'L')
        n_img = n_img.resize((w, h), _I.BILINEAR)
        result += amp * np.array(n_img, dtype=np.float32)
        total_amp += amp * 255
        amp *= 0.5
        freq *= 2
    result = (result / total_amp * 255).astype(np.uint8)
    return result


def _tint(arr_gray: np.ndarray, r, g, b) -> np.ndarray:
    """Tint a grayscale (H,W) array with colour → (H,W,3) uint8."""
    rgb = np.stack([arr_gray, arr_gray, arr_gray], axis=-1).astype(np.float32)
    rgb[:, :, 0] = np.clip(rgb[:, :, 0] * r / 128, 0, 255)
    rgb[:, :, 1] = np.clip(rgb[:, :, 1] * g / 128, 0, 255)
    rgb[:, :, 2] = np.clip(rgb[:, :, 2] * b / 128, 0, 255)
    return rgb.astype(np.uint8)


# ---------------------------------------------------------------------------
# Wall textures
# ---------------------------------------------------------------------------

def gen_concrete(path, seed=1, damage=0.3, stain_color=(60, 55, 50)):
    """Poured concrete slab with mortar lines, cracks, and stains."""
    rng = np.random.default_rng(seed)
    noise = _fbm(TEX_W, TEX_H, octaves=5, seed=seed)
    # Base concrete grey
    base = _tint(noise, 80, 76, 70)

    img = Image.fromarray(base, 'RGB')
    draw = ImageDraw.Draw(img)

    # Horizontal mortar lines every 10-14 px
    y = rng.integers(6, 10)
    while y < TEX_H:
        lh = rng.integers(1, 3)
        shade = rng.integers(30, 50)
        draw.rectangle([0, y, TEX_W - 1, y + lh], fill=(shade, shade - 4, shade - 8))
        y += rng.integers(10, 16)

    # Vertical cracks
    for _ in range(rng.integers(1, 4)):
        cx = rng.integers(4, TEX_W - 4)
        py = 0
        while py < TEX_H:
            cy = rng.integers(1, 4)
            draw.line([(cx, py), (cx + rng.integers(-1, 2), py + cy)],
                      fill=(35, 32, 28), width=1)
            py += cy

    # Stains / damage patches
    if damage > 0:
        for _ in range(int(damage * 25)):
            sx = rng.integers(0, TEX_W)
            sy = rng.integers(0, TEX_H)
            sr = rng.integers(2, 7)
            col = tuple(int(c + rng.integers(-15, 15)) for c in stain_color)
            col = tuple(max(0, min(255, c)) for c in col)
            draw.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=col)

    img = img.filter(ImageFilter.SMOOTH_MORE)
    _save(img, path)


def gen_metal_wall(path, seed=10):
    """Riveted metal panel."""
    rng = np.random.default_rng(seed)
    noise = _fbm(TEX_W, TEX_H, octaves=3, seed=seed)
    base = _tint(noise, 68, 72, 75)
    img = Image.fromarray(base, 'RGB')
    draw = ImageDraw.Draw(img)

    # Panel seams (horizontal and vertical grid)
    for y in range(0, TEX_H, 32):
        draw.line([(0, y), (TEX_W, y)], fill=(35, 38, 40), width=2)
    for x in range(0, TEX_W, 32):
        draw.line([(x, 0), (x, TEX_H)], fill=(35, 38, 40), width=2)

    # Rivets at grid intersections
    for y in range(4, TEX_H, 32):
        for x in range(4, TEX_W, 32):
            draw.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(55, 58, 62))
            draw.point((x, y), fill=(90, 95, 100))

    # Rust streaks
    for _ in range(rng.integers(3, 7)):
        rx = rng.integers(0, TEX_W)
        for ry in range(rng.integers(0, TEX_H // 2), TEX_H):
            if rng.random() < 0.7:
                w = rng.integers(1, 3)
                draw.line([(rx, ry), (rx + w, ry + 1)],
                          fill=(100, 55, 20))

    _save(img, path)


def gen_brick(path, seed=20):
    """Old brick wall with mortar."""
    rng = np.random.default_rng(seed)
    img = Image.new('RGB', (TEX_W, TEX_H), (78, 38, 28))
    draw = ImageDraw.Draw(img)

    BH, BW = 10, 22   # brick height, width
    for row in range(TEX_H // BH + 1):
        offset = (BW // 2) * (row % 2)
        y0 = row * BH
        for col in range(-1, TEX_W // BW + 2):
            x0 = col * BW - offset
            shade = rng.integers(-15, 15)
            r = max(0, min(255, 75 + shade))
            g = max(0, min(255, 35 + shade // 2))
            b = max(0, min(255, 25 + shade // 3))
            draw.rectangle([x0 + 1, y0 + 1, x0 + BW - 2, y0 + BH - 2],
                           fill=(r, g, b))
        # Mortar lines
        draw.line([(0, y0), (TEX_W, y0)], fill=(50, 45, 42), width=1)

    _save(img, path)


def gen_propaganda(path, seed=30):
    """Concrete wall with a propaganda poster / stencil overlay."""
    # Start from concrete (build in memory, no temp file needed)
    rng = np.random.default_rng(seed + 1)
    noise = _fbm(TEX_W, TEX_H, octaves=5, seed=seed + 1)
    base = _tint(noise, 80, 76, 70)
    img = Image.fromarray(base, 'RGB')
    draw = ImageDraw.Draw(img)

    # Red banner / poster area
    draw.rectangle([6, 8, TEX_W - 6, TEX_H - 8], outline=(160, 20, 20), width=2)
    draw.rectangle([8, 10, TEX_W - 8, 20], fill=(140, 15, 15))

    # Star
    cx, cy, r = TEX_W // 2, 15, 5
    import math
    pts = []
    for i in range(5):
        angle = math.radians(-90 + i * 72)
        pts.append((cx + r * math.cos(angle), cy + r * math.sin(angle)))
        angle2 = math.radians(-90 + i * 72 + 36)
        pts.append((cx + (r * 0.4) * math.cos(angle2), cy + (r * 0.4) * math.sin(angle2)))
    draw.polygon(pts, fill=(220, 200, 30))

    # Text lines (simulated with rects)
    for i, (yw, col) in enumerate([(28, (160, 20, 20)), (36, (140, 130, 20)),
                                    (44, (160, 20, 20)), (54, (80, 70, 60))]):
        w = TEX_W - 16 - i * 4
        draw.rectangle([8, yw, 8 + w, yw + 5], fill=col)

    _save(img, path)


def gen_door(path, color=(55, 58, 62), accent=(120, 20, 20)):
    """Heavy metal security door."""
    img = Image.new('RGB', (TEX_W, TEX_H), color)
    draw = ImageDraw.Draw(img)

    # Frame
    draw.rectangle([0, 0, TEX_W - 1, TEX_H - 1], outline=(30, 32, 35), width=3)

    # Horizontal reinforcement bars
    for y in (TEX_H // 4, TEX_H // 2, 3 * TEX_H // 4):
        draw.rectangle([3, y - 2, TEX_W - 4, y + 2], fill=(40, 42, 45))

    # Warning stripes on top
    stripe_w = 8
    for i in range(TEX_W // stripe_w + 1):
        x = i * stripe_w
        fill = accent if i % 2 == 0 else (30, 30, 30)
        draw.rectangle([x, 0, x + stripe_w - 1, 6], fill=fill)

    # Handle
    draw.rectangle([TEX_W // 2 - 2, TEX_H // 2 - 8, TEX_W // 2 + 2, TEX_H // 2 + 8],
                   fill=(80, 78, 74))
    draw.ellipse([TEX_W // 2 - 3, TEX_H // 2 - 3, TEX_W // 2 + 3, TEX_H // 2 + 3],
                 fill=(60, 58, 54))

    _save(img, path)


def gen_floor(path, seed=40):
    """Cracked industrial tile floor."""
    rng = np.random.default_rng(seed)
    img = Image.new('RGB', (TEX_W, TEX_H), (52, 48, 44))
    draw = ImageDraw.Draw(img)

    TS = 16  # tile size
    for ty in range(TEX_H // TS + 1):
        for tx in range(TEX_W // TS + 1):
            shade = int(rng.integers(-10, 10))
            r = max(0, min(255, 50 + shade))
            g = max(0, min(255, 46 + shade))
            b = max(0, min(255, 42 + shade))
            x0, y0 = tx * TS, ty * TS
            draw.rectangle([x0 + 1, y0 + 1, x0 + TS - 1, y0 + TS - 1], fill=(r, g, b))
        draw.line([(0, ty * TS), (TEX_W, ty * TS)], fill=(30, 28, 26), width=1)
    for tx in range(TEX_W // TS + 1):
        draw.line([(tx * TS, 0), (tx * TS, TEX_H)], fill=(30, 28, 26), width=1)

    # Random cracks
    for _ in range(rng.integers(3, 8)):
        x1, y1 = rng.integers(0, TEX_W), rng.integers(0, TEX_H)
        x2 = x1 + rng.integers(-12, 12)
        y2 = y1 + rng.integers(-12, 12)
        draw.line([(x1, y1), (x2, y2)], fill=(22, 20, 18), width=1)

    _save(img, path)


def gen_ceiling(path, seed=50):
    """Poured concrete ceiling with pipe shadows."""
    rng = np.random.default_rng(seed)
    noise = _fbm(TEX_W, TEX_H, octaves=4, seed=seed)
    base = _tint(noise, 60, 57, 53)
    img = Image.fromarray(base, 'RGB')
    draw = ImageDraw.Draw(img)

    # Pipe shadows (horizontal)
    for y in (10, 38, 52):
        draw.rectangle([0, y, TEX_W, y + 3], fill=(25, 23, 20))
        draw.rectangle([0, y - 1, TEX_W, y], fill=(45, 43, 40))

    _save(img, path)


# ---------------------------------------------------------------------------
# Enemy sprites  (64×64 RGBA)
# ---------------------------------------------------------------------------

def _draw_human(draw, x0, y0, body_col, hat_col, belt_col,
                leg_spread=0, arm_angle=0, is_attack=False, is_dead=False):
    """Draw a simplified humanoid pixel-art sprite into a PIL ImageDraw."""
    if is_dead:
        # Flat on ground
        draw.ellipse([x0 + 8, y0 + 40, x0 + 56, y0 + 58], fill=(*body_col, 255))
        draw.ellipse([x0 + 4, y0 + 38, x0 + 20, y0 + 50], fill=(*body_col, 255))
        return

    # Head
    draw.ellipse([x0 + 22, y0 + 4, x0 + 42, y0 + 22], fill=(*body_col, 255))
    # Hat/helmet
    draw.rectangle([x0 + 21, y0 + 4, x0 + 43, y0 + 10], fill=(*hat_col, 255))
    # Body
    draw.rectangle([x0 + 20, y0 + 22, x0 + 44, y0 + 40], fill=(*body_col, 255))
    # Belt
    draw.rectangle([x0 + 20, y0 + 38, x0 + 44, y0 + 42], fill=(*belt_col, 255))
    # Legs
    lx = leg_spread
    draw.rectangle([x0 + 20 - lx, y0 + 42, x0 + 30 - lx, y0 + 58], fill=(*body_col, 255))
    draw.rectangle([x0 + 34 + lx, y0 + 42, x0 + 44 + lx, y0 + 58], fill=(*body_col, 255))
    # Boots
    draw.rectangle([x0 + 18 - lx, y0 + 56, x0 + 32 - lx, y0 + 62], fill=(30, 28, 24, 255))
    draw.rectangle([x0 + 32 + lx, y0 + 56, x0 + 46 + lx, y0 + 62], fill=(30, 28, 24, 255))
    # Arms + weapon
    if is_attack:
        draw.rectangle([x0 + 44, y0 + 24, x0 + 58, y0 + 32], fill=(*body_col, 255))
        draw.rectangle([x0 + 56, y0 + 20, x0 + 64, y0 + 30], fill=(50, 45, 40, 255))  # gun
        # Muzzle flash
        draw.ellipse([x0 + 60, y0 + 18, x0 + 70, y0 + 28], fill=(255, 200, 80, 180))
    else:
        draw.rectangle([x0 + 44, y0 + 26, x0 + 52, y0 + 38], fill=(*body_col, 255))
        draw.rectangle([x0 + 50, y0 + 28, x0 + 56, y0 + 36], fill=(50, 45, 40, 255))
    # Eyes (red for menace)
    draw.point((x0 + 28, y0 + 12), fill=(200, 30, 30, 255))
    draw.point((x0 + 36, y0 + 12), fill=(200, 30, 30, 255))


def _sprite_sheet(draw_fn, frames, size=64) -> list:
    """Returns list of PIL RGBA Images."""
    imgs = []
    for kwargs in frames:
        img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        draw_fn(d, 0, 0, **kwargs)
        imgs.append(img)
    return imgs


def gen_guard_sprites(out_dir, seed=0):
    """MILICJA FUNKCJONARIUSZ — basic armed guard."""
    body = (70, 80, 70)      # olive green
    hat  = (50, 58, 50)
    belt = (40, 35, 28)

    frame_defs = [
        dict(body_col=body, hat_col=hat, belt_col=belt, leg_spread=0,  is_attack=False, is_dead=False),  # idle
        dict(body_col=body, hat_col=hat, belt_col=belt, leg_spread=4,  is_attack=False, is_dead=False),  # walk1
        dict(body_col=body, hat_col=hat, belt_col=belt, leg_spread=-4, is_attack=False, is_dead=False),  # walk2
        dict(body_col=body, hat_col=hat, belt_col=belt, leg_spread=0,  is_attack=True,  is_dead=False),  # attack
        dict(body_col=body, hat_col=hat, belt_col=belt, leg_spread=0,  is_attack=False, is_dead=True),   # dead
    ]
    names = ['idle', 'walk1', 'walk2', 'attack', 'dead']
    for name, kwargs in zip(names, frame_defs):
        img = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
        _draw_human(ImageDraw.Draw(img), 0, 0, **kwargs)
        _save(img, os.path.join(out_dir, f'guard_{name}.png'))


def gen_heavy_sprites(out_dir, seed=1):
    """ZOMO — riot-gear heavy unit, slower but tougher."""
    body = (50, 50, 58)      # dark grey armor
    hat  = (30, 30, 38)      # dark helmet
    belt = (38, 33, 28)

    frame_defs = [
        dict(body_col=body, hat_col=hat, belt_col=belt, leg_spread=0,  is_attack=False, is_dead=False),
        dict(body_col=body, hat_col=hat, belt_col=belt, leg_spread=3,  is_attack=False, is_dead=False),
        dict(body_col=body, hat_col=hat, belt_col=belt, leg_spread=-3, is_attack=False, is_dead=False),
        dict(body_col=body, hat_col=hat, belt_col=belt, leg_spread=0,  is_attack=True,  is_dead=False),
        dict(body_col=body, hat_col=hat, belt_col=belt, leg_spread=0,  is_attack=False, is_dead=True),
    ]
    names = ['idle', 'walk1', 'walk2', 'attack', 'dead']
    for name, kwargs in zip(names, frame_defs):
        img = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        _draw_human(draw, 0, 0, **kwargs)
        # Add shield / extra bulk
        if not kwargs['is_dead']:
            draw.rectangle([14, 22, 22, 44], fill=(40, 42, 50, 220))  # left shoulder pad
        _save(img, os.path.join(out_dir, f'heavy_{name}.png'))


def gen_fast_sprites(out_dir, seed=2):
    """AGITATOR — fast melee attacker, crouched posture."""
    body = (80, 45, 45)      # dark red ragged clothing
    hat  = (60, 30, 30)
    belt = (45, 32, 22)

    names = ['idle', 'walk1', 'walk2', 'attack', 'dead']
    for i, name in enumerate(names):
        img = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        attack = (name == 'attack')
        dead   = (name == 'dead')
        spread = [0, 6, -6, 0, 0][i]
        _draw_human(draw, 0, 0,
                    body_col=body, hat_col=hat, belt_col=belt,
                    leg_spread=spread, is_attack=attack, is_dead=dead)
        if not dead:
            # Draw arms lunging forward (melee)
            if attack:
                draw.rectangle([44, 18, 62, 26], fill=(*body, 255))
                draw.ellipse([58, 14, 66, 22], fill=(180, 160, 140, 255))  # fist
        _save(img, os.path.join(out_dir, f'fast_{name}.png'))


def gen_operator_sprites(out_dir, seed=3):
    """FUNKCJONARIUSZ POLITYCZNY — support/operator in civilian dress."""
    body = (55, 48, 38)      # brown coat
    hat  = (42, 36, 28)
    belt = (35, 30, 22)

    names = ['idle', 'walk1', 'walk2', 'attack', 'dead']
    for i, name in enumerate(names):
        img = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        attack = (name == 'attack')
        dead   = (name == 'dead')
        spread = [0, 4, -4, 0, 0][i]
        _draw_human(draw, 0, 0,
                    body_col=body, hat_col=hat, belt_col=belt,
                    leg_spread=spread, is_attack=attack, is_dead=dead)
        # Briefcase in non-attack frames
        if not dead and not attack:
            draw.rectangle([46, 32, 58, 44], fill=(40, 34, 24, 255))
            draw.rectangle([50, 30, 54, 34], fill=(50, 44, 32, 255))
        _save(img, os.path.join(out_dir, f'operator_{name}.png'))


# ---------------------------------------------------------------------------
# Item + pickup sprites
# ---------------------------------------------------------------------------

def gen_item_sprites(out_dir):
    """Keys, health packs, ammo packs."""
    # Red key
    img = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([6, 4, 18, 16], outline=(200, 30, 30, 255), width=2)
    d.line([(14, 10), (26, 10)], fill=(200, 30, 30, 255), width=2)
    d.line([(22, 10), (22, 16)], fill=(200, 30, 30, 255), width=2)
    d.line([(26, 10), (26, 14)], fill=(200, 30, 30, 255), width=2)
    _save(img, os.path.join(out_dir, 'key_red.png'))

    # Yellow key
    img = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([6, 4, 18, 16], outline=(220, 190, 20, 255), width=2)
    d.line([(14, 10), (26, 10)], fill=(220, 190, 20, 255), width=2)
    d.line([(20, 10), (20, 16)], fill=(220, 190, 20, 255), width=2)
    d.line([(24, 10), (24, 14)], fill=(220, 190, 20, 255), width=2)
    _save(img, os.path.join(out_dir, 'key_yellow.png'))

    # Health pack (medkit cross)
    img = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([2, 2, 29, 29], fill=(180, 20, 20, 255))
    d.rectangle([12, 5, 19, 26], fill=(220, 220, 220, 255))
    d.rectangle([5, 12, 26, 19], fill=(220, 220, 220, 255))
    _save(img, os.path.join(out_dir, 'health.png'))

    # Ammo box
    img = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([3, 8, 28, 26], fill=(60, 55, 40, 255))
    d.rectangle([3, 8, 28, 13], fill=(80, 72, 50, 255))
    d.text((6, 14), "AMMO", fill=(180, 160, 30, 255))
    _save(img, os.path.join(out_dir, 'ammo.png'))

    # Exit switch
    img = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([2, 2, 29, 29], fill=(40, 42, 48, 255))
    d.ellipse([8, 8, 23, 23], fill=(20, 180, 20, 255))
    d.ellipse([11, 11, 20, 20], fill=(10, 120, 10, 255))
    _save(img, os.path.join(out_dir, 'exit_switch.png'))


# ---------------------------------------------------------------------------
# Weapon HUD sprites  (displayed at bottom-centre of screen, 160×100)
# ---------------------------------------------------------------------------

def gen_weapon_sprites(out_dir):
    W, H = 160, 100

    # Pistol
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Hand
    d.ellipse([60, 55, 100, 95], fill=(180, 140, 110, 255))
    # Grip
    d.rectangle([75, 45, 90, 70], fill=(50, 45, 40, 255))
    # Barrel
    d.rectangle([88, 40, 120, 50], fill=(40, 38, 35, 255))
    # Sight
    d.rectangle([112, 36, 116, 42], fill=(60, 58, 55, 255))
    _save(img, os.path.join(out_dir, 'weapon_pistol_idle.png'))

    img2 = img.copy()
    d2 = ImageDraw.Draw(img2)
    d2.ellipse([118, 32, 132, 46], fill=(255, 200, 80, 200))   # muzzle flash
    _save(img2, os.path.join(out_dir, 'weapon_pistol_fire.png'))

    # Shotgun
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([40, 55, 100, 95], fill=(180, 140, 110, 255))
    d.rectangle([55, 40, 75, 70], fill=(60, 48, 32, 255))   # wooden stock
    d.rectangle([70, 38, 130, 52], fill=(44, 42, 38, 255))   # barrel double
    d.rectangle([70, 52, 130, 62], fill=(44, 42, 38, 255))
    d.rectangle([125, 34, 132, 44], fill=(55, 52, 48, 255))
    _save(img, os.path.join(out_dir, 'weapon_shotgun_idle.png'))

    img2 = img.copy()
    d2 = ImageDraw.Draw(img2)
    d2.ellipse([126, 28, 148, 48], fill=(255, 200, 80, 220))
    _save(img2, os.path.join(out_dir, 'weapon_shotgun_fire.png'))

    # Machine gun
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([30, 50, 100, 95], fill=(180, 140, 110, 255))
    d.rectangle([40, 38, 68, 68], fill=(44, 42, 38, 255))   # body
    d.rectangle([65, 35, 140, 48], fill=(38, 36, 33, 255))  # barrel
    d.rectangle([50, 60, 62, 80], fill=(38, 36, 33, 255))   # magazine
    d.rectangle([135, 30, 142, 42], fill=(50, 48, 44, 255))
    # Sights
    d.rectangle([68, 30, 72, 37], fill=(60, 58, 55, 255))
    d.rectangle([118, 30, 122, 37], fill=(60, 58, 55, 255))
    _save(img, os.path.join(out_dir, 'weapon_machinegun_idle.png'))

    img2 = img.copy()
    d2 = ImageDraw.Draw(img2)
    d2.ellipse([136, 24, 158, 44], fill=(255, 200, 80, 220))
    _save(img2, os.path.join(out_dir, 'weapon_machinegun_fire.png'))


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def generate_all(force=False):
    _ensure_dirs()

    tasks = [
        # (path, generator_call)
        (os.path.join(TEXTURES_DIR, 'concrete1.png'),
         lambda p: gen_concrete(p, seed=1, damage=0.2)),
        (os.path.join(TEXTURES_DIR, 'concrete2.png'),
         lambda p: gen_concrete(p, seed=2, damage=0.5, stain_color=(50, 48, 42))),
        (os.path.join(TEXTURES_DIR, 'metal.png'),
         lambda p: gen_metal_wall(p, seed=10)),
        (os.path.join(TEXTURES_DIR, 'brick.png'),
         lambda p: gen_brick(p, seed=20)),
        (os.path.join(TEXTURES_DIR, 'propaganda.png'),
         lambda p: gen_propaganda(p, seed=30)),
        (os.path.join(TEXTURES_DIR, 'door_free.png'),
         lambda p: gen_door(p, color=(55, 58, 62), accent=(120, 20, 20))),
        (os.path.join(TEXTURES_DIR, 'door_red.png'),
         lambda p: gen_door(p, color=(60, 30, 30), accent=(180, 20, 20))),
        (os.path.join(TEXTURES_DIR, 'door_yellow.png'),
         lambda p: gen_door(p, color=(55, 52, 28), accent=(200, 170, 20))),
        (os.path.join(TEXTURES_DIR, 'floor.png'),
         lambda p: gen_floor(p, seed=40)),
        (os.path.join(TEXTURES_DIR, 'ceiling.png'),
         lambda p: gen_ceiling(p, seed=50)),
    ]

    for path, fn in tasks:
        if force or not os.path.exists(path):
            print(f"  Generating {os.path.basename(path)} ...")
            fn(path)

    # Enemy sprites
    for gen_fn in [gen_guard_sprites, gen_heavy_sprites,
                   gen_fast_sprites, gen_operator_sprites]:
        gen_fn(SPRITES_DIR)

    gen_item_sprites(SPRITES_DIR)
    gen_weapon_sprites(SPRITES_DIR)

    print("Asset generation complete.")


if __name__ == '__main__':
    generate_all(force=True)
