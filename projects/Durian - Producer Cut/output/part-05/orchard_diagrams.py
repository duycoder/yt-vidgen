"""
orchard_diagrams.py - Bespoke 30fps editorial botanical/mechanical documentary animations
for Durian - Producer Cut, Part 5 (The Catch):

  1) render_slope_net(local_sec, dur)  [Scene 2: 4.58 - 14.00s, 9.42s]
     Steep Penang hillside orchard cutaway showing a ripe durian falling onto the slope,
     rolling downhill, and landing safely inside a flexing orchard catch net.

  2) render_stem_tie(local_sec, dur)   [Scene 3: 14.00 - 33.52s, 19.52s]
     Botanical close-up showing a golden tether tied to the stem, looped over the branch,
     anchored back to the tree trunk — then the stem detaches and the durian drops smoothly
     with damped pendulum physics, suspended safely like a seat belt.

Styled to match Parts 1-4 documentary aesthetic (deep orchard slate, antique parchment ink,
warm olive greens, #FFCC54 gold accent lines, subtle architectural grid, clean PIL anti-aliasing).
"""
from __future__ import annotations

import math
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1920, 1080

BG_DEEP = (16, 25, 24)
BG_MID = (26, 40, 36)
SLOPE_DARK = (42, 54, 42)
SLOPE_TOP = (74, 92, 62)
WOOD_DARK = (64, 48, 36)
WOOD_MID = (94, 72, 52)
WOOD_HI = (126, 98, 70)
LEAF_DARK = (46, 74, 48)
LEAF_MID = (68, 104, 62)
DURIAN_BASE = (146, 152, 64)
DURIAN_LIGHT = (196, 190, 88)
DURIAN_DARK = (86, 96, 44)
GOLD = (255, 204, 84)
GOLD_SOFT = (232, 188, 96)
CREAM = (252, 246, 232)
GRID_LINE = (255, 248, 226, 16)


def _font(size: int, face: str = "arialbd"):
    p = Path(f"C:/Windows/Fonts/{face}.ttf")
    return ImageFont.truetype(str(p if p.exists() else Path("C:/Windows/Fonts/arial.ttf")), max(10, int(size)))


