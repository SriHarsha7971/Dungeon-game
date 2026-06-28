import pygame
import os

pygame.mixer.init()

class Audio:

    def load(self, file):

        path = os.path.join("sounds", file)

        if os.path.exists(path):
            return pygame.mixer.Sound(path)
        else:
            print("Missing sound:", path)
            return None

    def __init__(self):

        self.hit = self.load("hit.mp3")
        self.thunder = self.load("thunder.mp3")
        self.boss_attack = self.load("boss_attack.mp3")

audio = Audio()