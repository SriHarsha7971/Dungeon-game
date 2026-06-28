"""
enemy_spawner.py
Manages wave spawning, respecting AdaptiveAI directives.
"""

import random
import pygame
from enemy import ENEMY_CLASSES


class EnemySpawner:

    BASE_ENEMIES_PER_WAVE = 4
    BASE_SPAWN_INTERVAL = 120
    WAVES_PER_ROOM = 3

    def __init__(self, room_rect: pygame.Rect):

        self.room_rect = room_rect
        self.all_enemies = pygame.sprite.Group()

        self._queue = []
        self._timer = 0

        self.wave_index = 0
        self.total_waves = self.WAVES_PER_ROOM

        self._spawning = False
        self._directives = {}
        self._room_level = 1


    # ---------------------------------------------------------

    def start_room(self, room_level: int, directives: dict):

        self.all_enemies.empty()

        self._room_level = room_level
        self._directives = directives

        self.wave_index = 0
        self._queue = []
        self._timer = 0

        self._spawning = True

        self._build_wave_queue()


    # ---------------------------------------------------------

    def _build_wave_queue(self):

        directives = self._directives
        level = self._room_level

        is_boss = level % 5 == 0

        # -----------------------------
        # Boss room
        # -----------------------------

        if is_boss:

            self._queue.append({"type": "boss", "delay": 60})

            for _ in range(6):
                self._queue.append({
                    "type": random.choice(["basic", "fast"]),
                    "delay": 40
                })

            return

        # -----------------------------
        # Normal rooms
        # -----------------------------

        # MAX 20 ENEMIES
        enemies_this_room = min(20, self.BASE_ENEMIES_PER_WAVE + level)

        ranged_bias = directives.get("ranged_bias", 0.15)
        spawn_mult = directives.get("spawn_rate_mult", 1.0)

        interval = max(40, int(self.BASE_SPAWN_INTERVAL * spawn_mult))

        for i in range(enemies_this_room):

            roll = random.random()

            if roll < ranged_bias:
                etype = "ranged"

            else:
                etype = random.choices(
                    ["basic", "fast", "tank"],
                    weights=[0.5, 0.3, 0.2]
                )[0]

            self._queue.append({
                "type": etype,
                "delay": interval if i > 0 else 40
            })


    # ---------------------------------------------------------

    def _spawn_enemy(self, etype: str):

        cls = ENEMY_CLASSES.get(etype, ENEMY_CLASSES["basic"])

        level = self._room_level

        base_hp = self._directives.get("enemy_hp_mult", 1.0)
        base_spd = self._directives.get("enemy_speed_mult", 1.0)

        # Strong HP scaling (tougher enemies)
        hp_mult = base_hp * (1 + level * 0.35)

        # Small speed scaling
        spd_mult = base_spd * (1 + level * 0.05)

        m = cls.SIZE + 10
        r = self.room_rect

        edge = random.choice(["top", "bottom", "left", "right"])

        if edge == "top":
            x = random.uniform(r.left + m, r.right - m)
            y = r.top + m

        elif edge == "bottom":
            x = random.uniform(r.left + m, r.right - m)
            y = r.bottom - m

        elif edge == "left":
            x = r.left + m
            y = random.uniform(r.top + m, r.bottom - m)

        else:
            x = r.right - m
            y = random.uniform(r.top + m, r.bottom - m)

        enemy = cls(x, y, hp_mult=hp_mult, speed_mult=spd_mult)

        if etype == "ranged":
            enemy.spread_formation = self._directives.get("spread_formation", False)

        self.all_enemies.add(enemy)


    # ---------------------------------------------------------

    def update(self, player_pos, spread=False):

        if self._spawning and self._queue:

            self._timer -= 1

            if self._timer <= 0:

                next_spawn = self._queue.pop(0)

                self._spawn_enemy(next_spawn["type"])

                self._timer = next_spawn.get("delay", 60)

            if not self._queue:
                self._spawning = False

        all_list = list(self.all_enemies)

        for e in all_list:
            e.update(player_pos, self.room_rect, spread=spread, neighbors=all_list)


    # ---------------------------------------------------------

    def draw(self, surface):

        for e in self.all_enemies:
            e.draw(surface)


    # ---------------------------------------------------------

    @property
    def is_room_clear(self) -> bool:
        return not self._spawning and len(self.all_enemies) == 0


    @property
    def enemies_remaining(self) -> int:
        return len(self.all_enemies) + len(self._queue)