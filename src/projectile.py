import pygame
import math

class Projectile:
    def __init__(self, x, y, is_player=True):
        self.x = x
        self.y = y
        self.speed = 10
        self.is_player = is_player
        self.active = True
        self.width = 4
        self.height = 15
        
        if is_player:
            self.color = (100, 255, 100)
        else:
            self.color = (255, 100, 100)

    def update(self):
        if self.is_player:
            self.y -= self.speed
        else:
            self.y += self.speed
            
        if self.y < 0 or self.y > 720:
            self.active = False

    def draw(self, surface):
        if self.is_player:
            pygame.draw.rect(surface, self.color, (self.x - 2, self.y, 4, 15))
            pygame.draw.rect(surface, (200, 255, 200), (self.x - 1, self.y, 2, 12))
        else:
            pygame.draw.rect(surface, self.color, (self.x - 3, self.y - 5, 6, 20))
            pygame.draw.rect(surface, (255, 200, 200), (self.x - 1, self.y - 3, 2, 16))

class ProjectileManager:
    def __init__(self):
        self.player_projectiles = []
        self.enemy_projectiles = []

    def add_player_projectile(self, x, y):
        self.player_projectiles.append(Projectile(x, y, True))

    def add_enemy_projectile(self, x, y):
        self.enemy_projectiles.append(Projectile(x, y, False))

    def update(self):
        for p in self.player_projectiles:
            p.update()
        for p in self.enemy_projectiles:
            p.update()
            
        self.player_projectiles = [p for p in self.player_projectiles if p.active]
        self.enemy_projectiles = [p for p in self.enemy_projectiles if p.active]

    def draw(self, surface):
        for p in self.player_projectiles:
            p.draw(surface)
        for p in self.enemy_projectiles:
            p.draw(surface)