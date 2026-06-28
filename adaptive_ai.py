"""
adaptive_ai.py
Analyzes BehaviorTracker data and adjusts enemy spawning and behavior parameters.
Implements a lightweight reinforcement-learning-style update loop.
"""

import numpy as np
from behavior_tracker import BehaviorTracker


class AdaptiveAI:
    """
    Reads player behavior and outputs spawn/difficulty directives.

    Spawn directive keys:
        spawn_rate_mult   – multiplier on base spawn interval (lower = faster)
        preferred_types   – list of enemy type strings to bias spawning toward
        enemy_speed_mult  – global speed multiplier for all enemies
        enemy_hp_mult     – global HP multiplier
        ranged_bias       – 0-1 probability bonus for ranged enemies
        aggro_range_mult  – how far enemies start chasing the player
        spread_formation  – bool; if True, ranged enemies spread out
    """

    def __init__(self):
        # Running history of metric summaries (max 10 rooms)
        self.history: list[dict] = []

        # Current directives
        self.directives = self._default_directives()

        # Simple learning weights (updated by _rl_update)
        self._weights = np.zeros(5, dtype=float)   # [spm, mobility, aggression, distance, survival]

    # ------------------------------------------------------------------ #

    def _default_directives(self) -> dict:
        return {
            "spawn_rate_mult": 1.0,
            "preferred_types": ["basic"],
            "enemy_speed_mult": 1.0,
            "enemy_hp_mult": 1.0,
            "ranged_bias": 0.0,
            "aggro_range_mult": 1.0,
            "spread_formation": False,
            "difficulty_label": "Normal",
        }

    # ------------------------------------------------------------------ #

    def analyze(self, tracker: BehaviorTracker, room_number: int):
        """
        Called at end of each room. Updates directives based on metrics.
        """
        summary = tracker.get_summary()
        self.history.append(summary)

        d = self._default_directives()

        # ---- Extract metrics ----------------------------------------- #
        spm        = summary["shots_per_minute"]
        mobility   = summary["mobility_score"]
        aggression = summary["aggression_level"]
        avg_dist   = summary["avg_enemy_distance"]
        survival   = summary["survival_time"]
        dmg_taken  = summary["damage_taken"]

        # ---- Rule-based adaptation ------------------------------------ #

        preferred = []
        difficulty_score = 0

        # -- Player stays far away → spawn faster chasers -- #
        if avg_dist > 250:
            preferred += ["fast", "fast", "basic"]
            d["enemy_speed_mult"] += 0.25
            d["aggro_range_mult"] = 1.5
            difficulty_score += 1

        # -- Player rushes enemies (close + high aggression) → tanks -- #
        if aggression > 0.65 and avg_dist < 150:
            preferred += ["tank", "tank", "basic"]
            d["enemy_hp_mult"] += 0.4
            difficulty_score += 1

        # -- Player relies on ranged / stays mobile → spread formation -- #
        if mobility > 0.6 or spm > 80:
            preferred += ["ranged", "ranged", "fast"]
            d["ranged_bias"] = min(0.4, d["ranged_bias"] + 0.2)
            d["spread_formation"] = True
            difficulty_score += 1

        # -- Player survives easily (low damage taken) → faster spawns -- #
        if dmg_taken < 10 and survival > 20:
            d["spawn_rate_mult"] = max(0.5, d["spawn_rate_mult"] - 0.2)
            difficulty_score += 1

        # -- Player struggling (lots of damage) → ease up slightly -- #
        if dmg_taken > 40:
            d["spawn_rate_mult"] = min(1.4, d["spawn_rate_mult"] + 0.2)
            d["enemy_speed_mult"] = max(0.8, d["enemy_speed_mult"] - 0.1)
            difficulty_score -= 1

        # -- Baseline level scaling ------------------------------------ #
        level_scale = 1.0 + (room_number - 1) * 0.08
        d["enemy_hp_mult"] *= level_scale
        d["enemy_speed_mult"] *= min(level_scale, 1.5)   # cap speed
        d["spawn_rate_mult"] *= max(0.4, 1.0 / (1.0 + (room_number - 1) * 0.05))

        # -- Boss room: no preferred type overrides -- #
        if room_number % 5 == 0:
            d["preferred_types"] = ["boss"]
            d["difficulty_label"] = "BOSS ROOM"
        else:
            d["preferred_types"] = preferred if preferred else ["basic"]
            if difficulty_score >= 3:
                d["difficulty_label"] = "Hard"
            elif difficulty_score >= 1:
                d["difficulty_label"] = "Medium"
            else:
                d["difficulty_label"] = "Normal"

        # ---- Simple RL weight update ---------------------------------- #
        self._rl_update(summary, dmg_taken)

        self.directives = d
        return d

    def _rl_update(self, summary: dict, reward_signal: float):
        """
        Minimal policy-gradient-style nudge.
        reward_signal = damage_taken (lower = better for player, higher = better for AI).
        Nudges weights toward behaviors that challenged the player.
        """
        features = np.array([
            summary["shots_per_minute"] / 120.0,
            summary["mobility_score"],
            summary["aggression_level"],
            summary["avg_enemy_distance"] / 400.0,
            min(summary["survival_time"] / 120.0, 1.0),
        ])
        # Positive reward = player took damage = AI "won" → reinforce current weights
        delta = (reward_signal / 50.0) * features
        self._weights += 0.1 * delta
        self._weights = np.clip(self._weights, -1.0, 1.0)

    def get_directives(self) -> dict:
        return self.directives

    def get_history_summary(self) -> list:
        return self.history[-5:]  # last 5 rooms
