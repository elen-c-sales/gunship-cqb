import pygame
import math
import random
import sys

WIDTH = 1280
HEIGHT = 720

class Cockpit3DGame:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Wing Commander - Cockpit View")
        self.clock = pygame.time.Clock()
        
        self.player_pitch = 0
        self.player_yaw = 0
        self.speed = 0
        self.max_speed = 100
        
        self.enemies = []
        self.projectiles = []
        self.particles = []
        self.enemy_spawn_timer = 0
        
        self.weapon_cooldown = 0
        self.weapon_delay = 10
        
        self.health = 100
        self.shield = 100
        self.score = 0
        
        self.roll = 0
        self.target_roll = 0
        
        self.locked_enemy = None
        self.lock_timer = 0
        self.max_lock_time = 60 # frames to lock
        
        self.thrust = 50
        self.crosshair_offset = (0, 0)
        self.space_color = (5, 5, 15)
        self.generate_stars()
        
        # Load custom cockpit images
        try:
            self.cockpit_bg = pygame.image.load('assets/cockpitt-clean.png').convert_alpha()
            # Map white pixels to transparent safely
            self.cockpit_bg.set_colorkey((255, 255, 255))
            self.cockpit_bg = pygame.transform.scale(self.cockpit_bg, (WIDTH, HEIGHT))
            
            self.hand_img = pygame.image.load('assets/hand.png').convert_alpha()
            self.hand_base = pygame.transform.scale(self.hand_img, (WIDTH, HEIGHT))
        except Exception as e:
            print(f"Error loading cockpit assets: {e}")
            self.cockpit_bg = None
            self.hand_base = None
        
        self.running = True
        self.game_over = False

    def generate_stars(self):
        # 1. Background Stars (Distant, no Z motion)
        self.bg_stars = []
        for _ in range(150):
            # Sphere distribution for rotation
            phi = random.uniform(0, 2 * math.pi)
            costheta = random.uniform(-1, 1)
            theta = math.acos(costheta)
            # Far away radius
            r = 2000 
            self.bg_stars.append({
                'x': r * math.sin(theta) * math.cos(phi),
                'y': r * math.sin(theta) * math.sin(phi),
                'z': r * math.cos(theta),
                'brightness': random.uniform(0.3, 0.8)
            })
            
        # 2. Space Dust (Nearby, Z motion for speed sensation)
        self.space_dust = []
        for _ in range(80):
            self.space_dust.append({
                'x': random.uniform(-1500, 1500),
                'y': random.uniform(-800, 800),
                'z': random.uniform(100, 2000),
                'brightness': random.uniform(0.5, 1)
            })

    def project_3d_to_2d(self, x, y, z):
        if z <= 10:
            return None
        
        fov = 400
        scale = fov / z
        
        screen_x = WIDTH // 2 + x * scale
        screen_y = HEIGHT // 2 + y * scale
        
        return (screen_x, screen_y, scale)

    def transform_point(self, x, y, z):
        # Rotation is now applied persistently to coordinates in update()
        return (x, y, z)

    def rotate_point(self, x, y, z, yaw, pitch):
        cos_yaw = math.cos(yaw)
        sin_yaw = math.sin(yaw)
        cos_pitch = math.cos(pitch)
        sin_pitch = math.sin(pitch)
        
        rx = x * cos_yaw - z * sin_yaw
        rz = x * sin_yaw + z * cos_yaw
        
        ry = y * cos_pitch - rz * sin_pitch
        rz = y * sin_pitch + rz * cos_pitch
        
        return (rx, ry, rz)

    def spawn_enemy(self):
        angle_h = random.uniform(-math.pi/6, math.pi/6)
        angle_v = random.uniform(-math.pi/8, math.pi/8)
        distance = random.uniform(1500, 2500)
        
        x = math.sin(angle_h) * distance
        y = math.sin(angle_v) * distance
        z = distance
        
        # Enemies fly at a cruise speed slightly lower than player's max
        # This makes the chase more manageable
        cruise_speed = 75 + random.uniform(0, 5)
        
        self.enemies.append({
            'x': x, 'y': y, 'z': z,
            'vx': random.uniform(-2, 2),
            'vy': random.uniform(-2, 2),
            'vz': cruise_speed, 
            'health': 50,
            'max_health': 50,
            'id': random.randint(1000, 9999),
            'type': random.choice(['Dralthi', 'Salthi', 'Krant'])
        })

    def update(self):
        if self.game_over:
            return
            
        keys = pygame.key.get_pressed()
        
        # -- Movement Controls --
        turn_speed = 0.04
        
        # Arrows: Pitch and Yaw
        # Rotation (Yaw/Pitch) with damping and mechanical limits
        target_yaw = 0
        target_pitch = 0
        if keys[pygame.K_LEFT]: target_yaw = -1
        if keys[pygame.K_RIGHT]: target_yaw = 1
        if keys[pygame.K_UP]: target_pitch = -1
        if keys[pygame.K_DOWN]: target_pitch = 1
        
        # A/D: Roll synergy
        if keys[pygame.K_a]:
            self.target_roll = 30
            target_yaw -= 0.3
        elif keys[pygame.K_d]:
            self.target_roll = -30
            target_yaw += 0.3
        else:
            self.target_roll = 0
            
        # Smoothly reach the target positions
        self.player_yaw += (target_yaw - self.player_yaw) * 0.1
        self.player_pitch += (target_pitch - self.player_pitch) * 0.1
        
        # Hard mechanical stop for the manche/yoke
        self.player_yaw = max(-1.0, min(1.0, self.player_yaw))
        self.player_pitch = max(-1.0, min(1.0, self.player_pitch))
            
        # W/S: Throttle
        if keys[pygame.K_w]:
            self.thrust = min(self.thrust + 1.5, self.max_speed)
        elif keys[pygame.K_s]:
            self.thrust = max(self.thrust - 1.5, 10)
            
        self.speed += (self.thrust - self.speed) * 0.1
        self.player_pitch = max(-1.2, min(1.2, self.player_pitch))
        self.roll += (self.target_roll - self.roll) * 0.1
        
        # Spawning
        self.enemy_spawn_timer += 1
        if self.enemy_spawn_timer > 90 and len(self.enemies) < 4:
            self.spawn_enemy()
            self.enemy_spawn_timer = 0
        
        # Auto-centering crosshair (no more mouse dependency for logic, just visual)
        self.crosshair_offset = (0, 0)
        
        # -- Targeting Logic --
        potential_target = None
        best_dist = 150 # Radius in pixels to consider for locking
        
        cx, cy = WIDTH // 2, HEIGHT // 2
        
        for enemy in self.enemies:
            tx, ty, tz = self.transform_point(enemy['x'], enemy['y'], enemy['z'])
            proj = self.project_3d_to_2d(tx, ty, tz)
            if proj:
                sx, sy, _ = proj
                dist = math.sqrt((sx - cx)**2 + (sy - cy)**2)
                if dist < best_dist:
                    potential_target = enemy
                    best_dist = dist
        
        if potential_target:
            if self.locked_enemy and self.locked_enemy['id'] == potential_target['id']:
                self.lock_timer = min(self.lock_timer + 2, self.max_lock_time)
            else:
                self.locked_enemy = potential_target
                self.lock_timer = 0
        else:
            self.lock_timer = max(0, self.lock_timer - 1)
            if self.lock_timer == 0:
                self.locked_enemy = None

        # -- Global Orientation Update (Steering Physics) --
        # We rotate the ENTIRE WORLD persistently based on joystick input
        world_yaw = -self.player_yaw * 0.03   
        world_pitch = self.player_pitch * 0.03 
        
        # 1. Background Stars
        for star in self.bg_stars:
            star['x'], star['y'], star['z'] = self.rotate_point(star['x'], star['y'], star['z'], world_yaw, world_pitch)
            
        # 2. Space Dust
        for p in self.space_dust:
            p['x'], p['y'], p['z'] = self.rotate_point(p['x'], p['y'], p['z'], world_yaw, world_pitch)
            p['z'] -= self.speed * 1.5
            if p['z'] < -2000:
                p['z'] = 4000
                p['x'] = random.uniform(-2000, 2000)
                p['y'] = random.uniform(-2000, 2000)

        # 3. Enemies
        for enemy in self.enemies:
            # Rotate position around ship
            enemy['x'], enemy['y'], enemy['z'] = self.rotate_point(enemy['x'], enemy['y'], enemy['z'], world_yaw, world_pitch)
            # Persistence: move relative to ship speed
            enemy['z'] -= self.speed
            
            # Distance logic
            if enemy['z'] > 4000: # Escaped too far
                if enemy == self.locked_enemy: self.locked_enemy = None
                self.enemies.remove(enemy)
            elif enemy['z'] < 80: # Got too close / Overtaken
                # If they are still alive, they might weave or reset
                if enemy == self.locked_enemy: self.locked_enemy = None
                self.enemies.remove(enemy)
                if enemy['health'] > 0:
                    # Visual flare
                    self.add_particles(enemy['x'], enemy['y'], 80, (255, 255, 255))
        
        if self.weapon_cooldown > 0:
            self.weapon_cooldown -= 1
        
        # 4. Projectiles
        for proj in self.projectiles[:]:
            proj['x'], proj['y'], proj['z'] = self.rotate_point(proj['x'], proj['y'], proj['z'], world_yaw, world_pitch)
            proj['z'] += proj['vz']
            proj['x'] += proj['vx']
            proj['y'] += proj['vy']
            if abs(proj['z']) > 15000:
                self.projectiles.remove(proj)
                continue
            
            for enemy in self.enemies[:]:
                if abs(proj['x'] - enemy['x']) < 30 and abs(proj['y'] - enemy['y']) < 30 and abs(proj['z'] - enemy['z']) < 30:
                    enemy['health'] -= 10
                    self.projectiles.remove(proj)
                    self.add_particles(enemy['x'], enemy['y'], enemy['z'], (255, 200, 50))
                    
                    if enemy['health'] <= 0:
                        self.score += 100
                        self.add_explosion(enemy['x'], enemy['y'], enemy['z'])
                        if enemy in self.enemies:
                            self.enemies.remove(enemy)
                    break
        
        # 5. Particles
        for p in self.particles[:]:
            p['x'], p['y'], p['z'] = self.rotate_point(p['x'], p['y'], p['z'], world_yaw, world_pitch)
            p['x'] += p['vx']
            p['y'] += p['vy']
            p['z'] += p['vz']
            p['life'] -= 1
            if p['life'] <= 0:
                self.particles.remove(p)
        
        if self.health <= 0:
            self.game_over = True

    def add_explosion(self, x, y, z):
        for _ in range(20):
            self.particles.append({
                'x': x, 'y': y, 'z': z,
                'vx': random.uniform(-20, 20),
                'vy': random.uniform(-20, 20),
                'vz': random.uniform(-20, 20),
                'color': (255, random.randint(100, 200), 0),
                'life': 30
            })

    def add_particles(self, x, y, z, color):
        for _ in range(5):
            self.particles.append({
                'x': x, 'y': y, 'z': z,
                'vx': random.uniform(-10, 10),
                'vy': random.uniform(-10, 10),
                'vz': random.uniform(-10, 10),
                'color': color,
                'life': 15
            })

    def shoot(self):
        if self.weapon_cooldown == 0:
            # Weapons now converge towards the center point
            for offset in [-60, 60]:
                self.projectiles.append({
                    'x': offset, 
                    'y': 40, # Start from the sides/bottom
                    'z': 50,
                    'vx': -offset / 40, # Converge on center
                    'vy': -40 / 40,
                    'vz': 280
                })
            self.weapon_cooldown = self.weapon_delay

    def draw_cockpit(self):
        if self.cockpit_bg:
            self.screen.blit(self.cockpit_bg, (0, 0))
        
        # Color palette based on user image
        text_neon = (150, 255, 100)
        text_warn = (255, 200, 50)
        
        # --- COORDINATE MAPPING FOR OFFICIAL cockpitt.png ---
        # Radar (Rectangular Tactical Display)
        radar_w, radar_h = 190, 130
        radar_cx, radar_cy = 640, 505
        radar_bg_rect = pygame.Rect(radar_cx - radar_w//2, radar_cy - radar_h//2, radar_w, radar_h)
        
        # Radar Base and Grid
        pygame.draw.rect(self.screen, (0, 15, 5), radar_bg_rect, border_radius=10) # Dark base
        pygame.draw.rect(self.screen, (0, 80, 20), radar_bg_rect, 1, border_radius=10) # Border
        
        # Grid lines (X/Y)
        grid_step_x = radar_w // 4
        grid_step_y = radar_h // 4
        for x in range(-2, 3):
            lx = radar_cx + x * grid_step_x
            pygame.draw.line(self.screen, (0, 60, 20), (lx, radar_cy - radar_h//2), (lx, radar_cy + radar_h//2), 1)
        for y in range(-2, 3):
            ly = radar_cy + y * grid_step_y
            pygame.draw.line(self.screen, (0, 60, 20), (radar_cx - radar_w//2, ly), (radar_cx + radar_w//2, ly), 1)
        
        # Radar Dots
        for enemy in self.enemies:
            # Map distance (±3500m) to radar dimensions
            rx = (enemy['x'] / 3500) * (radar_w / 2)
            ry = (enemy['z'] / 3500) * (radar_h / 2)
            dot_x = int(radar_cx + rx)
            dot_y = int(radar_cy - ry)
            
            # Rectangular Clipping
            if radar_bg_rect.collidepoint(dot_x, dot_y):
                color = (255, 50, 50) if enemy == self.locked_enemy else text_neon
                pygame.draw.circle(self.screen, color, (dot_x, dot_y), 3)

        # Left MFD (System Status) - Moved to TOP LEFT
        font = pygame.font.Font(None, 24)
        lx, ly = 20, 20
        self.screen.blit(font.render("SHIELDS", True, text_neon), (lx, ly))
        pygame.draw.rect(self.screen, (0, 120, 40), (lx + 80, ly + 5, self.shield * 1.5, 6))
        self.screen.blit(font.render("HULL", True, text_neon), (lx, ly + 25))
        pygame.draw.rect(self.screen, (200, 50, 0), (lx + 80, ly + 30, self.health * 1.5, 6))
        
        # Right MFD (Target Data) - Moved to TOP RIGHT
        rx, ry = WIDTH - 220, 20
        self.screen.blit(font.render("TARGET ANALYSIS", True, text_neon), (rx, ry))
        if self.locked_enemy:
            locked = self.lock_timer >= self.max_lock_time
            l_color = (255, 0, 0) if locked else text_warn
            self.screen.blit(font.render(f"ID: {self.locked_enemy['type']}", True, l_color), (rx, ry+25))
            self.screen.blit(font.render(f"DST: {int(self.locked_enemy['z'])}m", True, l_color), (rx, ry+45))
            if locked: self.screen.blit(font.render("READY TO FIRE", True, (255, 0, 0)), (rx, ry+80))
        else:
            self.screen.blit(font.render("SCANNING...", True, (0, 80, 20)), (rx, ry+25))

        # Score & Speed
        self.screen.blit(font.render(f"KILLS: {self.score//100}", True, (255, 255, 255)), (WIDTH-150, HEIGHT-30))
        self.screen.blit(font.render(f"KPS: {int(self.speed)}", True, text_neon), (WIDTH//2 - 30, HEIGHT-30))

        # 7. DYNAMIC HANDS & MANCHE (Blitted LAST to be on top)
        if self.hand_base:
            # Physical limit for the yoke/manche rotation (45 degrees max)
            max_tilt = 35 
            tilt_angle = -self.player_yaw * max_tilt
            
            # Subtle Y offset for Pitch (simulating pull/push)
            # Center the hands slightly lower to hide the base edge
            v_offset = self.player_pitch * 50
            scale_factor = 1.0 + (self.player_pitch * 0.04)
            
            # Rotate hands around center
            # Capping rotation strictly
            rotated_hand = pygame.transform.rotozoom(self.hand_base, tilt_angle, scale_factor)
            
            # Draw at fixed base but with offset
            # We shift X a bit to follow the yoke movement
            # Capping horizontal travel to follow the console slot
            rect = rotated_hand.get_rect(center=(WIDTH // 2 + self.player_yaw * 80, HEIGHT // 2 + 400 + v_offset))
            
            self.screen.blit(rotated_hand, rect.topleft)

    def draw_gauge(self, x, y, value, label):
        center_x = x + 30
        center_y = y + 25
        radius = 25
        
        pygame.draw.circle(self.screen, (60, 65, 70), (center_x, center_y), radius, 2)
        
        angle = math.pi + value * math.pi
        end_x = center_x + math.cos(angle) * (radius - 5)
        end_y = center_y + math.sin(angle) * (radius - 5)
        pygame.draw.line(self.screen, (100, 200, 100), (center_x, center_y), (end_x, end_y), 3)
        
        font = pygame.font.Font(None, 16)
        text = font.render(label, True, (150, 150, 150))
        self.screen.blit(text, (x + 15, y + 45))

    def draw_crosshair(self):
        cx, cy = WIDTH // 2, HEIGHT // 2
        
        is_locked = self.lock_timer >= self.max_lock_time
        # 8. HUD Status Bar (on Center console top)
        color = (255, 0, 0) if is_locked else (0, 255, 0)
        
        # Central HUD circles
        pygame.draw.circle(self.screen, color, (cx, cy), 100, 1)
        pygame.draw.circle(self.screen, color, (cx, cy), 10, 1)
        
        # Reticle lines
        pygame.draw.line(self.screen, color, (cx - 120, cy), (cx - 80, cy), 2)
        pygame.draw.line(self.screen, color, (cx + 120, cy), (cx + 80, cy), 2)
        pygame.draw.line(self.screen, color, (cx, cy - 120), (cx, cy - 80), 2)
        pygame.draw.line(self.screen, color, (cx, cy + 120), (cx, cy + 80), 2)

        # Lock bracket around target if locked
        if self.locked_enemy:
            tx, ty, tz = self.transform_point(self.locked_enemy['x'], self.locked_enemy['y'], self.locked_enemy['z'])
            proj = self.project_3d_to_2d(tx, ty, tz)
            if proj:
                sx, sy, scale = proj
                size = max(20, int(150 * scale))
                # Draw bracket
                pygame.draw.rect(self.screen, color, (int(sx - size/2), int(sy - size/2), size, size), 2)
                if is_locked:
                    pygame.draw.line(self.screen, color, (cx, cy), (int(sx), int(sy)), 1)

    def draw(self):
        self.screen.fill(self.space_color)
        
        sorted_objects = []
        
        # 1. Distant Background Stars (Only rotate)
        for star in self.bg_stars:
            tx, ty, tz = self.transform_point(star['x'], star['y'], star['z'])
            proj = self.project_3d_to_2d(tx, ty, tz)
            if proj:
                sorted_objects.append(['bg_star', proj, -5000, star['brightness']]) # Very far
        
        # 2. Space Dust
        for p in self.space_dust:
            tx, ty, tz = self.transform_point(p['x'], p['y'], p['z'])
            proj = self.project_3d_to_2d(tx, ty, tz)
            if proj:
                sorted_objects.append(['dust', proj, -tz, p['brightness']])
        
        # 3. Enemies
        for enemy in self.enemies:
            tx, ty, tz = self.transform_point(enemy['x'], enemy['y'], enemy['z'])
            proj = self.project_3d_to_2d(tx, ty, tz)
            if proj:
                sorted_objects.append(['enemy', proj, -tz, enemy])
        
        # 4. Projectiles
        for proj in self.projectiles:
            tx, ty, tz = self.transform_point(proj['x'], proj['y'], proj['z'])
            proj_2d = self.project_3d_to_2d(tx, ty, tz)
            if proj_2d:
                sorted_objects.append(['projectile', proj_2d, -tz, None])
        
        # 5. Particles
        for p in self.particles:
            tx, ty, tz = self.transform_point(p['x'], p['y'], p['z'])
            proj_2d = self.project_3d_to_2d(tx, ty, tz)
            if proj_2d:
                sorted_objects.append(['particle', proj_2d, -tz, p])
        
        sorted_objects.sort(key=lambda x: x[2])
        
        for item in sorted_objects:
            obj_type = item[0]
            proj = item[1]
            sx, sy, scale = proj
            
            if sx < -100 or sx > WIDTH + 100 or sy < -100 or sy > HEIGHT + 100:
                continue
                
            if obj_type == 'bg_star':
                brightness = item[3]
                color_val = int(220 * brightness) # Brighter
                size = 1 if brightness < 0.8 else 2 # Bigger stars
                pygame.draw.circle(self.screen, (color_val, color_val, color_val), (int(sx), int(sy)), size)

            elif obj_type == 'dust':
                brightness = item[3]
                capped_scale = min(scale, 1.2)
                color_val = int(180 * brightness)
                size = max(1, int(3 * capped_scale))
                
                # Dust Streaks based on speed
                if self.speed > 50:
                    streak_len = min((self.speed - 50) * 0.3 * scale, 60)
                    dx = (sx - WIDTH//2) * 0.01 * streak_len
                    dy = (sy - HEIGHT//2) * 0.01 * streak_len
                    pygame.draw.line(self.screen, (color_val, color_val, color_val), 
                                   (int(sx), int(sy)), (int(sx - dx), int(sy - dy)), size)
                else:
                    pygame.draw.circle(self.screen, (color_val, color_val, color_val), (int(sx), int(sy)), size)
            
            elif obj_type == 'enemy':
                enemy = item[3]
                ship_size = max(10, int(80 * scale))
                
                pygame.draw.polygon(self.screen, (200, 50, 50), [
                    (sx, sy - ship_size//2),
                    (sx + ship_size//2, sy),
                    (sx, sy + ship_size//2),
                    (sx - ship_size//2, sy)
                ])
                
                if enemy['health'] < enemy['max_health']:
                    bar_width = ship_size
                    health_pct = enemy['health'] / enemy['max_health']
                    pygame.draw.rect(self.screen, (100, 0, 0), 
                                   (sx - bar_width//2, sy - ship_size, bar_width, 4))
                    pygame.draw.rect(self.screen, (255, 100, 0),
                                   (sx - bar_width//2, sy - ship_size, bar_width * health_pct, 4))
                
                engine_glow = (math.sin(pygame.time.get_ticks() * 0.01) + 1) / 2
                pygame.draw.circle(self.screen, (255, 150, 50), 
                                 (int(sx), int(sy + ship_size//3)), int(5 * scale * engine_glow))
            
            elif obj_type == 'projectile':
                proj_size = max(2, int(6 * scale))
                pygame.draw.circle(self.screen, (255, 100, 100), (int(sx), int(sy)), proj_size)
            
            elif obj_type == 'particle':
                particle = item[3]
                p_size = max(1, int(3 * scale))
                color_val = particle['color']
                pygame.draw.circle(self.screen, color_val, (int(sx), int(sy)), p_size)
        
        self.draw_crosshair()
        self.draw_cockpit()
        
        if self.game_over:
            font = pygame.font.Font(None, 72)
            text = font.render("GAME OVER", True, (255, 0, 0))
            self.screen.blit(text, (WIDTH//2 - 150, HEIGHT//2 - 30))
            
            font = pygame.font.Font(None, 36)
            text = font.render(f"Final Score: {self.score}", True, (255, 255, 255))
            self.screen.blit(text, (WIDTH//2 - 100, HEIGHT//2 + 30))
            
            text = font.render("Press ESC to quit", True, (150, 150, 150))
            self.screen.blit(text, (WIDTH//2 - 90, HEIGHT//2 + 70))

        pygame.display.flip()

    def run(self):
        while self.running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.running = False
                    elif event.key == pygame.K_SPACE:
                        self.shoot()
                    elif event.key == pygame.K_r and self.game_over:
                        self.__init__()
                        self.game_over = False
            
            self.update()
            self.draw()
            self.clock.tick(60)
        
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    game = Cockpit3DGame()
    game.run()