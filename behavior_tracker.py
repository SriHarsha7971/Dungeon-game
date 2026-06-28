"""
behavior_tracker.py
Tracks player behavior metrics during gameplay for the adaptive AI system.
"""

import time
import numpy as np
from collections import deque


class BehaviorTracker:
    """
    Monitors and records player behavior to feed into the AdaptiveAI.
    Tracks aggression, movement style, positioning, and survival metrics.
    """

    def __init__(self):
        self.reset()

    def reset(self):
        """Reset all tracking metrics for a new room."""
        self.start_time = time.time()

        # Shot tracking
        self.shots_fired = 0
        self.shots_hit = 0

        # Movement tracking
        self.positions = deque(maxlen=300)   # last 300 recorded positions
        self.last_pos = None
        self.total_distance_moved = 0.0

        # Distance-to-enemy tracking
        self.distance_samples = deque(maxlen=200)

        # Damage taken
        self.damage_taken = 0
        self.damage_dealt = 0

        # Time-series shots (for shots-per-minute rolling window)
        self.shot_timestamps = deque(maxlen=500)

        # Preferred weapon (weapon id -> shots fired count)
        self.weapon_usage = {}

    # ------------------------------------------------------------------ #
    #  Event hooks called by other modules                                #
    # ------------------------------------------------------------------ #

    def record_shot(self, weapon_id: str = "default"):
        self.shots_fired += 1
        self.shot_timestamps.append(time.time())
        self.weapon_usage[weapon_id] = self.weapon_usage.get(weapon_id, 0) + 1

    def record_hit(self):
        self.shots_hit += 1

    def record_player_position(self, x: float, y: float):
        """Call every frame (or every N frames) with the player's world position."""
        pos = (x, y)
        if self.last_pos is not None:
            dx = x - self.last_pos[0]
            dy = y - self.last_pos[1]
            self.total_distance_moved += (dx * dx + dy * dy) ** 0.5
        self.last_pos = pos
        self.positions.append(pos)

    def record_enemy_distance(self, distance: float):
        """Average distance to the nearest enemy sampled each frame."""
        self.distance_samples.append(distance)

    def record_damage_taken(self, amount: float):
        self.damage_taken += amount

    def record_damage_dealt(self, amount: float):
        self.damage_dealt += amount

    # ------------------------------------------------------------------ #
    #  Computed metrics                                                   #
    # ------------------------------------------------------------------ #

    def get_shots_per_minute(self) -> float:
        """Rolling 60-second shots-per-minute."""
        now = time.time()
        cutoff = now - 60.0
        recent = [t for t in self.shot_timestamps if t >= cutoff]
        elapsed_minutes = min((now - self.start_time) / 60.0, 1.0) or 1.0
        return len(recent) / elapsed_minutes

    def get_mobility_score(self) -> float:
        """
        0.0 = completely stationary, 1.0 = constantly moving.
        Based on average frame-to-frame displacement.
        """
        if len(self.positions) < 2:
            return 0.5
        pts = np.array(self.positions)
        deltas = np.diff(pts, axis=0)
        avg_move = np.mean(np.linalg.norm(deltas, axis=1))
        # Normalize: >3 px/frame counts as highly mobile
        return float(min(avg_move / 3.0, 1.0))

    def get_preferred_weapon(self) -> str:
        if not self.weapon_usage:
            return "default"
        return max(self.weapon_usage, key=self.weapon_usage.get)

    def get_avg_enemy_distance(self) -> float:
        if not self.distance_samples:
            return 200.0
        return float(np.mean(self.distance_samples))

    def get_accuracy(self) -> float:
        if self.shots_fired == 0:
            return 0.0
        return self.shots_hit / self.shots_fired

    def get_survival_time(self) -> float:
        return time.time() - self.start_time

    def get_aggression_level(self) -> float:
        """
        Normalized 0-1 aggression.
        Combines shots-per-minute and proximity to enemies.
        High SPM + close distance = high aggression.
        """
        spm_norm = min(self.get_shots_per_minute() / 120.0, 1.0)  # 120 spm = max
        dist = self.get_avg_enemy_distance()
        proximity_norm = max(0.0, 1.0 - dist / 400.0)             # 400 px = far
        return (spm_norm + proximity_norm) / 2.0

    def get_summary(self) -> dict:
        """Return a full metrics snapshot."""
        return {
            "shots_per_minute": round(self.get_shots_per_minute(), 1),
            "mobility_score": round(self.get_mobility_score(), 3),
            "aggression_level": round(self.get_aggression_level(), 3),
            "avg_enemy_distance": round(self.get_avg_enemy_distance(), 1),
            "accuracy": round(self.get_accuracy(), 3),
            "damage_taken": round(self.damage_taken, 1),
            "damage_dealt": round(self.damage_dealt, 1),
            "survival_time": round(self.get_survival_time(), 1),
            "preferred_weapon": self.get_preferred_weapon(),
        }