def _smoothstep(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def _make_editorial_backdrop(seed: int = 5) -> Image.Image:
    """Warm deep botanical-slate backdrop with subtle drafting grid & paper grain."""
    yy = np.linspace(-1.0, 1.0, H, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
    glow = np.exp(-(xx ** 2 * 0.65 + (yy + 0.15) ** 2 * 0.85))
    arr = np.zeros((H, W, 3), dtype=np.uint8)
    for c in range(3):
        v = BG_DEEP[c] + (BG_MID[c] - BG_DEEP[c]) * glow
        arr[:, :, c] = np.clip(v, 0, 255).astype(np.uint8)
    rng = np.random.default_rng(seed)
    grain = rng.integers(-3, 4, size=(H // 2, W // 2, 1), dtype=np.int16)
    grain = np.repeat(np.repeat(grain, 2, axis=0), 2, axis=1)
    arr = np.clip(arr.astype(np.int16) + grain, 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, mode="RGB").convert("RGBA")

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for x in range(80, W, 80):
        d.line([(x, 0), (x, H)], fill=GRID_LINE, width=1)
    for y in range(80, H, 80):
        d.line([(0, y), (W, y)], fill=GRID_LINE, width=1)
    img.alpha_composite(ov)
    return img


def _draw_badge(img: Image.Image, text: str, alpha: float = 1.0):
    if alpha <= 0.02:
        return
    f = _font(22, "arialbd")
    pr = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    b = pr.textbbox((0, 0), text, font=f)
    tw, th = b[2] - b[0], b[3] - b[1]
    bw, bh = tw + 38, th + 22
    ov = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.rounded_rectangle((0, 0, bw - 1, bh - 1), radius=5,
                        fill=(14, 21, 20, int(198 * alpha)),
                        outline=(255, 204, 84, int(135 * alpha)), width=1)
    d.text((19 - b[0], 11 - b[1]), text, font=f, fill=(242, 234, 212, int(242 * alpha)))
    img.alpha_composite(ov, (88, 66))


def _draw_callout(img: Image.Image, x: float, y: float, title: str, sub: str = "",
                  alpha: float = 1.0, anchor_pt: tuple[float, float] | None = None):
    if alpha <= 0.02:
        return
    if anchor_pt is not None:
        ov_l = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dl = ImageDraw.Draw(ov_l)
        dl.line([anchor_pt, (x, y)], fill=GOLD + (int(190 * alpha),), width=2)
        ax, ay = anchor_pt
        dl.ellipse([ax - 5, ay - 5, ax + 5, ay + 5], fill=GOLD + (int(240 * alpha),))
        img.alpha_composite(ov_l)

    f1 = _font(26, "arialbd")
    f2 = _font(18, "arial")
    pr = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    b1 = pr.textbbox((0, 0), title, font=f1)
    w1, h1, x1o, y1o = b1[2] - b1[0], b1[3] - b1[1], b1[0], b1[1]
    if sub:
        b2 = pr.textbbox((0, 0), sub, font=f2)
        w2, h2, x2o, y2o = b2[2] - b2[0], b2[3] - b2[1], b2[0], b2[1]
    else:
        w2 = h2 = x2o = y2o = 0
    px, py = 20, 12
    gap = 6 if sub else 0
    bw = max(w1, w2) + px * 2
    bh = h1 + h2 + gap + py * 2
    lx = max(24, min(W - bw - 24, int(x - bw / 2)))
    ly = max(24, min(H - bh - 24, int(y - bh / 2)))
    ov = Image.new("RGBA", (bw + 6, bh + 6), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.rounded_rectangle([3, 3, 3 + bw, 3 + bh], radius=7,
                        fill=(12, 19, 18, int(228 * alpha)),
                        outline=GOLD + (int(205 * alpha),), width=2)
    d.text((3 + (bw - w1) // 2 - x1o, 3 + py - y1o), title, font=f1, fill=CREAM + (int(255 * alpha),))
    if sub:
        d.text((3 + (bw - w2) // 2 - x2o, 3 + py + h1 + gap - y2o), sub, font=f2, fill=GOLD + (int(235 * alpha),))
    img.alpha_composite(ov, (lx - 3, ly - 3))


def _make_durian_sprite(radius: int = 92) -> Image.Image:
    """High-detail editorial botanical durian sprite (RGBA) with pyramidal spikes, warm highlights & woody stem."""
    s = radius * 3
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = s // 2, int(s * 0.54)
    rx, ry = int(radius * 0.90), int(radius * 1.06)

    # Outer ring of pyramidal thorns
    n_sp = 28
    for i in range(n_sp):
        ang = 2 * math.pi * i / n_sp
        bx0 = cx + math.cos(ang - 0.10) * (rx * 0.90)
        by0 = cy + math.sin(ang - 0.10) * (ry * 0.90)
        bx1 = cx + math.cos(ang + 0.10) * (rx * 0.90)
        by1 = cy + math.sin(ang + 0.10) * (ry * 0.90)
        tip_scale = 1.17 + 0.04 * math.sin(i * 3.1)
        tx = cx + math.cos(ang) * (rx * tip_scale)
        ty = cy + math.sin(ang) * (ry * tip_scale)
        lit = 0.5 + 0.5 * math.cos(ang + 2.15)
        col = tuple(int(DURIAN_DARK[c] + (DURIAN_LIGHT[c] - DURIAN_DARK[c]) * lit) for c in range(3)) + (255,)
        d.polygon([(bx0, by0), (tx, ty), (bx1, by1)], fill=col, outline=(52, 58, 30, 220))

    # Main ovoid body with soft directional shading
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=DURIAN_BASE + (255,), outline=(62, 68, 34, 240), width=3)
    # Warm sun-side highlight
    d.ellipse([cx - int(rx * 0.72), cy - int(ry * 0.72), cx + int(rx * 0.28), cy + int(ry * 0.35)],
              fill=DURIAN_LIGHT + (110,))
    # Shadow crescent bottom-right
    d.arc([cx - int(rx * 0.88), cy - int(ry * 0.88), cx + int(rx * 0.88), cy + int(ry * 0.88)],
          start=350, end=125, fill=DURIAN_DARK + (150,), width=14)

    # Interior rows of botanical pyramidal thorns (giving genuine durian 3D texture)
    for ring_r, count in ((0.68, 16), (0.42, 10), (0.18, 4)):
        for i in range(count):
            ang = 2 * math.pi * (i + 0.35 * ring_r) / count
            px = cx + math.cos(ang) * rx * ring_r
            py = cy + math.sin(ang) * ry * ring_r
            sz = max(5, int(radius * 0.115))
            d.polygon([(px - sz, py + sz * 0.6), (px, py - sz * 0.85), (px + sz, py + sz * 0.6)],
                      fill=(178, 174, 78, 220), outline=(74, 82, 38, 195))
            d.line([(px, py - sz * 0.85), (px + sz * 0.55, py + sz * 0.55)], fill=(70, 76, 36, 170), width=2)

    # Subtle vertical suture seam
    d.arc([cx - int(rx * 0.25), cy - int(ry * 0.92), cx + int(rx * 0.25), cy + int(ry * 0.92)],
          start=265, end=95, fill=(76, 80, 38, 130), width=2)

    # Thick woody fruit stem attached to top of durian
    stem_top = cy - ry - int(radius * 0.52)
    stem_bot = cy - ry + 6
    d.polygon([
        (cx - 10, stem_top), (cx + 10, stem_top),
        (cx + 16, stem_bot), (cx - 16, stem_bot),
    ], fill=WOOD_MID + (255,), outline=WOOD_DARK + (255,))
    # Stem ring collar (abscission swelling)
    d.rounded_rectangle([cx - 14, stem_top + int(radius * 0.14), cx + 14, stem_top + int(radius * 0.26)],
                        radius=4, fill=WOOD_HI + (255,), outline=WOOD_DARK + (255,))
    return img


class OrchardDiagrams:
    """Pre-builds static backgrounds & high-detail sprites for silky-smooth 30fps rendering."""

    def __init__(self):
        self.bg_slope, self.slope_fn = self._build_slope_bg()
        self.bg_tie = self._build_stem_tie_bg()
        self.durian_small = _make_durian_sprite(radius=38)
        self.durian_large = _make_durian_sprite(radius=92)

    def _build_slope_bg(self):
        img = _make_editorial_backdrop(seed=51)
        d = ImageDraw.Draw(img)

        # Distant misty Penang hills silhouette
        hill1 = [(0, 560), (260, 470), (580, 520), (960, 445), (1380, 540), (1720, 480), (W, 530), (W, H), (0, H)]
        d.polygon(hill1, fill=(26, 40, 36, 255))
        hill2 = [(0, 620), (380, 545), (820, 600), (1280, 565), (1650, 640), (W, 610), (W, H), (0, H)]
        d.polygon(hill2, fill=(32, 46, 38, 255))

        # Foreground steep orchard slope: y(x) descending smoothly from left (x=0, y=560) to right (x=1920, y=975)
        def slope_y(x: float) -> float:
            u = x / W
            return 555.0 + 425.0 * (u ** 0.92) + 18.0 * math.sin(u * math.pi * 1.4)

        slope_pts = [(x, slope_y(x)) for x in range(0, W + 20, 20)] + [(W, H), (0, H)]
        d.polygon(slope_pts, fill=SLOPE_DARK + (255,))
        # Lush grassy top contour rim
        top_line = [(x, slope_y(x)) for x in range(0, W + 20, 20)]
        d.line(top_line, fill=SLOPE_TOP + (255,), width=9)
        d.line([(x, y + 7) for x, y in top_line], fill=(54, 70, 50, 220), width=5)

        # Two tall durian orchard trees standing on the upper slope (left & center-left)
        def draw_tree(tx: int, trunk_h: int, canopy_r: int):
            ty = int(slope_y(tx))
            # Trunk
            d.polygon([
                (tx - 24, ty + 14), (tx + 24, ty + 14),
                (tx + 12, ty - trunk_h), (tx - 12, ty - trunk_h),
            ], fill=WOOD_DARK + (255,), outline=(44, 34, 24, 255))
            # Main horizontal limbs
            by = ty - int(trunk_h * 0.72)
            d.line([(tx, by), (tx + int(canopy_r * 0.82), by - 32)], fill=WOOD_MID + (255,), width=14)
            d.line([(tx, by + 25), (tx - int(canopy_r * 0.65), by - 12)], fill=WOOD_MID + (255,), width=12)
            # Layered botanical canopy puffs
            for ox, oy, rx, ry, col in (
                (-int(canopy_r * 0.45), -trunk_h + 15, int(canopy_r * 0.65), int(canopy_r * 0.42), LEAF_DARK),
                (int(canopy_r * 0.42), -trunk_h + 25, int(canopy_r * 0.72), int(canopy_r * 0.44), LEAF_DARK),
                (0, -trunk_h - 32, int(canopy_r * 0.85), int(canopy_r * 0.50), LEAF_MID),
                (int(canopy_r * 0.30), -trunk_h - 10, int(canopy_r * 0.55), int(canopy_r * 0.36), (82, 118, 70)),
            ):
                d.ellipse([tx + ox - rx, ty + oy - ry, tx + ox + rx, ty + oy + ry], fill=col + (242,))

        draw_tree(310, 355, 220)
        draw_tree(820, 385, 245)

        # Small decorative fruits still on left tree
        for fx, fy in ((240, 290), (415, 278), (745, 340)):
            d.ellipse([fx - 14, fy - 17, fx + 14, fy + 17], fill=DURIAN_BASE + (235,), outline=(62, 68, 34, 255), width=2)

        # Wooden net-support stakes downslope (at x=1160 and x=1635)
        for sx, sh in ((1150, 175), (1650, 195)):
            sy = int(slope_y(sx))
            d.line([(sx, sy + 18), (sx + 10, sy - sh)], fill=WOOD_HI + (255,), width=11)
            d.line([(sx, sy + 18), (sx + 10, sy - sh)], fill=WOOD_DARK + (190,), width=3)

        return img, slope_y

    def _build_stem_tie_bg(self) -> Image.Image:
        img = _make_editorial_backdrop(seed=52)
        d = ImageDraw.Draw(img)

        # Thick sturdy tree trunk on the right side (x=1470..1690)
        d.polygon([
            (1475, 0), (1695, 0), (1730, H), (1445, H),
        ], fill=WOOD_DARK + (255,), outline=(44, 34, 24, 255))
        # Subtle bark texture streaks
        for bx, col in ((1505, WOOD_MID), (1560, (52, 38, 28)), (1615, WOOD_MID), (1655, (48, 36, 26))):
            d.line([(bx, 0), (bx - 12, H)], fill=col + (120,), width=6)

        # Massive horizontal branch extending left from the trunk (y=230..295, x=260..1510)
        branch_pts = [
            (1505, 195), (1120, 222), (760, 232), (340, 254), (210, 272),
            (210, 304), (360, 306), (760, 298), (1140, 306), (1505, 326),
        ]
        d.polygon(branch_pts, fill=WOOD_MID + (255,), outline=WOOD_DARK + (255,))
        # Top warm light rim along branch
        d.line([(1500, 200), (1120, 226), (760, 236), (340, 258)], fill=WOOD_HI + (180,), width=6)

        # Botanical durian leaves sprouting gracefully from upper branch
        def draw_leaf(lx: int, ly: int, ang_deg: float, length: int = 155, col=LEAF_MID):
            rad = math.radians(ang_deg)
            ca, sa = math.cos(rad), math.sin(rad)
            pts = []
            for u, w in ((0.0, 0), (0.25, 22), (0.55, 26), (0.82, 14), (1.0, 0), (0.82, -14), (0.55, -26), (0.25, -22)):
                px = lx + ca * (u * length) - sa * w
                py = ly + sa * (u * length) + ca * w
                pts.append((px, py))
            d.polygon(pts, fill=col + (235,), outline=(36, 56, 36, 220))
            d.line([(lx, ly), (lx + ca * length * 0.92, ly + sa * length * 0.92)], fill=(116, 148, 92, 165), width=2)

        for lx, ly, ang, ln, col in (
            (460, 248, -145, 165, LEAF_DARK),
            (540, 244, -120, 150, LEAF_MID),
            (630, 240, -52, 160, LEAF_DARK),
            (1080, 225, -135, 175, LEAF_DARK),
            (1170, 220, -60, 165, LEAF_MID),
            (1260, 215, -35, 155, LEAF_DARK),
            (370, 275, 150, 150, LEAF_MID),
        ):
            draw_leaf(lx, ly, ang, ln, col)

        # Woody abscission attachment node on underside of branch at x=825, y=296
        d.ellipse([805, 286, 845, 312], fill=WOOD_DARK + (255,), outline=WOOD_HI + (190,), width=2)
        return img

    def render_slope_net(self, local_sec: float, dur: float) -> np.ndarray:
        """
        Scene 2 (4.58 - 14.00s, dur 9.42s):
          0.00 - 2.20s ("That's a net."): Hillside orchard + net highlights gently
          2.20 - 6.10s ("On a slope like this, a ripe durian can hit the ground and roll downhill."):
                       Fruit detaches from right tree (x=945, y=380), drops onto slope (x=945, y=754),
                       rolls downhill to the net (x=945 -> 1390)!
          6.10 - 9.42s ("The net catches it before things get expensive."):
                       Net flexes downward smoothly to cradle the fruit safely!
        """
        img = self.bg_slope.copy()
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)

        # Net endpoints between stakes (1160, y=645) and (1660, y=735)
        nx0, ny0 = 1160.0, 645.0
        nx1, ny1 = 1660.0, 738.0

        # Compute durian trajectory & dynamic net sag
        t_drop0 = 2.40
        t_hit = 3.55
        t_net_enter = 5.95
        t_settle = 7.40

        sag_extra = 0.0
        angle_deg = 0.0

        if local_sec < t_drop0:
            # Hanging peacefully on branch of upper-right tree
            fx, fy = 950.0, 388.0
        elif local_sec < t_hit:
            # Accelerating drop under gravity
            u = (local_sec - t_drop0) / (t_hit - t_drop0)
            fx = 950.0
            y_ground = self.slope_fn(fx) - 34.0
            fy = 388.0 + (y_ground - 388.0) * (u * u)
        elif local_sec < t_net_enter:
            # Rolling smoothly downhill along slope toward the net!
            u = (local_sec - t_hit) / (t_net_enter - t_hit)
            # Slight acceleration downslope
            u_e = u * (0.75 + 0.25 * u)
            fx = 950.0 + (1250.0 - 950.0) * u_e
            # Tiny first bounce right after impact
            bounce = abs(math.sin(u * math.pi * 2.0)) * 28.0 * max(0.0, 1.0 - u * 2.5)
            fy = self.slope_fn(fx) - 34.0 - bounce
            angle_deg = -u_e * 390.0
        else:
            # Enters net pocket -> slides into hammock center & net flexes smoothly under weight!
            u = min(1.0, (local_sec - t_net_enter) / (t_settle - t_net_enter))
            u_s = _smoothstep(u)
            fx = 1250.0 + (1405.0 - 1250.0) * u_s
            # Damped elastic net sag when catching the fruit
            osc = math.sin(max(0.0, local_sec - t_net_enter) * 5.2) * math.exp(-max(0.0, local_sec - t_net_enter) * 1.45)
            sag_extra = 68.0 * u_s + 22.0 * osc
            mid_y = ny0 + (ny1 - ny0) * ((fx - nx0) / (nx1 - nx0))
            fy = mid_y + 42.0 + sag_extra - 32.0
            angle_deg = -390.0 - 95.0 * u_s

        # Draw suspended orchard catch net (quadratic catenary curve with crisp mesh grid)
        base_sag = 48.0 + sag_extra
        def net_y(u: float) -> float:
            return ny0 + (ny1 - ny0) * u + 4.0 * base_sag * u * (1.0 - u)

        # Glowing highlight around net when Puck says "That's a net."
        net_glow = _smoothstep((local_sec - 0.15) / 0.55)
        upper_pts = [(nx0 + (nx1 - nx0) * (i / 32), net_y(i / 32)) for i in range(33)]
        lower_pts = [(x, y + 44) for x, y in upper_pts]
        # Semi-transparent net body + diamond mesh cords
        d.polygon(upper_pts + lower_pts[::-1], fill=(22, 34, 30, 110))
        cord_col = (int(155 + 100 * net_glow), int(165 + 39 * net_glow), int(120 - 36 * net_glow), 215)
        for i in range(0, 33, 2):
            p_top = upper_pts[i]
            p_bot = lower_pts[min(32, i + 2)]
            d.line([p_top, p_bot], fill=(220, 212, 185, 115), width=2)
            p_bot2 = lower_pts[max(0, i - 2)]
            d.line([p_top, p_bot2], fill=(220, 212, 185, 115), width=2)
        d.line(upper_pts, fill=cord_col, width=5)
        d.line(lower_pts, fill=(195, 185, 152, 175), width=3)

        # Subtle dashed drop guide that gently fades out once the fruit settles in the net
        if local_sec >= t_drop0:
            fade_in = min(1.0, (local_sec - t_drop0) / 0.45)
            fade_out = 1.0 - _smoothstep((local_sec - 6.6) / 1.4)
            trail_alpha = int(135 * fade_in * fade_out)
            if trail_alpha > 4:
                y_end = min(fy, self.slope_fn(950) - 34)
                for y_d in range(388, int(y_end), 18):
                    d.line([(950, y_d), (950, min(y_d + 9, y_end))], fill=GOLD + (trail_alpha,), width=2)

        img.alpha_composite(ov)

        # Paste rotating durian sprite smoothly at (fx, fy)
        rot = self.durian_small.rotate(angle_deg, resample=Image.BICUBIC, expand=False)
        img.alpha_composite(rot, (int(fx - rot.width // 2), int(fy - rot.height // 2)))

        # Crisp editorial callout tags
        _draw_badge(img, "ORCHARD DIAGRAM  ·  HILLSIDE NET",
                    _smoothstep((local_sec - 0.20) / 0.45) * (1.0 - _smoothstep((local_sec - (dur - 0.65)) / 0.45)))

        net_lbl_a = _smoothstep((local_sec - 0.35) / 0.45) * (1.0 - _smoothstep((local_sec - (dur - 0.65)) / 0.45))
        _draw_callout(img, 1435, 520, "CATCHING NET", "Stops ripe fruit rolling downhill",
                      net_lbl_a, anchor_pt=(1410, net_y(0.5)))

        if local_sec >= 6.45:
            safe_a = _smoothstep((local_sec - 6.45) / 0.45) * (1.0 - _smoothstep((local_sec - (dur - 0.65)) / 0.45))
            _draw_callout(img, 1410, 915, "CAUGHT SAFELY", "", safe_a)

        rgb = np.asarray(img.convert("RGB"))
        return rgb[:, :, ::-1].copy()

    def render_stem_tie(self, local_sec: float, dur: float) -> np.ndarray:
        """
        Scene 3 (14.00 - 33.52s, dur 19.52s):
          0.00 -  4.30s ("And for some especially valuable fruit, growers take another step.")
          4.30 -  8.75s ("Follow that string. One end is tied to the stem of a single durian.")
          8.75 - 11.40s ("It runs over the branch and back to the tree.")
         11.55 - 15.20s ("When the stem lets go, the fruit drops and just hangs there.")
         15.70 - 19.52s ("Somebody climbed a tree and put a seat belt on a piece of fruit.")
        """
        img = self.bg_tie.copy()
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)

        # Geometry anchors
        branch_attach = (825.0, 298.0)   # where woody stem meets branch
        branch_over_top = (895.0, 224.0) # where tether loops over top of branch
        trunk_anchor = (1492.0, 412.0)   # where tether is tied back to trunk

        # Fruit rest center before drop: sprite stem top aligns right at branch_attach!
        # In durian_large (r=92, size=276), stem_top is at y = 276*0.54 - 97 - 48 = 4px from center - 145
        stem_offset_y = 144.0
        rest_cx, rest_cy = 825.0, branch_attach[1] + stem_offset_y  # (825, 442)

        t_detach = 11.70
        drop_dist = 235.0  # fruit drops smoothly 235px and hangs safely!

        if local_sec < t_detach:
            # Subtle living breeze sway while still attached
            sway = math.sin(local_sec * 1.1) * 1.2
            fx, fy = rest_cx + sway * 1.6, rest_cy
            ang_deg = sway
            stem_knot = (fx, fy - 122.0)
            detached = False
        else:
            dt = local_sec - t_detach
            detached = True
            # Phase 1: Free fall under gravity for 0.42s until rope catches taut!
            t_catch = 0.42
            if dt < t_catch:
                u = dt / t_catch
                dy = drop_dist * (u * u)
                fx = rest_cx + 12.0 * u
                fy = rest_cy + dy
                ang_deg = -4.0 * u
            else:
                # Phase 2: Realistic damped pendulum swing around the overhead branch pivot!
                tp = dt - t_catch
                # Tiny initial elastic bounce in rope length + smooth pendulum swing
                bounce = math.sin(tp * 9.0) * math.exp(-tp * 3.8) * 14.0
                # Gentle pendulum angle oscillating smoothly and settling into calm breeze
                theta = math.radians(11.5 * math.cos(tp * 2.35) * math.exp(-tp * 0.34) + 1.4 * math.sin(tp * 1.15))
                pivot_x, pivot_y = branch_over_top[0] - 58.0, branch_over_top[1] + 55.0
                rope_len = (rest_cy + drop_dist - pivot_y) + bounce
                fx = pivot_x + math.sin(theta) * rope_len
                fy = pivot_y + math.cos(theta) * rope_len
                ang_deg = math.degrees(theta) * 0.92
            stem_knot = (fx - math.sin(math.radians(ang_deg)) * 118.0,
                         fy - math.cos(math.radians(ang_deg)) * 118.0)

        # Animated golden tether string drawing smoothly from t=4.4s -> 11.2s
        # Path segments:
        #   Seg 1 (4.5 -> 7.6s): knot around stem + gentle slack loop up toward branch
        #   Seg 2 (8.6 -> 10.0s): runs up and over top of branch
        #   Seg 3 (10.0 -> 11.3s): runs smoothly across and ties onto the main tree trunk!
        p_rope1 = _smoothstep((local_sec - 4.65) / 2.2)
        p_rope2 = _smoothstep((local_sec - 8.55) / 1.45)
        p_rope3 = _smoothstep((local_sec - 9.85) / 1.35)

        def draw_rope_poly(pts, progress: float, width: int = 7):
            if progress <= 0.01:
                return
            # Compute cumulative length and draw smoothly up to progress
            lens = [0.0]
            for i in range(1, len(pts)):
                lens.append(lens[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
            target = lens[-1] * progress
            out = [pts[0]]
            for i in range(1, len(pts)):
                if lens[i] <= target:
                    out.append(pts[i])
                else:
                    u = (target - lens[i - 1]) / max(lens[i] - lens[i - 1], 1e-6)
                    out.append((pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * u,
                                pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * u))
                    break
            if len(out) >= 2:
                # Subtle dark outline + bright golden-amber cord
                d.line(out, fill=(28, 22, 14, 210), width=width + 4, joint="curve")
                d.line(out, fill=GOLD + (250,), width=width, joint="curve")
                # Glowing tip while actively drawing
                if 0.02 < progress < 0.99:
                    ex, ey = out[-1]
                    d.ellipse([ex - 11, ey - 11, ex + 11, ey + 11], fill=GOLD + (110,))
                    d.ellipse([ex - 5, ey - 5, ex + 5, ey + 5], fill=CREAM + (255,))

        # Before drop, tether has a little natural slack curve connecting seamlessly to branch point; once dropped, taut!
        join_pt = (branch_over_top[0] - 12, branch_over_top[1] + 52)
        if not detached:
            slack_pts = [
                stem_knot,
                (stem_knot[0] + 36, stem_knot[1] + 18),
                (stem_knot[0] + 56, stem_knot[1] - 10),
                join_pt,
            ]
        else:
            slack_pts = [
                stem_knot,
                ((stem_knot[0] + join_pt[0]) / 2, (stem_knot[1] + join_pt[1]) / 2),
                join_pt,
            ]

        over_branch_pts = [
            join_pt,
            (branch_over_top[0] - 6, branch_over_top[1] + 6),
            (branch_over_top[0] + 18, branch_over_top[1] - 4),
            (branch_over_top[0] + 54, branch_over_top[1] + 14),
        ]

        to_trunk_pts = [
            (branch_over_top[0] + 54, branch_over_top[1] + 14),
            (1180, 295 if not detached else 276),
            (1360, 355 if not detached else 344),
            trunk_anchor,
        ]

        # Draw rope behind/over branch cleanly
        draw_rope_poly(slack_pts, p_rope1, width=7)
        draw_rope_poly(over_branch_pts, p_rope2, width=7)
        draw_rope_poly(to_trunk_pts, p_rope3, width=7)

        # Draw knot wraps at trunk anchor once tied
        if p_rope3 > 0.92:
            ka = (p_rope3 - 0.92) / 0.08
            tx, ty = trunk_anchor
            for dy in (-10, 0, 10):
                d.line([(tx - 16, ty + dy), (tx + 175, ty + dy + 8)],
                       fill=GOLD + (int(240 * ka),), width=6)

        img.alpha_composite(ov)

        # Composite rotated durian sprite
        rot = self.durian_large.rotate(-ang_deg, resample=Image.BICUBIC, expand=False)
        img.alpha_composite(rot, (int(fx - rot.width // 2), int(fy - rot.height // 2)))

        # Draw golden knot bands around the durian stem ON TOP of the sprite
        if p_rope1 > 0.10:
            ov2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d2 = ImageDraw.Draw(ov2)
            ka = min(1.0, (p_rope1 - 0.10) / 0.35)
            kx, ky = stem_knot
            for dy in (-7, 0, 7):
                d2.line([(kx - 16, ky + dy), (kx + 16, ky + dy + 2)],
                        fill=GOLD + (int(250 * ka),), width=5)
            img.alpha_composite(ov2)

        # Subtle detachment indicator right at abscission point when stem lets go
        if detached and (local_sec - t_detach) < 2.2:
            da = 1.0 - _smoothstep((local_sec - t_detach - 0.2) / 1.8)
            ov3 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d3 = ImageDraw.Draw(ov3)
            bx, by = branch_attach
            rr = 14 + (local_sec - t_detach) * 26
            d3.ellipse([bx - rr, by - rr, bx + rr, by + rr], outline=GOLD + (int(210 * da),), width=2)
            img.alpha_composite(ov3)

        # Calm, clean documentary callouts timed to Puck's explanation (zero clutter — only 1-2 active at a time!)
        _draw_badge(img, "ORCHARD DIAGRAM  ·  STEM TIE",
                    _smoothstep((local_sec - 0.25) / 0.45) * (1.0 - _smoothstep((local_sec - (dur - 0.65)) / 0.45)))

        # Callout 1: "1 · TIED TO STEM" (5.6 - 9.1s)
        c1 = _smoothstep((local_sec - 5.65) / 0.45) * (1.0 - _smoothstep((local_sec - 8.75) / 0.45))
        _draw_callout(img, 505, 365, "1 · TIED TO STEM", "", c1, anchor_pt=(stem_knot[0] - 18, stem_knot[1]))

        # Callout 2: "2 · OVER THE BRANCH" (8.9 - 11.4s)
        c2 = _smoothstep((local_sec - 8.90) / 0.45) * (1.0 - _smoothstep((local_sec - 11.1) / 0.45))
        _draw_callout(img, 960, 125, "2 · OVER THE BRANCH", "", c2, anchor_pt=branch_over_top)

        # Callout 3: "3 · BACK TO THE TREE" (10.1 - 14.5s)
        c3 = _smoothstep((local_sec - 10.15) / 0.45) * (1.0 - _smoothstep((local_sec - 14.4) / 0.50))
        _draw_callout(img, 1295, 535, "3 · ANCHORED TO TREE", "", c3, anchor_pt=trunk_anchor)

        # Final callout once suspended safely (15.4 - 18.8s, "seat belt on a piece of fruit")
        c4 = _smoothstep((local_sec - 15.20) / 0.50) * (1.0 - _smoothstep((local_sec - (dur - 0.65)) / 0.50))
        _draw_callout(img, 455, 685, "SUSPENDED ON DROP", "Natural ripeness without bruising",
                      c4, anchor_pt=(fx - 105, fy))

        rgb = np.asarray(img.convert("RGB"))
        return rgb[:, :, ::-1].copy()


if __name__ == "__main__":
    od = OrchardDiagrams()
    # Preview 4 key moments: net highlight, net catch, rope tied, suspended pendulum swing
    f1 = cv2.resize(od.render_slope_net(1.4, 9.42), (960, 540))
    f2 = cv2.resize(od.render_slope_net(7.2, 9.42), (960, 540))
    f3 = cv2.resize(od.render_stem_tie(10.8, 19.52), (960, 540))
    f4 = cv2.resize(od.render_stem_tie(16.2, 19.52), (960, 540))
    grid = np.vstack([np.hstack([f1, f2]), np.hstack([f3, f4])])
    out = Path(__file__).resolve().parent / "diagrams_preview.jpg"
    cv2.imwrite(str(out), grid)
    print("Saved", out)
