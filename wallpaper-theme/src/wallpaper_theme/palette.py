"""Turn wallpaper pixels into the named colors the templates use."""

import math
import random

from .color import Color, hue_delta, rgb_to_oklab, to_lch

ANSI_HUES = {"red": 25, "yellow": 90, "green": 145, "cyan": 195, "blue": 260, "magenta": 330}


def kmeans(points, k=10, rounds=12):
    """Cluster OKLab points. Returns (L, C, H, weight) per cluster."""
    rng = random.Random(0)
    if len(points) > 4000:
        points = rng.sample(points, 4000)
    centers = [rng.choice(points)]
    while len(centers) < k:
        dists = [min(sum((p - c) ** 2 for p, c in zip(pt, ct)) for ct in centers) for pt in points]
        total = sum(dists)
        if total == 0:
            break
        pick, acc = rng.random() * total, 0.0
        for pt, d in zip(points, dists):
            acc += d
            if acc >= pick:
                centers.append(pt)
                break

    for _ in range(rounds):
        groups = [[] for _ in centers]
        for pt in points:
            i = min(range(len(centers)), key=lambda j: sum((p - c) ** 2 for p, c in zip(pt, centers[j])))
            groups[i].append(pt)
        centers = [tuple(sum(v) / len(g) for v in zip(*g)) if g else c for g, c in zip(groups, centers)]

    return [(*to_lch(c), len(g) / len(points)) for c, g in zip(centers, groups) if g]


def build_palette(pixels):
    """Derive every theme color from the wallpaper's color clusters.

    The background and text grays take the hue of the most common color. The
    accents are the most vivid colors. Each ANSI color starts from its usual
    hue and leans up to 20 degrees toward the closest wallpaper color, so red
    still reads as red. Text colors keep a 4.5:1 contrast with the background.
    """
    clusters = kmeans([rgb_to_oklab(p) for p in pixels])
    dominant = max(clusters, key=lambda c: c[3])
    base_hue = dominant[2]
    tint = min(dominant[1] * 0.5, 0.02)

    vivid = [c for c in clusters if c[1] >= 0.03]

    def salience(c):
        return c[1] * math.sqrt(c[3]) * (1.0 if 0.25 < c[0] < 0.95 else 0.5)

    vivid.sort(key=salience, reverse=True)
    # A nearly black-and-white image has no vivid color. Its accent then comes
    # from the most visible faintly tinted color, such as a cream moon on black,
    # and keeps that softness instead of the faint tint of the background.
    candidates = vivid or sorted((c for c in clusters if c[1] >= 0.01), key=salience, reverse=True)
    chroma_floor = 0.06 if vivid else 0.04
    accent_hue, accent_chroma = (candidates[0][2], candidates[0][1]) if candidates else (base_hue, chroma_floor)
    others = [c for c in candidates[1:] if abs(hue_delta(accent_hue, c[2])) >= 50]
    if others:
        accent2_hue, accent2_chroma = others[0][2], others[0][1]
    else:
        accent2_hue, accent2_chroma = (accent_hue + 150) % 360, accent_chroma
    vividness = sum(c[1] for c in vivid[:4]) / len(vivid[:4]) if vivid else 0.06

    def gray(L, chroma=tint):
        return Color(L, chroma, base_hue)

    p = {
        "bg": gray(0.17),
        "bg_alt": gray(0.20),
        "bg_raised": gray(0.225),
        "surface": gray(0.255),
        "border": gray(0.275),
        "surface2": gray(0.325),
        "fg_dim": gray(0.45, tint * 0.8),
        "comment": gray(0.59, tint * 0.8),
        "fg_muted": gray(0.73, tint * 0.6),
        "text": gray(0.86, tint * 0.4),
        "fg": gray(0.97, tint * 0.3),
    }
    bg = p["bg"]
    p["accent"] = Color(0.85, min(max(accent_chroma, chroma_floor), 0.13), accent_hue).readable_on(bg)
    p["accent_light"] = Color(0.89, p["accent"].C * 0.75, accent_hue).readable_on(bg)
    p["accent2"] = Color(0.87, min(max(accent2_chroma, 0.05), 0.12), accent2_hue).readable_on(bg)

    for name, anchor in ANSI_HUES.items():
        nearest = min(vivid, key=lambda c: abs(hue_delta(anchor, c[2])), default=None)
        if nearest and abs(hue_delta(anchor, nearest[2])) <= 45:
            hue = anchor + max(-20, min(20, hue_delta(anchor, nearest[2])))
            chroma = min(max(nearest[1] * 1.1, 0.09), 0.15)
        else:
            hue = anchor
            chroma = min(max(vividness, 0.07), 0.12)
        p[name] = Color(0.76, chroma, hue).readable_on(bg)
        p["bright_" + name] = Color(0.84, chroma * 0.85, hue).readable_on(bg)

    for kind, color in (("add", p["green"]), ("del", p["red"])):
        p[f"diff_{kind}_bg"] = bg.mix(color, 0.12)
        p[f"diff_{kind}_word"] = bg.mix(color, 0.30)

    ansi = ["surface", "red", "green", "yellow", "blue", "magenta", "cyan", "fg_muted"]
    for i, name in enumerate(ansi):
        p[f"color{i}"] = p[name]
    bright = ["comment"] + ["bright_" + n for n in ansi[1:7]] + ["fg"]
    for i, name in enumerate(bright):
        p[f"color{i + 8}"] = p[name]
    return p
