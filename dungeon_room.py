"""
dungeon_room.py
Dungeon arena using a pixelated Upside Down background with torches and red lightning.
"""

import random
import math
import pygame
from pixel_art import (
    make_wall_tile,
    make_torch_sprite,
    make_torch_glow,
)

from audio import audio


# ─────────────────────────────────────────
# Torch
# ─────────────────────────────────────────

class Torch:

    def __init__(self, x, y):

        self.x = x
        self.y = y

        self._sprite = make_torch_sprite()
        self._glow = make_torch_glow(90)

        self._frame = random.randint(0, 60)
        self._flicker = 1.0

    def update(self):

        self._frame += 1

        self._flicker = 0.75 + 0.25 * (
            0.5 * math.sin(self._frame * 0.13)
            + 0.3 * math.sin(self._frame * 0.31)
            + 0.2 * math.sin(self._frame * 0.7)
        )

    def draw_glow(self, surface):

        g = self._glow.copy()
        g.set_alpha(int(200 * self._flicker))

        surface.blit(
            g,
            (self.x - 90, self.y - 90),
            special_flags=pygame.BLEND_ADD
        )

    def draw_sprite(self, surface):

        surface.blit(self._sprite, (self.x - 8, self.y - 20))


# ─────────────────────────────────────────
# Dungeon Room
# ─────────────────────────────────────────

class DungeonRoom:

    WALL_W = 24

    def __init__(self, screen_w, screen_h, ui_height=56):

        self.screen_w = screen_w
        self.screen_h = screen_h
        self.ui_height = ui_height

        ww = self.WALL_W

        self.rect = pygame.Rect(
            ww,
            ui_height + ww,
            screen_w - ww * 2,
            screen_h - ui_height - ww * 2
        )

        self._torches = []
        self._glow_surf = pygame.Surface((screen_w, screen_h), pygame.SRCALPHA)

        # Load background image
        try:
            self._background = pygame.image.load("assets/upside_down.png").convert()
            self._background = pygame.transform.scale(
                self._background,
                (screen_w, screen_h)
            )
        except:
            self._background = pygame.Surface((screen_w, screen_h))
            self._background.fill((10, 10, 20))

        # lightning system
        self._lightning_timer = 0
        self._lightning_interval = 420
        self._lightning_flash = 0
        self._lightning_x = random.randint(0, screen_w)

        # light red flash
        self._flash_timer = 0

        self._build()

    # ─────────────────────────────────────────

    def _build(self):

        corners = [
            (self.rect.left, self.rect.top),
            (self.rect.right, self.rect.top),
            (self.rect.left, self.rect.bottom),
            (self.rect.right, self.rect.bottom),
        ]

        mids = [
            (self.rect.centerx, self.rect.top),
            (self.rect.centerx, self.rect.bottom),
            (self.rect.left, self.rect.centery),
            (self.rect.right, self.rect.centery),
        ]

        self._torches = [Torch(x, y) for x, y in corners + mids]

    # ─────────────────────────────────────────

    def update(self):

        for t in self._torches:
            t.update()

        self._update_lightning()

    # ─────────────────────────────────────────

    def _update_lightning(self):

        self._lightning_timer += 1

        if self._lightning_timer > self._lightning_interval:

            self._lightning_timer = 0
            self._lightning_flash = 8
            self._lightning_x = random.randint(0, self.screen_w)

            # trigger light red flash
            self._flash_timer = 10

            if audio.thunder:
                audio.thunder.play()

        if self._lightning_flash > 0:
            self._lightning_flash -= 1

        if self._flash_timer > 0:
            self._flash_timer -= 1

    # ─────────────────────────────────────────

    def draw_background(self, surface):

        W, H = surface.get_size()

        # draw background
        surface.blit(self._background, (0, 0))

        # red lightning
        if self._lightning_flash > 0:

            x = self._lightning_x
            y = 0
            sky_limit = int(H * 0.45)

            while y < sky_limit:

                nx = x + random.randint(-35, 35)
                ny = y + random.randint(30, 60)

                pygame.draw.line(
                    surface,
                    (255, 50, 50),
                    (x, y),
                    (nx, ny),
                    3
                )

                x, y = nx, ny

        # light red illumination
        if self._flash_timer > 0:

            overlay = pygame.Surface((W, H), pygame.SRCALPHA)

            alpha = int(80 * (self._flash_timer / 10))

            overlay.fill((255, 120, 120, alpha))

            surface.blit(overlay, (0, 0))

    # ─────────────────────────────────────────

    def draw(self, surface):

        self.draw_background(surface)

        wall_tile = make_wall_tile()

        wall_regions = [
            pygame.Rect(0, self.ui_height, self.screen_w, self.WALL_W),
            pygame.Rect(0, self.screen_h - self.WALL_W, self.screen_w, self.WALL_W),
            pygame.Rect(0, self.ui_height, self.WALL_W, self.screen_h),
            pygame.Rect(self.screen_w - self.WALL_W, self.ui_height, self.WALL_W, self.screen_h),
        ]

        for wr in wall_regions:

            for tx in range(wr.left, wr.right, 24):
                for ty in range(wr.top, wr.bottom, 24):
                    surface.blit(wall_tile, (tx, ty))

        self._glow_surf.fill((0, 0, 0, 0))

        for t in self._torches:
            t.draw_glow(self._glow_surf)

        surface.blit(self._glow_surf, (0, 0))

        for t in self._torches:
            t.draw_sprite(surface)

    # ─────────────────────────────────────────

    def new_room(self):

        self._build()