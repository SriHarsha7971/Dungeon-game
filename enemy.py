"""
enemy.py
Enemies with anti-clumping system + cinematic Vecna boss fight.
"""

import math
import random
import pygame
from audio import audio


# ------------------------------------------------
# Sprite Loader
# ------------------------------------------------

def load_enemy_sprite(path, size):
    img = pygame.image.load(path).convert_alpha()
    img = pygame.transform.scale(img, size)
    return img


# ------------------------------------------------
# Enemy Bullet (Improved Glow)
# ------------------------------------------------

class EnemyBullet(pygame.sprite.Sprite):

    def __init__(self, x, y, dx, dy, damage=8, speed=6, color=(255,70,70)):

        super().__init__()

        r = 6
        self.image = pygame.Surface((r*4,r*4), pygame.SRCALPHA)

        cx = r*2
        cy = r*2

        # AAA glow effect
        pygame.draw.circle(self.image,(255,80,80,60),(cx,cy),r+6)
        pygame.draw.circle(self.image,(255,100,100,120),(cx,cy),r+3)
        pygame.draw.circle(self.image,color,(cx,cy),r)

        self.rect = self.image.get_rect(center=(x,y))
        self.pos = pygame.Vector2(x,y)

        L = math.hypot(dx,dy) or 1
        self.vel = pygame.Vector2(dx/L*speed, dy/L*speed)

        self.damage = damage
        self.lifetime = 150

    def update(self, room_rect=None):

        self.pos += self.vel
        self.rect.center = self.pos

        self.lifetime -= 1

        if self.lifetime <= 0 or (room_rect and not room_rect.collidepoint(self.pos)):
            self.kill()


# ------------------------------------------------
# Vecna Bullet (Purple Magic AAA)
# ------------------------------------------------

class VecnaBullet(pygame.sprite.Sprite):

    def __init__(self, x, y, dx, dy, damage=20, speed=7):

        super().__init__()

        r = 8
        self.image = pygame.Surface((r*4,r*4), pygame.SRCALPHA)

        cx = r*2
        cy = r*2

        pygame.draw.circle(self.image,(170,80,255,60),(cx,cy),r+7)
        pygame.draw.circle(self.image,(200,100,255,140),(cx,cy),r+3)
        pygame.draw.circle(self.image,(240,180,255),(cx,cy),r)

        self.rect = self.image.get_rect(center=(x,y))
        self.pos = pygame.Vector2(x,y)

        L = math.hypot(dx,dy) or 1
        self.vel = pygame.Vector2(dx/L*speed, dy/L*speed)

        self.damage = damage
        self.lifetime = 180

    def update(self, room_rect=None):

        self.pos += self.vel
        self.rect.center = self.pos

        self.lifetime -= 1

        if self.lifetime <= 0 or (room_rect and not room_rect.collidepoint(self.pos)):
            self.kill()


# ------------------------------------------------
# Base Enemy
# ------------------------------------------------

class Enemy(pygame.sprite.Sprite):

    TYPE = "enemy"
    SIZE = 20
    BASE_HP = 40
    BASE_SPEED = 2.0
    BASE_DAMAGE = 10
    SCORE_VALUE = 10

    def __init__(self, x, y, sprite_path, sprite_size, hp_mult=1.0, speed_mult=1.0):

        super().__init__()

        self._base_image = load_enemy_sprite(sprite_path, sprite_size)
        self.image = self._base_image.copy()

        self.rect = self.image.get_rect(center=(x,y))
        self.pos = pygame.Vector2(x,y)

        self.max_hp = max(1,int(self.BASE_HP*hp_mult))
        self.hp = float(self.max_hp)

        # Slight difficulty scaling
        self.speed = self.BASE_SPEED * speed_mult * random.uniform(1.0,1.2)

        self.damage = self.BASE_DAMAGE

        self.alive_flag = True
        self.bullets = pygame.sprite.Group()

        self._hit_flash = 0


    def _clamp(self, room_rect):

        m = self.SIZE

        self.pos.x = max(room_rect.left+m, min(room_rect.right-m,self.pos.x))
        self.pos.y = max(room_rect.top+m, min(room_rect.bottom-m,self.pos.y))

        self.rect.center = self.pos


    def update(self, player_pos, room_rect, spread=False, neighbors=None):

        move = pygame.Vector2(0,0)

        to_player = player_pos - self.pos

        if to_player.length() > 1:
            move += to_player.normalize()

        # Anti-clumping algorithm
        if neighbors:

            MIN_DIST = 90
            push = pygame.Vector2(0,0)

            for other in neighbors:

                if other is self:
                    continue

                diff = self.pos - other.pos
                dist = diff.length()

                if 0 < dist < MIN_DIST:

                    strength = (MIN_DIST - dist) / MIN_DIST
                    push += diff.normalize() * strength * 4.0

            move += push

        if move.length() > 0:
            move = move.normalize()

        self.pos += move * self.speed
        self._clamp(room_rect)

        if player_pos.x < self.pos.x:
            self.image = self._base_image
        else:
            self.image = pygame.transform.flip(self._base_image, True, False)

        self.rect.center = (int(self.pos.x), int(self.pos.y))

        self.bullets.update(room_rect)

        if self._hit_flash > 0:
            self._hit_flash -= 1


    def take_damage(self, amount):

        self.hp -= amount
        self._hit_flash = 6

        audio.hit.play()

        if self.hp <= 0:
            self.alive_flag = False
            self.kill()


    def draw(self, surface):

        surface.blit(self.image,self.rect)
        self.bullets.draw(surface)

        bw = self.SIZE*2
        bx = self.rect.centerx - bw//2
        by = self.rect.top - 7

        pygame.draw.rect(surface,(50,0,0),(bx,by,bw,4))

        ratio = self.hp/self.max_hp
        pygame.draw.rect(surface,(200,40,40),(bx,by,int(bw*ratio),4))


