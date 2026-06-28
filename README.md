# Adaptive Dungeon Survival Game 🗡️

A top-down 2D dungeon survival game with an AI system that learns your playstyle and adapts enemy strategies every room.

---

## Quick Start

```bash
# 1. Install dependencies
pip install pygame numpy

# 2. Run the game
cd adaptive_dungeon_ai
python main.py
```

---

## Controls

| Key / Input       | Action                         |
|-------------------|--------------------------------|
| **WASD** / Arrows | Move player                    |
| **Left Click**    | Shoot toward cursor            |
| **SPACE**         | Shoot (uses last aim direction)|
| **ESC**           | Quit to Game Over screen       |
| **R**             | Restart (on end screen)        |

---

## Gameplay Loop

1. Fight waves of enemies in each dungeon room
2. Clear all enemies → choose 1 of 3 upgrades
3. Advance to the next room (harder, AI-adapted)
4. Every 5 rooms → **Boss Room** (no upgrade, +40 HP on win)
5. Survive 20 rooms to win!

---

## AI Adaptive System

The `BehaviorTracker` records each room:
- Shots per minute (aggression)
- Movement distance (mobility)
- Average distance to nearest enemy
- Damage taken / dealt
- Accuracy

After each room, `AdaptiveAI.analyze()` adjusts:

| Player Behavior         | AI Response                          |
|-------------------------|--------------------------------------|
| Stays far from enemies  | Spawns faster chasers, wider aggro   |
| Rushes enemies          | Spawns tanks with more HP            |
| Mobile + high fire rate | Ranged enemies spread out in a fan   |
| Takes little damage     | Faster spawn rate, more enemies      |
| Takes lots of damage    | Slightly eases spawn rate            |

A lightweight RL weight-update nudges the AI to repeat strategies that dealt damage to the player.

---

## Enemy Types

| Type    | Behavior                                  |
|---------|-------------------------------------------|
| Basic   | Chases player at normal speed             |
| Tank    | Slow, high HP, heavy contact damage       |
| Fast    | Very quick, low HP                        |
| Ranged  | Maintains distance, fires projectiles     |
| Boss    | All-around threat; enters enrage at 50% HP|

---

## Upgrades (3 shown per room, 8 possible)

- ⚡ +25% Fire Rate
- ❤ +3 Max HP
- ↩ Ricocheting Bullets
- 💥 +20% Damage
- 👟 +15% Movement Speed
- 🛡 +30 Shield HP
- ➤ Piercing Bullets
- → +Bullet Speed

---

## File Structure

```
adaptive_dungeon_ai/
├── main.py            # Entry point
├── game_manager.py    # State machine, collision, save/load
├── player.py          # Player, Bullet, Particle
├── enemy.py           # Basic, Tank, Fast, Ranged, Boss enemies
├── enemy_spawner.py   # Wave generation respecting AI directives
├── dungeon_room.py    # Procedural room rendering
├── behavior_tracker.py# Records player metrics
├── adaptive_ai.py     # Analyzes metrics → spawn directives + RL update
├── upgrade_system.py  # Upgrade selection UI
├── requirements.txt
└── assets/
    ├── sprites/       # (add custom sprites here)
    └── sounds/        # (add sound files here)
```

---

## Save File

Session stats are saved to `player_stats.json` on death, including best score.
