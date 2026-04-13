import pygame

class HUD:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.font = pygame.font.Font(None, 36)
        self.small_font = pygame.font.Font(None, 24)
        
    def draw(self, surface, health, score, wave):
        pygame.draw.rect(surface, (0, 50, 100), (10, 10, 220, 30))
        
        health_width = int((health / 100) * 200)
        if health > 50:
            health_color = (0, 255, 0)
        elif health > 25:
            health_color = (255, 255, 0)
        else:
            health_color = (255, 0, 0)
        
        pygame.draw.rect(surface, (0, 100, 50), (20, 20, health_width, 10))
        
        health_text = self.small_font.render(f"SHIELDS: {health}%", True, (255, 255, 255))
        surface.blit(health_text, (20, 35))
        
        score_text = self.font.render(f"SCORE: {score}", True, (255, 255, 0))
        surface.blit(score_text, (self.width - 200, 20))
        
        wave_text = self.font.render(f"WAVE {wave}", True, (100, 200, 255))
        surface.blit(wave_text, (self.width // 2 - 50, 20))
        
        controls_text = self.small_font.render("WASD/Arrows: Move | SPACE: Fire | ESC: Quit", True, (150, 150, 150))
        surface.blit(controls_text, (self.width // 2 - 200, self.height - 30))