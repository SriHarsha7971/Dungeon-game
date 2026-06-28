"""
main.py
Adaptive Dungeon Survival — Pixel Art Edition
"""

import random
import math
import sys
import pygame
from game_manager import GameManager

FPS = 60
TITLE = "Adaptive Dungeon Survival  •  AI Edition"


# ─────────────────────────────────────
# Sound System
# ─────────────────────────────────────

class SoundManager:

    def __init__(self):

        pygame.mixer.init()
        self.sounds = {}

        try:
            self.sounds["thunder"] = pygame.mixer.Sound("sounds/thunder.mp3")
            self.sounds["enemy_hit"] = pygame.mixer.Sound("sounds/enemy_hit.mp3")
            self.sounds["boss_attack"] = pygame.mixer.Sound("sounds/boss_attack.mp3")
        except:
            print("⚠ Some sound files missing.")

        for s in self.sounds.values():
            s.set_volume(0.7)

    def play(self, name):

        if name in self.sounds:
            self.sounds[name].play()


sound = None


# ─────────────────────────────────────
# Intro Screen
# ─────────────────────────────────────

def intro_screen(screen, clock, width, height):

    title_font = pygame.font.SysFont("consolas", 90, bold=True)
    menu_font = pygame.font.SysFont("consolas", 40)
    info_font = pygame.font.SysFont("consolas", 22)

    menu_items = ["Start Game", "Quit"]
    selected = 0

    # skyline
    buildings = [random.randint(120, 300) for _ in range(20)]

    # fog
    fog = []
    for i in range(40):
        fog.append([
            random.randint(0, width),
            random.randint(0, height),
            random.uniform(0.2, 0.5),
            random.randint(80, 160)
        ])

    # ash
    ash = []
    for i in range(90):
        ash.append([
            random.randint(0, width),
            random.randint(0, height),
            random.uniform(0.3, 0.8),
            random.randint(1, 3)
        ])

    # lightning
    lightning_timer = 0
    lightning_flash = 0
    lightning_x = random.randint(0, width)

    glow_time = 0

    # menu music
    try:
        pygame.mixer.music.load("sounds/menu_music.mp3")
        pygame.mixer.music.set_volume(0.5)
        pygame.mixer.music.play(-1)
    except:
        print("menu music missing")

    while True:

        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if event.type == pygame.KEYDOWN:

                if event.key == pygame.K_UP:
                    selected = (selected - 1) % len(menu_items)

                if event.key == pygame.K_DOWN:
                    selected = (selected + 1) % len(menu_items)

                if event.key == pygame.K_RETURN:

                    if menu_items[selected] == "Start Game":
                        pygame.mixer.music.stop()
                        return

                    if menu_items[selected] == "Quit":
                        pygame.quit()
                        sys.exit()

        screen.fill((6, 10, 28))

        # skyline
        for i, h in enumerate(buildings):

            x = i * (width // 20)

            pygame.draw.rect(
                screen,
                (10, 10, 15),
                (x, height - h, width // 20 - 5, h)
            )

        # lightning system
        lightning_timer += 1

        if lightning_timer > 320:
            lightning_timer = 0
            lightning_flash = 6
            lightning_x = random.randint(0, width)

        if lightning_flash > 0:

            x = lightning_x
            y = 0

            for i in range(9):

                nx = x + random.randint(-40, 40)
                ny = y + random.randint(40, 80)

                pygame.draw.line(
                    screen,
                    (255, 80, 80),
                    (x, y),
                    (nx, ny),
                    3
                )

                x, y = nx, ny

            flash = pygame.Surface((width, height), pygame.SRCALPHA)
            flash.fill((255, 80, 80, 40))
            screen.blit(flash, (0, 0))

            lightning_flash -= 1

        # fog
        fog_surface = pygame.Surface((width, height), pygame.SRCALPHA)

        for p in fog:

            p[0] += p[2]

            if p[0] > width:
                p[0] = 0

            pygame.draw.circle(
                fog_surface,
                (120, 20, 40, 20),
                (int(p[0]), int(p[1])),
                p[3]
            )

        screen.blit(fog_surface, (0, 0))

        # ash
        for p in ash:

            p[1] += p[2]

            if p[1] > height:
                p[1] = 0
                p[0] = random.randint(0, width)

            pygame.draw.circle(
                screen,
                (40, 40, 40),
                (int(p[0]), int(p[1])),
                p[3]
            )

        # title glow
        glow_time += 0.05
        red_glow = int(200 + 55 * math.sin(glow_time))

        title = title_font.render(
            "DUNGEON SURVIVAL GAME",
            True,
            (red_glow, 40, 40)
        )

        screen.blit(
            title,
            (width // 2 - title.get_width() // 2, height * 0.18)
        )

        # menu
        for i, item in enumerate(menu_items):

            if i == selected:
                text = menu_font.render("▶ " + item, True, (255, 120, 120))
            else:
                text = menu_font.render(item, True, (200, 200, 220))

            screen.blit(
                text,
                (
                    width // 2 - text.get_width() // 2,
                    height * 0.45 + i * 60
                )
            )

        # instructions
        instructions = [
            "GAME INSTRUCTIONS",
            "W / A / S / D  : Move",
            "Mouse          : Aim",
            "SPACE          : Shoot"
        ]

        for i, line in enumerate(instructions):

            txt = info_font.render(line, True, (180, 180, 180))

            screen.blit(
                txt,
                (
                    width // 2 - txt.get_width() // 2,
                    height * 0.62 + i * 35
                )
            )

        pygame.display.flip()
        clock.tick(60)


# ─────────────────────────────────────
# MAIN GAME
# ─────────────────────────────────────

def main():

    global sound

    pygame.init()

    info = pygame.display.Info()
    SCREEN_W = info.current_w
    SCREEN_H = info.current_h

    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H), pygame.FULLSCREEN)
    pygame.display.set_caption(TITLE)

    clock = pygame.time.Clock()

    sound = SoundManager()

    # intro screen
    intro_screen(screen, clock, SCREEN_W, SCREEN_H)

    # loading screen
    screen.fill((8, 6, 12))
    font = pygame.font.SysFont("consolas", 22, bold=True)

    t = font.render("Loading dungeon…", False, (100, 80, 120))

    screen.blit(
        t,
        (
            SCREEN_W // 2 - t.get_width() // 2,
            SCREEN_H // 2 - t.get_height() // 2,
        ),
    )

    pygame.display.flip()

    game = GameManager(screen)

    # 🎵 gameplay music starts when game begins
    try:
        pygame.mixer.music.load("sounds/gameplay_music.mp3")
        pygame.mixer.music.set_volume(1)
        pygame.mixer.music.play(-1)
    except:
        print("⚠ gameplay music missing")

    # game loop
    while True:

        events = pygame.event.get()

        for e in events:

            if e.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if e.type == pygame.KEYDOWN:

                if e.key == pygame.K_F11:
                    pygame.display.toggle_fullscreen()

        game.update(events)
        game.draw()

        pygame.display.flip()
        clock.tick(FPS)


if __name__ == "__main__":
    main()