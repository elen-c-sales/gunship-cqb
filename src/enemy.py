import pygame
import random
import math

class Enemy:
    def __init__(self, screen_width, screen_height):
        self.x = random.randint(50, screen_width - 50)
        self.y = -50
        self.width = 40
        self.height = 30
        self.speed = random.randint(2, 4)
        self.health = 30
        self.color = (255, 80, 80)
        self.points = [
            (20, 0),
            (40, 15),
            (20, 30),
            (0, 15)
        ]
        self.wobble = random.random() * math.pi * 2
        self.wobble_speed = 0.05

    def update(self):
        self.y += self.speed
        self.wobble += self.wobble_speed
        self.x += math.sin(self.wobble) * 1.5

    def is_off_screen(self, screen_height):
        return self.y > screen_height + 50

    def draw(self, surface):
        points = [(self.x + p[0] - 20, self.y + p[1] - 15) for p in self.points]
        pygame.draw.polygon(surface, self.color, points)
        pygame.draw.polygon(surface, (255, 150, 150), points, 2)
        
        pygame.draw.polygon(surface, (255, 200, 50), [
            (self.x - 5, self.y + 10),
            (self.x - 15, self.y + 15),
            (self.x - 5, self.y + 20)
        ])

class EnemyManager:
    def __init__(self, screen_width, screen_height):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.enemies = []
        self.wave = 1
        self.enemies_to_spawn = 5
        self.spawn_timer = 0
        self.all_cleared = False

    def spawn_wave(self, wave_num):
        self.wave = wave_num
        self.enemies_to_spawn = 5 + wave_num * 2
        self.all_cleared = False

    def update(self):
        if self.enemies_to_spawn > 0:
            self.spawn_timer += 1
            if self.spawn_timer >= 60:
                self.enemies.append(Enemy(self.screen_width, self.screen_height))
                self.enemies_to_spawn -= 1
                self.spawn_timer = 0
        elif len(self.enemies) == 0:
            self.all_cleared = True
        
        for enemy in self.enemies:
            enemy.update()
        
        self.enemies = [e for e in self.enemies if not e.is_off_screen(self.screen_height)]

    def check_collision(self, projectile):
        for enemy in self.enemies[:]:
            distance = math.sqrt((projectile.x - enemy.x) ** 2 + (projectile.y - enemy.y) ** 2)
            if distance < enemy.width // 2 + 5:
                enemy.health -= 10
                projectile.active = False
                if enemy.health <= 0:
                    self.enemies.remove(enemy)
                return True
        return False

    def draw(self, surface):
        for enemy in self.enemies:
            enemy.draw(surface)