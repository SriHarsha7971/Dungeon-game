"""
pixel_art.py
Stranger Things / Upside Down themed pixel art.
"""

import pygame
import math
import random

# Upside Down palette
PAL = {
    "flesh_dark": (40, 18, 22),
    "flesh_mid": (70, 25, 30),
    "flesh_light": (110, 35, 40),
    "vein": (160, 30, 40),

    "psychic": (255, 70, 120),
    "psychic_glow": (255, 120, 160),

    "player_skin": (220,170,120),
    "player_jacket": (80,100,160),
    "player_pants": (60,60,60),

    "demogorgon": (140,30,30),
    "tank": (90,20,20),
    "fast": (170,40,40),
    "ranged": (120,20,60),
    "boss": (200,30,60),

    "hp_red": (220,50,50),

    "ui_bg": (10,10,15),
    "ui_border": (200,50,80),

    "gold": (255, 215, 80),   # ← ADD THIS
    "torch_yellow": (255,200,80),
    "bullet_cyan": (80,220,255)
}

def make_surface(w,h):
    return pygame.Surface((w,h),pygame.SRCALPHA)


# UPSIDE DOWN FLOOR
def make_floor_tile(variant=0):
    s = make_surface(32,32)
    s.fill(PAL["flesh_dark"])

    rng=random.Random(variant)

    for _ in range(6):
        x1=rng.randint(0,32)
        y1=rng.randint(0,32)
        x2=rng.randint(0,32)
        y2=rng.randint(0,32)
        pygame.draw.line(s,PAL["vein"],(x1,y1),(x2,y2),1)

    return s


# WALL
def make_wall_tile():
    s=make_surface(24,24)
    s.fill(PAL["flesh_mid"])

    for i in range(3):
        pygame.draw.line(
            s,
            PAL["vein"],
            (random.randint(0,24),0),
            (random.randint(0,24),24),
            1
        )

    return s


# PLAYER (ELEVEN)
def make_player_sprite(direction="right"):
    """Eleven inspired sprite"""

    surf = pygame.Surface((20, 26), pygame.SRCALPHA)

    # head
    pygame.draw.circle(surf, PAL["player_skin"], (10, 6), 4)

    # hair
    pygame.draw.rect(surf, (40, 20, 20), (6, 2, 8, 3))

    # jacket
    pygame.draw.rect(surf, PAL["player_jacket"], (6, 10, 8, 8))

    # pants
    pygame.draw.rect(surf, PAL["player_pants"], (7, 18, 3, 6))
    pygame.draw.rect(surf, PAL["player_pants"], (10, 18, 3, 6))

    # arms (psychic pose)
    if direction == "right":
        pygame.draw.rect(surf, PAL["player_skin"], (13, 11, 3, 3))
    else:
        pygame.draw.rect(surf, PAL["player_skin"], (4, 11, 3, 3))

    return surf


# DEMOGORGON BASIC
def make_enemy_basic_sprite():
    s = pygame.Surface((20,20), pygame.SRCALPHA)

    cx, cy = 10,10

    # body
    pygame.draw.circle(s, PAL["demogorgon"], (cx,cy), 6)

    # flower head
    for a in range(0,360,45):
        dx = int(7*math.cos(math.radians(a)))
        dy = int(7*math.sin(math.radians(a)))
        pygame.draw.circle(s, PAL["flesh_light"], (cx+dx,cy+dy), 2)

    pygame.draw.circle(s,(20,0,0),(cx,cy),2)

    return s


# TANK
def make_enemy_tank_sprite():
    s = pygame.Surface((28,28), pygame.SRCALPHA)

    # body
    pygame.draw.circle(s, PAL["tank"], (14,14), 10)

    # spikes
    for x in range(6,22,4):
        pygame.draw.line(s,(180,60,60),(x,6),(x,0),2)

    pygame.draw.circle(s,(0,0,0),(11,12),2)
    pygame.draw.circle(s,(0,0,0),(17,12),2)

    return s


# FAST CREATURE
def make_enemy_fast_sprite():
    s = pygame.Surface((18,18), pygame.SRCALPHA)

    pygame.draw.circle(s, PAL["fast"], (9,9), 4)

    # legs
    for i in range(4):
        pygame.draw.line(s,(120,40,40),(9,9),(2+i*4,2),1)
        pygame.draw.line(s,(120,40,40),(9,9),(2+i*4,16),1)

    return s


# RANGED (MIND FLAYER MINION)
def make_enemy_ranged_sprite():
    s = pygame.Surface((22,22), pygame.SRCALPHA)

    pygame.draw.circle(s, PAL["ranged"], (11,11), 6)

    # psychic aura
    pygame.draw.circle(s, PAL["psychic"], (11,11), 9,1)

    # eyes
    pygame.draw.circle(s,(255,150,150),(9,10),2)
    pygame.draw.circle(s,(255,150,150),(13,10),2)

    return s


