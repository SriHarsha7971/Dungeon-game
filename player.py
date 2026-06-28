"""
player.py
Player system using external pixel sprite image
FIXED: ricochet bullets + shield system
"""

import math
import time
import random
import pygame
from pixel_art import PAL, make_coin_sprite


# ─────────────────────────────────────────────
# BULLET
# ─────────────────────────────────────────────

class Bullet(pygame.sprite.Sprite):

    def __init__(self, x, y, dx, dy, damage=10, speed=11,
                 color=None, radius=4, ricochet=False, piercing=False):

        super().__init__()

        color = color or PAL["psychic"]

        self.image = pygame.Surface((radius*2+2, radius*2+2), pygame.SRCALPHA)

        pygame.draw.circle(self.image, (*color[:3],80),(radius+1,radius+1),radius+1)
        pygame.draw.circle(self.image, color,(radius+1,radius+1),radius)
        pygame.draw.circle(self.image,(90,230,255),(radius+1,radius+1),max(1,radius-2))

        self.rect = self.image.get_rect(center=(x,y))

        self.pos = pygame.math.Vector2(x,y)

        length = math.hypot(dx,dy) or 1
        self.vel = pygame.math.Vector2(dx/length*speed, dy/length*speed)

        self.damage = damage
        self.ricochet = ricochet
        self.piercing = piercing

        self.bounces = 0
        self.max_bounces = 3
        self.lifetime = 90


    def update(self, room_rect=None):

        self.pos += self.vel
        self.rect.center = self.pos

        self.lifetime -= 1

        if self.lifetime <= 0:
            self.kill()
            return

        if not room_rect:
            return

        # RICOCHET SYSTEM
        if self.ricochet:

            bounced = False

            if self.pos.x <= room_rect.left or self.pos.x >= room_rect.right:
                self.vel.x *= -1
                bounced = True

            if self.pos.y <= room_rect.top or self.pos.y >= room_rect.bottom:
                self.vel.y *= -1
                bounced = True

            if bounced:
                self.bounces += 1

            if self.bounces >= self.max_bounces:
                self.kill()

        else:
            if not room_rect.collidepoint(self.pos):
                self.kill()


# ─────────────────────────────────────────────
# PARTICLE
# ─────────────────────────────────────────────

class Particle(pygame.sprite.Sprite):

    def __init__(self, x, y, color=(255,200,50)):

        super().__init__()

        size = random.randint(2,5)

        self.image = pygame.Surface((size,size), pygame.SRCALPHA)
        self.image.fill(color)

        self.rect = self.image.get_rect(center=(x,y))

        self.pos = pygame.math.Vector2(x,y)

        angle = random.uniform(0,2*math.pi)
        speed = random.uniform(1.5,5)

        self.vel = pygame.math.Vector2(
            math.cos(angle)*speed,
            math.sin(angle)*speed
        )

        self.life = random.randint(8,22)
        self.max_life = self.life


    def update(self,*_):

        self.pos += self.vel
        self.vel *= 0.87

        self.rect.center = self.pos

        self.life -= 1

        alpha = int(255*self.life/self.max_life)
        self.image.set_alpha(alpha)

        if self.life <= 0:
            self.kill()


# ─────────────────────────────────────────────
# COIN DROP
# ─────────────────────────────────────────────

class CoinDrop(pygame.sprite.Sprite):

    def __init__(self,x,y):

        super().__init__()

        self.image = make_coin_sprite()
        self.rect = self.image.get_rect(center=(x,y))

        self.pos = pygame.math.Vector2(x,y)

        self.vel = pygame.math.Vector2(
            random.uniform(-2,2),
            random.uniform(-3,-1)
        )

        self.life = 40


    def update(self,*_):

        self.vel.y += 0.18
        self.pos += self.vel

        self.rect.center = self.pos

        self.life -= 1

        if self.life <= 0:
            self.kill()


# ─────────────────────────────────────────────
# PLAYER
# ─────────────────────────────────────────────

