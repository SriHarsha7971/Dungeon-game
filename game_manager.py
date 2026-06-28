"""
game_manager.py
Central state machine + reference-style HUD:
  - Top center: ROOM# | difficulty
  - Top left: HP bar
  - Top right: Score / Kills
  - Bottom bar: ability icons, weapon label
"""

import math
import time
import json
import os
import random
import pygame

from player import Player
from enemy_spawner import EnemySpawner
from dungeon_room import DungeonRoom
from behavior_tracker import BehaviorTracker
from adaptive_ai import AdaptiveAI
from upgrade_system import UpgradeSystem
from pixel_art import PAL, pixel_text, make_chest_sprite, make_portal_sprite

SAVE_FILE = "player_stats.json"


# ─────────────────────────────────────────────────────────────────────────────
#  Floating damage number
# ─────────────────────────────────────────────────────────────────────────────

class FloatText:
    def __init__(self, x, y, text, color=(255, 220, 40), font=None):
        self.x, self.y = float(x), float(y)
        self.text  = text
        self.color = color
        self.font  = font
        self.life  = 50
        self.max_l = 50
        self.vy    = -1.2

    def update(self):
        self.y  += self.vy
        self.vy *= 0.96
        self.life -= 1

    def draw(self, surface):
        if self.font is None:
            return
        alpha = int(255 * self.life / self.max_l)
        s = self.font.render(self.text, False, self.color)
        s.set_alpha(alpha)
        surface.blit(s, (int(self.x) - s.get_width() // 2, int(self.y)))


# ─────────────────────────────────────────────────────────────────────────────
#  GameManager
# ─────────────────────────────────────────────────────────────────────────────

class GameManager:
    UI_HEIGHT = 78   # 56 panel + 18 HP bar + 4 gap
    MAX_LEVEL = 20

    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.W, self.H = screen.get_size()

        # Fonts
        self.f_sm  = pygame.font.SysFont("consolas", 13, bold=True)
        self.f_md  = pygame.font.SysFont("consolas", 17, bold=True)
        self.f_lg  = pygame.font.SysFont("consolas", 28, bold=True)
        self.f_xl  = pygame.font.SysFont("consolas", 44, bold=True)
        self.f_num = pygame.font.SysFont("consolas", 22, bold=True)

        # Systems
        self.tracker  = BehaviorTracker()
        self.ai       = AdaptiveAI()
        self.upgrades = UpgradeSystem(self.W, self.H)

        self.room    = DungeonRoom(self.W, self.H, self.UI_HEIGHT)
        cx, cy       = self.room.rect.centerx, self.room.rect.centery
        self.player  = Player(cx, cy, self.tracker)
        self.spawner = EnemySpawner(self.room.rect)

        # State
        self.state         = "PLAYING"
        self.room_number   = 1
        self._trans_timer  = 0
        self._trans_msg    = ""
        self._ai_label     = "Normal"
        self._kills        = 0
        self._room_timer   = 0
        self._float_texts: list[FloatText] = []

        # Chest / portal (cosmetic after room clear)
        self._chest_sprite  = make_chest_sprite()
        self._portal_frame  = 0
        self._show_exit     = False

        # Stats
        self.stats = {"rooms": 0, "kills": 0, "score": 0}
        self._start_room()

    # ─────────────────────────────────────────────────────────────────────────
    #  Room lifecycle
    # ─────────────────────────────────────────────────────────────────────────

    def _start_room(self):
        d = self.ai.get_directives()
        self._ai_label    = d.get("difficulty_label", "Normal")
        self.tracker.reset()
        self.room.new_room()
        self.spawner.start_room(self.room_number, d)
        self.player.pos = pygame.math.Vector2(self.room.rect.centerx,
                                               self.room.rect.centery)
        self.player.rect.center = self.player.pos
        self._room_timer = 0
        self._show_exit  = False
        self.state = "PLAYING"

    def _room_cleared(self):
        self.stats["rooms"] += 1
        self.stats["score"]  = self.player.score
        self._show_exit      = True

        d = self.ai.analyze(self.tracker, self.room_number)
        self._ai_label = d.get("difficulty_label", "Normal")

        if self.room_number >= self.MAX_LEVEL:
            self.state = "WIN"
            return

        if self.room_number % 5 == 0:
            self.player.heal(50)
            self._show_transition(
                f"BOSS DEFEATED!  +50 HP  →  Room {self.room_number + 1}")
        else:
            self.upgrades.pick_choices()
            self.state = "UPGRADE"

    def _show_transition(self, msg, dur=110):
        self._trans_msg   = msg
        self._trans_timer = dur
        self.state        = "TRANSITION"

    def _advance_room(self):
        self.room_number += 1
        self._start_room()

    # ─────────────────────────────────────────────────────────────────────────
    #  Update
    # ─────────────────────────────────────────────────────────────────────────

    def update(self, events):
        if self.state == "PLAYING":
            self._upd_playing(events)
        elif self.state == "UPGRADE":
            self._upd_upgrade(events)
        elif self.state == "TRANSITION":
            self._upd_transition()
        elif self.state in ("GAME_OVER", "WIN"):
            self._upd_end(events)

    def _upd_playing(self, events):
        for e in events:
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                self._save_stats()
                self.state = "GAME_OVER"

        keys      = pygame.key.get_pressed()
        mouse_pos = pygame.mouse.get_pos()

        self.room.update()
        self.player.handle_input(keys, mouse_pos, self.room.rect)
        self.player.update(self.room.rect)
        self._room_timer += 1

        # Track nearest enemy distance
        if self.spawner.all_enemies:
            dists = [self.player.pos.distance_to(e.pos)
                     for e in self.spawner.all_enemies]
            self.tracker.record_enemy_distance(min(dists))

        spread = self.ai.get_directives().get("spread_formation", False)
        self.spawner.update(self.player.pos, spread=spread)

        self._collide_bullets_enemies()
        self._collide_enemies_player()
        self._collide_enemy_bullets_player()

        # Update float texts
        for ft in self._float_texts[:]:
            ft.update()
            if ft.life <= 0:
                self._float_texts.remove(ft)

        if self.spawner.is_room_clear:
            self._room_cleared()

        if not self.player.alive_flag:
            self._save_stats()
            self.state = "GAME_OVER"

        # Portal animation
        if self._show_exit:
            self._portal_frame += 1

    def _collide_bullets_enemies(self):
        for b in list(self.player.bullets):
            hits = pygame.sprite.spritecollide(
                b, self.spawner.all_enemies, False,
                pygame.sprite.collide_circle_ratio(0.75))
            for e in hits:
                e.take_damage(b.damage)
                self.tracker.record_hit()
                self.tracker.record_damage_dealt(b.damage)
                # Floating damage
                self._float_texts.append(
                    FloatText(e.rect.centerx, e.rect.top - 4,
                              str(b.damage), (255, 220, 60), self.f_sm))
                if not e.alive_flag:
                    self._kills += 1
                    self.stats["kills"] += 1
                    self.player.score += e.SCORE_VALUE
                    self.player.spawn_coins(int(e.pos.x), int(e.pos.y),
                                             random.randint(1, 3))
                if not b.piercing:
                    b.kill()
                    break

    def _collide_enemies_player(self):
        for e in list(self.spawner.all_enemies):
            if self.player.pos.distance_to(e.pos) < 18 + e.SIZE:
                self.player.take_damage(e.damage * 0.04)

    def _collide_enemy_bullets_player(self):
        for e in list(self.spawner.all_enemies):
            for b in list(getattr(e, "bullets", [])):
                if self.player.rect.collidepoint(b.pos):
                    self.player.take_damage(b.damage)
                    b.kill()

    def _upd_upgrade(self, events):
        for ev in events:
            res = self.upgrades.handle_event(ev)
            if res:
                self.player.apply_upgrade(res)
                self._show_transition(
                    f"Room {self.room_number + 1}  —  {self._ai_label}")

    def _upd_transition(self):
        self._trans_timer -= 1
        if self._trans_timer <= 0:
            self._advance_room()

    def _upd_end(self, events):
        for e in events:
            if e.type == pygame.KEYDOWN and e.key == pygame.K_r:
                self.__init__(self.screen)

    # ─────────────────────────────────────────────────────────────────────────
    #  Draw
    # ─────────────────────────────────────────────────────────────────────────

    def draw(self):
        if self.state == "PLAYING":
            self._draw_game()
        elif self.state == "UPGRADE":
            self._draw_game()
            self.upgrades.draw(self.screen)
        elif self.state == "TRANSITION":
            self._draw_game()
            self._draw_transition()
        elif self.state == "GAME_OVER":
            self._draw_end(won=False)
        elif self.state == "WIN":
            self._draw_end(won=True)

    def _draw_game(self):
        self.room.draw(self.screen)

        # Portal / chest
        if self._show_exit:
            px = self.room.rect.right - 60
            py = self.room.rect.centery
            portal = make_portal_sprite(self._portal_frame)
            self.screen.blit(portal, (px - 16, py - 20))
            self.screen.blit(self._chest_sprite,
                             (px - 60, py - 4))

        self.spawner.draw(self.screen)
        self.player.draw(self.screen)

        # Floating texts
        for ft in self._float_texts:
            ft.draw(self.screen)

        self._draw_ui()

    # ─────────────────────────────────────────────────────────────────────────
    #  HUD — matches reference screenshots
    # ─────────────────────────────────────────────────────────────────────────

    def _draw_ui(self):
        """
        Layout (matching reference):
          TOP BAR  : [room/difficulty left] [TIME pill | KILLS pill center] [score right]
          HP BAR   : full-width red bar just below top bar, "123 / 200" inside
          BOTTOM   : [weapon box left] [4 ability icons center] [AI info right]
          VIGNETTE : dark corner fade over the play area
        """
        # ── dark corner vignette over play area (draw first, under UI panels) ──
        self._draw_vignette()

        top_h = self.UI_HEIGHT        # 56 px top panel
        bot_h = 58                    # bottom panel height
        W, H  = self.W, self.H

        # ── TOP PANEL background ──
        panel_surf = pygame.Surface((W, top_h), pygame.SRCALPHA)
        panel_surf.fill((14, 11, 20, 230))
        self.screen.blit(panel_surf, (0, 0))
        # bottom edge highlight
        pygame.draw.line(self.screen, (70, 55, 90), (0, top_h), (W, top_h), 2)
        pygame.draw.line(self.screen, (40, 30, 55), (0, top_h + 2), (W, top_h + 2), 1)

        # ── Center: TIME pill + KILLS pill (exactly like reference) ──
        sec      = self._room_timer // 60
        time_str = f"{sec // 60:02d}:{sec % 60:02d}"
        cx = W // 2
        tw = self._draw_pill(cx - 160, 8, "TIME",  time_str,  return_width=True)
        self._draw_pill(cx + 10,  8, "KILLS", str(self._kills))

        # ── Room label — small, top-left ──
        rl = self.f_sm.render(
            f"ROOM  {self.room_number} / 20   {self._ai_label}", False, (160, 140, 185))
        self.screen.blit(rl, (10, top_h // 2 - rl.get_height() // 2))

        # ── Score — top-right ──
        sc = self.f_md.render(f"SCORE  {self.player.score}", False, PAL["gold"])
        self.screen.blit(sc, (W - sc.get_width() - 12, top_h // 2 - sc.get_height() // 2))

        # ── HP BAR — full-width strip just below top panel ──
        self._draw_hp_bar(top_h + 2)

        # ── BOTTOM PANEL ──
        self._draw_bottom_bar(bot_h)

        # ── Enemy counter — top-right corner of play area ──
        rem = self.spawner.enemies_remaining
        rem_col = (230, 80, 80) if rem > 0 else (80, 200, 80)
        et = self.f_sm.render(f"  ☠ {rem} remaining  ", False, rem_col)
        ex = W - et.get_width() - 6
        ey = top_h + 20
        pygame.draw.rect(self.screen, (14, 11, 20, 180),
                         (ex - 2, ey - 2, et.get_width() + 4, et.get_height() + 4),
                         border_radius=3)
        self.screen.blit(et, (ex, ey))

    # ── helpers ──────────────────────────────────────────────────────────────

    def _draw_vignette(self):
        """Soft dark edges that frame the play area like the reference."""
        if not hasattr(self, "_vignette_cache"):
            s = pygame.Surface((self.W, self.H), pygame.SRCALPHA)
            for edge_w in range(80, 0, -4):
                a = int(120 * (1 - edge_w / 80) ** 1.6)
                # left, right, top (below UI), bottom (above bottom bar)
                pygame.draw.rect(s, (0, 0, 0, a),
                                 (0, self.UI_HEIGHT, edge_w, self.H))
                pygame.draw.rect(s, (0, 0, 0, a),
                                 (self.W - edge_w, self.UI_HEIGHT, edge_w, self.H))
                pygame.draw.rect(s, (0, 0, 0, a),
                                 (0, self.UI_HEIGHT, self.W, edge_w))
                pygame.draw.rect(s, (0, 0, 0, a),
                                 (0, self.H - 58 - edge_w, self.W, edge_w))
            self._vignette_cache = s
        self.screen.blit(self._vignette_cache, (0, 0))

    def _draw_pill(self, x, y, label, value, return_width=False):
        """
        Draws a two-part pill exactly like reference:
          [  LABEL  |  VALUE  ]
          dark bg    darker bg
        Returns total width if return_width=True.
        """
        f_lbl = self.f_sm
        f_val = self.f_num
        pad   = 10
        h     = 38

        lbl_s = f_lbl.render(label, False, (170, 160, 195))
        val_s = f_val.render(value, False, (245, 245, 255))

        lw = lbl_s.get_width() + pad * 2
        vw = val_s.get_width() + pad * 2
        total = lw + vw

        # outer rounded rect
        outer = pygame.Rect(x, y, total, h)
        pygame.draw.rect(self.screen, (30, 24, 42), outer, border_radius=5)
        pygame.draw.rect(self.screen, (80, 65, 100), outer, 2, border_radius=5)

        # divider between label and value
        pygame.draw.line(self.screen, (80, 65, 100),
                         (x + lw, y + 4), (x + lw, y + h - 4), 1)

        # label text
        self.screen.blit(lbl_s, (x + pad,
                                  y + h // 2 - lbl_s.get_height() // 2))
        # value text (slightly brighter background)
        val_bg = pygame.Rect(x + lw + 1, y + 1, vw - 1, h - 2)
        pygame.draw.rect(self.screen, (20, 16, 30), val_bg, border_radius=4)
        self.screen.blit(val_s, (x + lw + pad,
                                  y + h // 2 - val_s.get_height() // 2))
        if return_width:
            return total

    def _draw_hp_bar(self, y):
        """
        Full-width HP bar with text inside, matching reference image 1.
        Red fill → "123 / 200" centred in white.
        """
        pad  = 10
        bw   = self.W - pad * 2
        bh   = 18
        by   = y

        # background track
        pygame.draw.rect(self.screen, (50, 8, 8),
                         (pad, by, bw, bh), border_radius=3)

        # fill
        ratio = max(0.0, self.player.hp / self.player.max_hp)
        fill_w = int(bw * ratio)
        if fill_w > 0:
            fill_col = (200, 35, 35) if ratio > 0.4 else                        (210, 110, 20) if ratio > 0.2 else (230, 30, 30)
            pygame.draw.rect(self.screen, fill_col,
                             (pad, by, fill_w, bh), border_radius=3)

        # border
        pygame.draw.rect(self.screen, (130, 40, 40),
                         (pad, by, bw, bh), 1, border_radius=3)

        # text inside bar
        hp_txt = self.f_sm.render(
            f"{int(self.player.hp)}  /  {self.player.max_hp}", False, (255, 255, 255))
        self.screen.blit(hp_txt,
                         (self.W // 2 - hp_txt.get_width() // 2,
                          by + bh // 2 - hp_txt.get_height() // 2))

        # shield overlay bar (thin strip below)
        if self.player.shield_hp > 0:
            sy = by + bh + 2
            sw = int(bw * min(self.player.shield_hp / 80, 1.0))
            pygame.draw.rect(self.screen, (10, 40, 60),
                             (pad, sy, bw, 6), border_radius=2)
            pygame.draw.rect(self.screen, PAL["bullet_cyan"],
                             (pad, sy, sw, 6), border_radius=2)

    def _draw_bottom_bar(self, bot_h):
        by = self.H - bot_h
        W  = self.W

        # Panel background
        panel = pygame.Surface((W, bot_h), pygame.SRCALPHA)
        panel.fill((14, 11, 20, 230))
        self.screen.blit(panel, (0, by))
        pygame.draw.line(self.screen, (70, 55, 90), (0, by),     (W, by),     2)
        pygame.draw.line(self.screen, (40, 30, 55), (0, by - 1), (W, by - 1), 1)

        # ── Left: weapon box (matches reference bottom-left) ──
        rate = self.player.fire_rate
        lvl  = max(1, int((0.26 - rate) / 0.04) + 1)
        # weapon icon square
        icon_sz = 38
        ix, iy  = 8, by + (bot_h - icon_sz) // 2
        pygame.draw.rect(self.screen, (35, 28, 48),
                         (ix, iy, icon_sz, icon_sz), border_radius=6)
        pygame.draw.rect(self.screen, (90, 70, 110),
                         (ix, iy, icon_sz, icon_sz), 2, border_radius=6)
        gun_ic = self.f_md.render("🔫", True, (200, 180, 120))
        self.screen.blit(gun_ic, (ix + icon_sz // 2 - gun_ic.get_width() // 2,
                                   iy + icon_sz // 2 - gun_ic.get_height() // 2))

        # ammo / level text beside icon — "30  5/120" style
        ammo_top = self.f_num.render(f"{30}", False, (240, 220, 140))
        ammo_bot = self.f_sm.render(f"BLASTER  Lv{lvl}", False, (170, 150, 110))
        tx = ix + icon_sz + 8
        self.screen.blit(ammo_top, (tx, by + 8))
        self.screen.blit(ammo_bot, (tx, by + 32))

        # ── Center: 4 ability icon buttons ──
        abilities = [
            ("⚡", PAL["torch_yellow"],  self.player.fire_rate < 0.18),       # fast fire
            ("⚡", (200, 50, 50),        False),                               # placeholder
            ("✖", (200, 80, 80),        self.player.score > 0),               # kill score
            ("🏰", (120, 100, 160),     self.room_number > 1),                # rooms
        ]
        btn_sz  = 42
        btn_gap = 8
        total_w = len(abilities) * (btn_sz + btn_gap) - btn_gap
        bx_start = W // 2 - total_w // 2
        for i, (ch, col, active) in enumerate(abilities):
            bx = bx_start + i * (btn_sz + btn_gap)
            btn_y = by + (bot_h - btn_sz) // 2

            bg_col  = (45, 38, 60) if not active else (58, 48, 78)
            bdr_col = PAL["gold"] if active else (75, 60, 95)

            # outer glow if active
            if active:
                glow = pygame.Rect(bx - 2, btn_y - 2, btn_sz + 4, btn_sz + 4)
                pygame.draw.rect(self.screen,
                                 (*PAL["gold"][:3], 60),
                                 glow, border_radius=8)

            pygame.draw.rect(self.screen, bg_col,
                             (bx, btn_y, btn_sz, btn_sz), border_radius=7)
            pygame.draw.rect(self.screen, bdr_col,
                             (bx, btn_y, btn_sz, btn_sz), 2, border_radius=7)

            ic = self.f_md.render(ch, True, col)
            self.screen.blit(ic, (bx + btn_sz // 2 - ic.get_width() // 2,
                                   btn_y + btn_sz // 2 - ic.get_height() // 2))

        # ── Right: AI adaptive status ──
        d = self.ai.get_directives()
        ai_lines = [
            (f"SPD ×{d['enemy_speed_mult']:.1f}", (180, 120, 120)),
            (f"HP  ×{d['enemy_hp_mult']:.1f}",   (120, 160, 180)),
        ]
        rx = W - 110
        for j, (txt, col) in enumerate(ai_lines):
            ts = self.f_sm.render(txt, False, col)
            self.screen.blit(ts, (rx, by + 8 + j * 18))

    def _icon_active(self, idx) -> bool:
        p = self.player
        return [True, p.hp < p.max_hp, p.shield_hp > 0, p.ricochet][idx]

    # ─────────────────────────────────────────────────────────────────────────
    #  Transition overlay
    # ─────────────────────────────────────────────────────────────────────────

    def _draw_transition(self):
        ov = pygame.Surface((self.W, self.H), pygame.SRCALPHA)
        a  = min(180, int(180 * self._trans_timer / 60))
        ov.fill((0, 0, 0, a))
        self.screen.blit(ov, (0, 0))

        # Golden banner
        bw, bh = min(self.W - 40, len(self._trans_msg) * 18 + 60), 54
        bx = self.W // 2 - bw // 2
        by = self.H // 2 - bh // 2
        pygame.draw.rect(self.screen, (50, 35, 10), (bx, by, bw, bh), border_radius=6)
        pygame.draw.rect(self.screen, PAL["gold"],   (bx, by, bw, bh), 3, border_radius=6)
        t = self.f_lg.render(self._trans_msg, False, PAL["gold"])
        self.screen.blit(t, (self.W // 2 - t.get_width() // 2,
                              by + bh // 2 - t.get_height() // 2))

    # ─────────────────────────────────────────────────────────────────────────
    #  End screens
    # ─────────────────────────────────────────────────────────────────────────

    def _draw_end(self, won: bool):
        self.screen.fill((8, 6, 12))

        # Vignette
        for r in range(min(self.W, self.H) // 2, 0, -8):
            alpha = int(40 * (1 - r / (min(self.W, self.H) // 2)))
            s = pygame.Surface((self.W, self.H), pygame.SRCALPHA)
            pygame.draw.circle(s, (0, 0, 0, alpha),
                               (self.W // 2, self.H // 2), r)
            self.screen.blit(s, (0, 0))

        color = (80, 220, 80) if won else (220, 60, 60)
        msg   = "✦  VICTORY  ✦" if won else "✦  GAME OVER  ✦"

        # Banner
        bw, bh = 500, 70
        bx = self.W // 2 - bw // 2
        by = self.H // 3 - bh // 2
        pygame.draw.rect(self.screen, (20, 15, 25), (bx, by, bw, bh), border_radius=8)
        pygame.draw.rect(self.screen, color,         (bx, by, bw, bh), 3, border_radius=8)
        t = self.f_xl.render(msg, False, color)
        self.screen.blit(t, (self.W // 2 - t.get_width() // 2,
                              by + bh // 2 - t.get_height() // 2))

        rows = [
            f"Rooms Cleared : {self.stats['rooms']}",
            f"Total Kills   : {self.stats['kills']}",
            f"Final Score   : {self.player.score}",
            "",
            "Press  R  to restart",
        ]
        for i, row in enumerate(rows):
            c2 = PAL["gold"] if i == len(rows) - 1 else (200, 200, 220)
            rt = self.f_md.render(row, False, c2)
            self.screen.blit(rt, (self.W // 2 - rt.get_width() // 2,
                                   self.H // 2 + i * 32))

        # AI log
        hist = self.ai.get_history_summary()
        if hist:
            lx = 12
            ly = self.H - len(hist) * 16 - 10
            ht = self.f_sm.render("── AI Adaptation Log ──", False, (80, 80, 120))
            self.screen.blit(ht, (lx, ly - 18))
            for i, h in enumerate(hist):
                hl = self.f_sm.render(
                    f"  SPM={h['shots_per_minute']}  mob={h['mobility_score']:.2f}"
                    f"  dist={h['avg_enemy_distance']:.0f}"
                    f"  dmg={h['damage_taken']:.0f}",
                    False, (70, 70, 100)
                )
                self.screen.blit(hl, (lx, ly + i * 16))

    # ─────────────────────────────────────────────────────────────────────────

    def _save_stats(self):
        try:
            data = {}
            if os.path.exists(SAVE_FILE):
                with open(SAVE_FILE) as f:
                    data = json.load(f)
            data["last"] = self.stats
            data["best_score"] = max(data.get("best_score", 0), self.player.score)
            with open(SAVE_FILE, "w") as f:
                json.dump(data, f, indent=2)
        except Exception:
            pass