# BOSS
def make_enemy_boss_sprite():
    s = pygame.Surface((40,40), pygame.SRCALPHA)

    cx,cy = 20,20

    pygame.draw.circle(s, PAL["boss"], (cx,cy), 10)

    for a in range(0,360,30):
        dx = int(12*math.cos(math.radians(a)))
        dy = int(12*math.sin(math.radians(a)))

        pygame.draw.circle(s, PAL["flesh_light"], (cx+dx,cy+dy),3)

    pygame.draw.circle(s,(0,0,0),(cx,cy),3)

    return s

# PSYCHIC BULLET
def make_psychic_glow(radius=40):

    s=pygame.Surface((radius*2,radius*2),pygame.SRCALPHA)

    for r in range(radius,0,-1):

        alpha=int(100*(1-r/radius)**2)

        pygame.draw.circle(
            s,
            (*PAL["psychic"],alpha),
            (radius,radius),
            r
        )

    return s

    # --------------------------------------------------
# Coin sprite (used when enemies drop coins)
# --------------------------------------------------

def make_coin_sprite():
        s = make_surface(10, 10)

        pygame.draw.circle(s, (255, 210, 60), (5,5), 4)
        pygame.draw.circle(s, (255,240,120), (5,5), 4, 1)

        pygame.draw.circle(s, (255,255,200), (4,3), 1)

        return s


# --------------------------------------------------
# Pixel text helper (used by HUD)
# --------------------------------------------------

def pixel_text(font, text, color, outline_color=None):

        if outline_color:

            base = font.render(text, False, outline_color)
            top  = font.render(text, False, color)

            surf = make_surface(base.get_width()+2, base.get_height()+2)

            for dx,dy in [(-1,0),(1,0),(0,-1),(0,1)]:
                surf.blit(base,(1+dx,1+dy))

            surf.blit(top,(1,1))

            return surf

        return font.render(text, False, color)

# --------------------------------------------------
# Coin sprite (used when enemies drop coins)
# --------------------------------------------------

def make_torch_sprite():
    """Small wall torch for dungeon walls"""

    surf = pygame.Surface((12, 18), pygame.SRCALPHA)

    # handle
    pygame.draw.rect(surf, (80, 60, 40), (5, 8, 2, 8))

    # flame glow
    pygame.draw.circle(surf, (255, 180, 60), (6, 6), 4)
    pygame.draw.circle(surf, (255, 240, 120), (6, 6), 2)

    return surf

def make_torch_glow(radius=40):
    """Creates a soft glow around torches"""

    size = radius * 2
    surf = pygame.Surface((size, size), pygame.SRCALPHA)

    center = radius

    pygame.draw.circle(surf, (255, 180, 60, 40), (center, center), radius)
    pygame.draw.circle(surf, (255, 200, 80, 80), (center, center), int(radius * 0.6))
    pygame.draw.circle(surf, (255, 230, 120, 120), (center, center), int(radius * 0.3))

    return surf
# -------------------------------------------------
# Chest Sprite
# -------------------------------------------------

def make_chest_sprite():
    surf = pygame.Surface((22, 16), pygame.SRCALPHA)

    pygame.draw.rect(surf, (120, 70, 20), (0, 6, 22, 10))
    pygame.draw.rect(surf, (160, 100, 40), (0, 0, 22, 8))
    pygame.draw.rect(surf, (220, 180, 60), (9, 7, 4, 4))

    return surf


# -------------------------------------------------
# Portal Sprite (Stranger Things gate vibe)
# -------------------------------------------------

def make_portal_sprite(frame=0):
    """Animated portal sprite"""

    size = 40
    surf = pygame.Surface((size, size), pygame.SRCALPHA)

    cx = size // 2
    cy = size // 2

    # animated pulse effect
    r1 = 14 + (frame % 6)
    r2 = 8 + (frame % 4)

    pygame.draw.circle(surf, (120, 0, 120), (cx, cy), r1, 3)
    pygame.draw.circle(surf, (200, 0, 200), (cx, cy), r2, 2)
    pygame.draw.circle(surf, (255, 120, 255), (cx, cy), 4)

    return surf

def make_demogorgon_sprite(size=22):
    """Basic demogorgon enemy"""

    surf = pygame.Surface((size, size), pygame.SRCALPHA)

    cx = size // 2
    cy = size // 2

    # body
    pygame.draw.circle(surf, PAL["demogorgon"], (cx, cy), size//3)

    # flower head
    for angle in range(0, 360, 45):
        dx = int((size//3) * math.cos(math.radians(angle)))
        dy = int((size//3) * math.sin(math.radians(angle)))

        pygame.draw.circle(
            surf,
            PAL["flesh_light"],
            (cx + dx, cy + dy),
            3
        )

    # mouth center
    pygame.draw.circle(surf, (20,0,0), (cx,cy), 3)

    return surf