import pygame
import math

class Player:
    def __init__(self, screen_width, screen_height):
        self.x = screen_width // 2
        self.y = screen_height - 100
        self.width = 60
        self.height = 40
        self.speed = 5
        self.speed_x = 0
        self.speed_y = 0
        self.health = 100
        self.max_health = 100
        self.angle = 0
        self.shoot_delay = 0
        self.shoot_cooldown = 15
        self.color = (100, 200, 255)
        
        self.points = [
            (30, 0),
            (50, 20),
            (45, 35),
            (15, 35),
            (10, 20)
        ]
        
        self.engine_glow = 0

    def update(self, keys):
        self.speed_x = 0
        self.speed_y = 0
        
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.speed_x = -self.speed
            self.angle = max(-15, self.angle - 2)
        elif keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.speed_x = self.speed
            self.angle = min(15, self.angle + 2)
        else:
            self.angle = 0
            
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            self.speed_y = -self.speed
        elif keys[pygame.K_DOWN] or keys[pygame.K_s]:
            self.speed_y = self.speed
        
        self.x += self.speed_x
        self.y += self.speed_y
        
        self.x = max(30, min(1280 - 30, self.x))
        self.y = max(40, min(720 - 40, self.y))
        
        if self.shoot_delay > 0:
            self.shoot_delay -= 1
            
        self.engine_glow = (self.engine_glow + 0.3) % (2 * math.pi)

    def shoot(self, projectile_manager):
        if self.shoot_delay == 0:
            projectile_manager.add_player_projectile(self.x, self.y - 20)
            self.shoot_delay = self.shoot_cooldown

    def check_collision(self, enemy):
        distance = math.sqrt((self.x - enemy.x) ** 2 + (self.y - enemy.y) ** 2)
        return distance < (self.width // 2 + enemy.width // 2)

    def draw(self, surface):
        glow_intensity = int(100 + 100 * math.sin(self.engine_glow))
        engine_color = (255, glow_intensity, 50)
        
        points = [(self.x + p[0] - 30, self.y + p[1] - 17) for p in self.points]
        
        pygame.draw.polygon(surface, engine_color, [
            (self.x - 5, self.y + 15),
            (self.x - 15, self.y + 20),
            (self.x - 5, self.y + 25)
        ])
        
        pygame.draw.polygon(surface, self.color, points)
        pygame.draw.polygon(surface, (150, 220, 255), points, 2)
        
        pygame.draw.line(surface, (200, 100, 50), (self.x - 3, self.y + 10), (self.x - 10, self.y + 15), 3)
        pygame.draw.line(surface, (200, 100, 50), (self.x - 3, self.y + 20), (self.x - 10, self.y + 20), 3)
        pygame.draw.line(surface, (200, 100, 50), (self.x - 3, self.y + 30), (self.x - 10, self.y + 25), 3)