class Player(pygame.sprite.Sprite):

    BASE_SPEED = 4.2
    BASE_MAX_HP = 100
    BASE_DAMAGE = 20
    BASE_FIRE_RATE = 0.26


    def __init__(self, x, y, tracker):

        super().__init__()

        sprite = pygame.image.load("sprites/player.png").convert_alpha()

        rect = sprite.get_bounding_rect()
        sprite = sprite.subsurface(rect)

        sprite = pygame.transform.scale(sprite,(72,90))

        self.sprite_left = sprite
        self.sprite_right = pygame.transform.flip(sprite, True, False)

        self.image = self.sprite_left
        self.rect = self.image.get_rect(center=(x,y))

        self.pos = pygame.math.Vector2(x,y)

        self.max_hp = self.BASE_MAX_HP
        self.hp = float(self.max_hp)

        self.speed = self.BASE_SPEED
        self.damage 
        = self.BASE_DAMAGE
        self.fire_rate = self.BASE_FIRE_RATE
        self.bullet_speed = 11

        # upgrades
        self.ricochet = False
        self.piercing = False
        self.shield_hp = 0

        self.score = 0
        self.level = 1

        self._last_shot = 0
        self._iframes = 0

        self.alive_flag = True
        self.tracker = tracker

        self.bullets = pygame.sprite.Group()
        self.particles = pygame.sprite.Group()
        self.coins = pygame.sprite.Group()


    # ─────────────────────────────
    # INPUT
    # ─────────────────────────────

    def handle_input(self, keys, mouse_pos, room_rect):

        move = pygame.math.Vector2(0,0)

        if keys[pygame.K_w] or keys[pygame.K_UP]:
            move.y -= 1
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            move.y += 1
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            move.x -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            move.x += 1

        if move.length() > 0:
            move = move.normalize()*self.speed

        self.pos += move

        margin = 12

        self.pos.x = max(room_rect.left+margin,
                         min(room_rect.right-margin,self.pos.x))

        self.pos.y = max(room_rect.top+margin,
                         min(room_rect.bottom-margin,self.pos.y))

        self.rect.center = self.pos

        self.tracker.record_player_position(self.pos.x,self.pos.y)

        if mouse_pos[0] > self.pos.x:
            self.image = self.sprite_right
        else:
            self.image = self.sprite_left

        mb = pygame.mouse.get_pressed()

        if mb[0] or keys[pygame.K_SPACE]:
            self._try_shoot(mouse_pos)


    # ─────────────────────────────
    # SHOOT
    # ─────────────────────────────

    def _try_shoot(self,target):

        now = time.time()

        if now - self._last_shot < self.fire_rate:
            return

        self._last_shot = now

        dx = target[0] - self.pos.x
        dy = target[1] - self.pos.y

        bullet = Bullet(
            self.pos.x,
            self.pos.y,
            dx,
            dy,
            damage=self.damage,
            speed=self.bullet_speed,
            ricochet=self.ricochet,
            piercing=self.piercing
        )

        self.bullets.add(bullet)

        self.tracker.record_shot()


    # ─────────────────────────────
    # DAMAGE (FIXED SHIELD)
    # ─────────────────────────────

    def take_damage(self,amount):

        if self._iframes > 0:
            return

        # SHIELD absorbs damage first
        if self.shield_hp > 0:

            absorbed = min(amount, self.shield_hp)
            self.shield_hp -= absorbed
            amount -= absorbed

        if amount > 0:
            self.hp -= amount

        self.tracker.record_damage_taken(amount)

        self._iframes = 28

        for _ in range(8):
            self.particles.add(
                Particle(self.pos.x,self.pos.y,(220,40,40))
            )

        if self.hp <= 0:0
            self.hp = 0
            self.alive_flag = False


    # ─────────────────────────────
    # HEAL (fix for earlier crash)
    # ─────────────────────────────

    def heal(self,amount):

        self.hp = min(self.max_hp, self.hp + amount)


    # ─────────────────────────────
    # SPAWN COINS
    # ─────────────────────────────

    def spawn_coins(self, x, y, count=3):

        for _ in range(count):
            self.coins.add(CoinDrop(x, y))


    # ─────────────────────────────
    # APPLY UPGRADE
    # ─────────────────────────────

    def apply_upgrade(self, upgrade_id):

        table = {

            "fire_rate": lambda:
            setattr(self, "fire_rate", max(0.06, self.fire_rate * 0.75)),

            "max_hp": lambda:
            (
                setattr(self, "max_hp", self.max_hp + 25),
                setattr(self, "hp", min(self.max_hp, self.hp + 25))
            ),

            "ricochet": lambda:
            setattr(self, "ricochet", True),

            "damage": lambda:
            setattr(self, "damage", int(self.damage * 1.2)),

            "speed": lambda:
            setattr(self, "speed", min(7.5, self.speed * 1.15)),

            "shield": lambda:
            setattr(self, "shield_hp", self.shield_hp + 40),

            "piercing": lambda:
            setattr(self, "piercing", True),

            "bullet_speed": lambda:
            setattr(self, "bullet_speed", self.bullet_speed + 2)
        }

        fn = table.get(upgrade_id)

        if fn:
            fn()


    # ─────────────────────────────
    # UPDATE
    # ─────────────────────────────

    def update(self,room_rect=None):

        if self._iframes > 0:
            self._iframes -= 1

        self.bullets.update(room_rect)
        self.particles.update()
        self.coins.update()


    # ─────────────────────────────
    # DRAW
    # ─────────────────────────────

    def draw(self,surface):

        self.coins.draw(surface)

        if not (self._iframes > 0 and (self._iframes//5)%2==1):
            surface.blit(self.image,self.rect)

        self.particles.draw(surface)
        self.bullets.draw(surface)


    def draw_hud(self, surface, font, screen_w):
        pass