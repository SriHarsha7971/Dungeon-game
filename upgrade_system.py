"""
upgrade_system.py
"ROOM CLEAR" upgrade screen — pixel-art style matching the reference images.
Three cards with icon + name, golden bordered selected state.
"""

import random
import pygame
from pixel_art import PAL, pixel_text


UPGRADES = [
    {"id": "fire_rate",    "name": "+25% FIRE RATE",    "icon_char": "⚡", "color": (255, 190,  40)},
    {"id": "max_hp",       "name": "+25 MAX HP",         "icon_char": "❤", "color": ( 60, 210,  60)},
    {"id": "ricochet",     "name": "RICOCHET BULLETS",   "icon_char": "↩", "color": ( 80, 190, 255)},
    {"id": "damage",       "name": "+20% DAMAGE",        "icon_char": "💥", "color": (255,  80,  80)},
    {"id": "speed",        "name": "FASTER MOVEMENT",    "icon_char": "👟", "color": (255, 150,  30)},
    {"id": "shield",       "name": "SHIELD +40",         "icon_char": "🛡", "color": (  0, 180, 255)},
    {"id": "piercing",     "name": "PIERCING BULLETS",   "icon_char": "➤", "color": (200,  80, 255)},
    {"id": "bullet_speed", "name": "+BULLET SPEED",      "icon_char": "→", "color": (200, 220,  60)},
]


class UpgradeSystem:
    CARD_W = 200
    CARD_H = 130
    GAP    = 24

    def __init__(self, screen_w, screen_h):
        self.W = screen_w
        self.H = screen_h
        self.choices: list[dict] = []
        self._hovered = -1

        self._font_hdr  = pygame.font.SysFont("consolas", 28, bold=True)
        self._font_sub  = pygame.font.SysFont("consolas", 16, bold=True)
        self._font_icon = pygame.font.SysFont("segoeui", 30)
        self._font_name = pygame.font.SysFont("consolas", 13, bold=True)

    def pick_choices(self):
        self.choices = random.sample(UPGRADES, 3)
        self._hovered = -1

    def handle_event(self, event) -> str | None:
        if event.type == pygame.MOUSEMOTION:
            self._hovered = self._card_under(event.pos)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            idx = self._card_under(pygame.mouse.get_pos())
            if 0 <= idx < 3:
                return self.choices[idx]["id"]
        return None

    def _card_under(self, pos) -> int:
        for i, r in enumerate(self._card_rects()):
            if r.collidepoint(pos):
                return i
        return -1

    def _card_rects(self):
        total = 3 * self.CARD_W + 2 * self.GAP
        sx = (self.W - total) // 2
        cy = self.H // 2 - self.CARD_H // 2 + 20
        return [pygame.Rect(sx + i * (self.CARD_W + self.GAP), cy,
                             self.CARD_W, self.CARD_H)
                for i in range(3)]

    def draw(self, surface: pygame.Surface):
        # Dark overlay
        ov = pygame.Surface((self.W, self.H), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 200))
        surface.blit(ov, (0, 0))

        # "ROOM CLEAR" banner (ref style: dark red banner, gold text)
        bw, bh = 380, 44
        bx = self.W // 2 - bw // 2
        by = self.H // 2 - self.CARD_H // 2 - 60
        pygame.draw.rect(surface, (40, 0, 20), (bx, by, bw, bh))
        pygame.draw.rect(surface, PAL["gold"],   (bx, by, bw, bh), 2)

        rc_txt = self._font_hdr.render("ROOM CLEAR", False, PAL["gold"])
        surface.blit(rc_txt, (self.W // 2 - rc_txt.get_width() // 2, by + 8))

        # Sub-text
        sub = self._font_sub.render("Choose an upgrade:", False, (200, 200, 200))
        surface.blit(sub, (self.W // 2 - sub.get_width() // 2, by + bh + 8))

        # Cards
        for i, (rect, upg) in enumerate(zip(self._card_rects(), self.choices)):
            self._draw_card(surface, rect, upg, i == self._hovered)

    def _draw_card(self, surface, rect, upg, hovered):
        c   = upg["color"]
        bg  = (35, 28, 45) if not hovered else (55, 45, 68)
        bdr = c if hovered else tuple(v // 2 for v in c)
        bw  = 3 if hovered else 2

        # Card shadow
        shadow = pygame.Rect(rect.x + 3, rect.y + 3, rect.w, rect.h)
        pygame.draw.rect(surface, (0, 0, 0, 120), shadow, border_radius=6)

        pygame.draw.rect(surface, bg,  rect, border_radius=6)
        pygame.draw.rect(surface, bdr, rect, bw, border_radius=6)

        # Color accent strip at top
        strip = pygame.Rect(rect.x, rect.y, rect.w, 36)
        strip_s = pygame.Surface((strip.w, strip.h), pygame.SRCALPHA)
        strip_s.fill((*c, 55))
        surface.blit(strip_s, strip.topleft)

        # Icon
        icon_s = self._font_icon.render(upg["icon_char"], True, c)
        surface.blit(icon_s, (rect.centerx - icon_s.get_width() // 2, rect.y + 6))

        # Name (wrapped)
        words = upg["name"].split()
        lines, line = [], ""
        for w in words:
            t = (line + " " + w).strip()
            if self._font_name.size(t)[0] > rect.w - 16:
                if line: lines.append(line)
                line = w
            else:
                line = t
        if line: lines.append(line)
        for j, ln in enumerate(lines):
            lt = self._font_name.render(ln, False, (240, 240, 240))
            surface.blit(lt, (rect.centerx - lt.get_width() // 2,
                               rect.y + 46 + j * 17))

        # Hover arrow
        if hovered:
            arr = self._font_sub.render("▶ PICK ◀", False, PAL["gold"])
            surface.blit(arr, (rect.centerx - arr.get_width() // 2,
                                rect.bottom - 22))