# ------------------------------------------------
# Enemy Types
# ------------------------------------------------

class BasicEnemy(Enemy):

    def __init__(self,x,y,hp_mult=1.0,speed_mult=1.0):

        super().__init__(
            x,y,
            "assets/enemies/demogorgon.png",
            (90,110),
            hp_mult,
            speed_mult
        )


class TankEnemy(Enemy):

    BASE_HP = 100
    BASE_SPEED = 1.4

    def __init__(self,x,y,hp_mult=1.0,speed_mult=1.0):

        super().__init__(
            x,y,
            "assets/enemies/demodog.png",
            (95,70),
            hp_mult,
            speed_mult
        )


class FastEnemy(Enemy):

    BASE_HP = 30
    BASE_SPEED = 5.8

    def __init__(self,x,y,hp_mult=1.0,speed_mult=1.0):

        super().__init__(
            x,y,
            "assets/enemies/demobat.png",
            (65,45),
            hp_mult,
            speed_mult
        )


# ------------------------------------------------
# Ranged Enemy (Demogorgon)
# ------------------------------------------------

class RangedEnemy(Enemy):

    SHOOT_INTERVAL = 70

    def __init__(self,x,y,hp_mult=1.0,speed_mult=1.0):

        super().__init__(
            x,y,
            "assets/enemies/demogorgon.png",
            (95,115),
            hp_mult,
            speed_mult
        )

        self._shoot_timer = random.randint(0,self.SHOOT_INTERVAL)

    def update(self, player_pos, room_rect, spread=False, neighbors=None):

        super().update(player_pos, room_rect, spread, neighbors)

        self._shoot_timer -= 1

        if self._shoot_timer <= 0:

            dx = player_pos.x - self.pos.x
            dy = player_pos.y - self.pos.y

            base = math.atan2(dy,dx)

            for a in [-20,0,20]:

                ang = base + math.radians(a)

                self.bullets.add(
                    EnemyBullet(
                        self.pos.x,
                        self.pos.y,
                        math.cos(ang),
                        math.sin(ang)
                    )
                )

            self._shoot_timer = self.SHOOT_INTERVAL


# ------------------------------------------------
# Vecna Boss
# ------------------------------------------------

class BossEnemy(Enemy):

    BASE_HP = 1100
    BASE_SPEED = 1.8

    def __init__(self,x,y,hp_mult=1.0,speed_mult=1.0):

        super().__init__(
            x,y,
            "assets/enemies/vecna.png",
            (170,210),
            hp_mult,
            speed_mult
        )

        self.attack_timer = 100
        self.attack_type = random.choice(["radial","triple","teleport","pulse"])

        self.phase2 = False
        self.teleport_timer = 0
        self.teleport_hint = None

        self.charging = False
        self.charge_timer = 0


    def update(self, player_pos, room_rect, spread=False, neighbors=None):

        super().update(player_pos, room_rect, spread, neighbors)

        if not self.phase2 and self.hp < self.max_hp * 0.5:
            self.phase2 = True


        if self.charging:

            self.charge_timer -= 1

            if self.charge_timer <= 0:

                self.charging = False
                self.execute_attack(player_pos)

        else:

            self.attack_timer -= 1

            if self.attack_timer <= 0:

                self.charging = True
                self.charge_timer = 25


    def execute_attack(self, player_pos):

        audio.boss_attack.play()

        if self.attack_type == "radial":

            for i in range(18):

                ang = math.radians(i*20)

                self.bullets.add(
                    VecnaBullet(
                        self.pos.x,
                        self.pos.y,
                        math.cos(ang),
                        math.sin(ang)
                    )
                )


        elif self.attack_type == "triple":

            dx = player_pos.x - self.pos.x
            dy = player_pos.y - self.pos.y

            base = math.atan2(dy,dx)

            for a in [-25,0,25]:

                ang = base + math.radians(a)

                self.bullets.add(
                    VecnaBullet(
                        self.pos.x,
                        self.pos.y,
                        math.cos(ang),
                        math.sin(ang)
                    )
                )


        elif self.attack_type == "pulse":

            for i in range(26):

                ang = math.radians(i*14)

                self.bullets.add(
                    VecnaBullet(
                        self.pos.x,
                        self.pos.y,
                        math.cos(ang),
                        math.sin(ang),
                        damage=25,
                        speed=5
                    )
                )


        elif self.attack_type == "teleport":

            offset_x = random.randint(-150,150)
            offset_y = random.randint(-150,150)

            tx = player_pos.x + offset_x
            ty = player_pos.y + offset_y

            self.teleport_hint = (tx,ty)
            self.teleport_timer = 25


        self.attack_type = random.choice(["radial","triple","teleport","pulse"])
        self.attack_timer = 50 if self.phase2 else 80


    def draw(self, surface):

        super().draw(surface)

        if self.charging:

            radius = 40 + int(10 * math.sin(pygame.time.get_ticks()*0.02))

            pygame.draw.circle(
                surface,
                (180,70,255),
                self.rect.center,
                radius,
                3
            )

        if self.teleport_timer > 0 and self.teleport_hint:

            pygame.draw.circle(
                surface,
                (255,50,50),
                (int(self.teleport_hint[0]),int(self.teleport_hint[1])),
                40,
                3
            )


# ------------------------------------------------

ENEMY_CLASSES = {
    "basic": BasicEnemy,
    "tank": TankEnemy,
    "fast": FastEnemy,
    "ranged": RangedEnemy,
    "boss": BossEnemy,
}