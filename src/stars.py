import pygame
import random

class Star:
    def __init__(self, screen_width, screen_height, layer):
        self.x = random.randint(0, screen_width)
        self.y = random.randint(0, screen_height)
        self.layer = layer
        
        if layer == 0:
            self.size = 1
            self.speed = 0.5
            self.color = (80, 80, 100)
        elif layer == 1:
            self.size = 1.5
            self.speed = 1
            self.color = (120, 120, 140)
        else:
            self.size = 2
            self.speed = 2
            self.color = (200, 200, 220)

    def update(self, player_speed_x, player_speed_y):
        self.x -= player_speed_x * self.speed
        self.y -= player_speed_y * self.speed
        
        if self.x < 0:
            self.x = 1280
        elif self.x > 1280:
            self.x = 0
            
        if self.y < 0:
            self.y = 720
        elif self.y > 720:
            self.y = 0

    def draw(self, surface):
        pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), int(self.size))

class StarField:
    def __init__(self, screen_width, screen_height):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.stars = []
        
        for layer in range(3):
            num_stars = 50 + layer * 30
            for _ in range(num_stars):
                self.stars.append(Star(screen_width, screen_height, layer))

    def update(self, player_speed_x, player_speed_y):
        for star in self.stars:
            star.update(player_speed_x, player_speed_y)

    def draw(self, surface):
        for star in self.stars:
            star.draw(surface)