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
        
        self.enemy_projectiles = [] # Kept for backward compatibility but unused/cleared
        self.enemy_torpedoes = [] # New list for torpedoes
        
        self.shake_intensity = 0
        self.damage_flash = 0
        self.shield_regen_timer = 0
        self.death_fade = 0 # 0 to 255 for death sequence
        self.is_dying = False
        
        self.auto_defense_timer = 0 # Duration of PDC defense
        self.torpedo_warning_timer = 0 # Flashy alert state
        
        self.player_burst_count = 0 # Cycles of dual shots
        self.player_burst_delay = 0 # Delay between cycles in a burst
        
        self.roll = 0
        self.target_roll = 0
        
        self.locked_enemy = None
        self.lock_timer = 0
        self.max_lock_time = 60 # frames to lock

        self.locked_torpedo = None # Current locked torpedo/missile
        self.torpedo_lock_timer = 0
        self.torpedo_lock_max = 45 # Slightly faster lock for PDCs
        self.torpedo_id_counter = 0 # Unique ID for tracking torpedoes
        
        self.thrust = 50
        self.weapon_mode = "GUNS" # Alterna entre "GUNS" e "MISSILES"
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
            
            # Enemy Sprites (Directional - Rocinante)
            self.enemy_sprites = {
                'center': pygame.image.load('assets/rocinante/center.png').convert_alpha()
            }
        except Exception as e:
            print(f"Error loading assets: {e}")
            self.cockpit_bg = None
            self.hand_base = None
            self.enemy_sprites = {}
        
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
                'x': random.uniform(-4000, 4000), # Increased dispersion
                'y': random.uniform(-2500, 2500), # Increased dispersion
                'z': random.uniform(500, 4000),  # Start further away
                'brightness': random.uniform(0.5, 1)
            })

    def project_3d_to_2d(self, x, y, z):
        if z <= 10:
            return None
        
        fov = 400
        scale = fov / z
        
        screen_x = WIDTH // 2 + x * scale
        # Sligthly raised horizon (0.46 instead of 0.5) to clear dashboard
        screen_y = HEIGHT * 0.46 + y * scale
        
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
        # They now have much more dynamic maneuvering
        cruise_speed = self.thrust + random.uniform(-10, 10)
        
        self.enemies.append({
            'x': x, 'y': y, 'z': z,
            'vx': random.uniform(-3, 3),
            'vy': random.uniform(-2, 2),
            'vz': cruise_speed, 
            'health': 100,
            'max_health': 100,
            'id': random.randint(1000, 9999),
            'type': random.choice(['Dralthi', 'Salthi', 'Krant']),
            'maneuver_timer': random.randint(30, 90),
            'target_vx': 0,
            'target_vy': 0,
            'fire_cooldown': random.randint(60, 180),
            'burst_count': 0,
            'roll_angle': 0
        })

    def update(self):
        # Feedback & Core State
        if self.damage_flash > 0: self.damage_flash -= 1
        if self.shake_intensity > 0: self.shake_intensity = max(0, self.shake_intensity - 0.8)
        
        if self.torpedo_warning_timer > 0:
            self.torpedo_warning_timer -= 1
        
        if self.shield_regen_timer > 0:
            self.shield_regen_timer -= 1
        elif self.shield < 100 and not self.is_dying:
            self.shield = min(100, self.shield + 0.25)

        if self.game_over:
            return
            
        keys = pygame.key.get_pressed()
        
        # -- Movement Controls --
        turn_speed = 0.04
        
        # Arrows: Pitch and Yaw
        # Rotation (Yaw/Pitch) with damping and mechanical limits
        target_yaw = 0
        target_pitch = 0
        if keys[pygame.K_LEFT]: target_yaw = 1
        if keys[pygame.K_RIGHT]: target_yaw = -1
        if keys[pygame.K_UP]: target_pitch = -1
        if keys[pygame.K_DOWN]: target_pitch = 1
        
        # A/D: Roll synergy
        if keys[pygame.K_a]:
            self.target_roll = 30
            target_yaw += 0.3
        elif keys[pygame.K_d]:
            self.target_roll = -30
            target_yaw -= 0.3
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

        # -- Torpedo/Missile Locking Logic (For PDC Targeting) --
        potential_torpedo = None
        best_torpedo_dist = 180 # Slightly larger radius for torpedo detection

        for et in self.enemy_torpedoes:
            tx, ty, tz = self.transform_point(et['x'], et['y'], et['z'])
            proj = self.project_3d_to_2d(tx, ty, tz)
            if proj:
                sx, sy, _ = proj
                dist = math.sqrt((sx - cx)**2 + (sy - cy)**2)
                if dist < best_torpedo_dist:
                    potential_torpedo = et
                    best_torpedo_dist = dist

        if potential_torpedo:
            if self.locked_torpedo and self.locked_torpedo['id'] == potential_torpedo.get('id') or \
               (self.locked_torpedo == potential_torpedo):
                self.torpedo_lock_timer = min(self.torpedo_lock_timer + 3, self.torpedo_lock_max)
            else:
                self.locked_torpedo = potential_torpedo
                self.torpedo_lock_timer = 0
        else:
            self.torpedo_lock_timer = max(0, self.torpedo_lock_timer - 2)
            if self.torpedo_lock_timer == 0:
                self.locked_torpedo = None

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
            p['z'] -= self.speed * 0.7 # Reduced speed multiplier (was 1.5)
            if p['z'] < -2000:
                p['z'] = 4000
                p['x'] = random.uniform(-3000, 3000)
                p['y'] = random.uniform(-3000, 3000)

        # 3. Enemies
        for enemy in self.enemies[:]:
            # Decay hit flash
            if enemy.get('hit_flash', 0) > 0:
                enemy['hit_flash'] -= 1

            # --- COMBAT AI: TORPEDO LOOPING LOGIC ---
            # ONLY the Locked Enemy fires torpedoes (ensures visibility)
            in_view = abs(enemy['x']) < 800 and abs(enemy['y']) < 600
            is_locked_target = (enemy == self.locked_enemy)
            
            if is_locked_target and in_view and enemy['z'] > 600 and enemy['z'] < 3500 and not self.is_dying:
                enemy.setdefault('torpedo_timer', random.randint(300, 600))
                enemy['torpedo_timer'] -= 1
                if enemy['torpedo_timer'] <= 0:
                    # Fire Torpedo! Launching FORWARD (away from player)
                    self.torpedo_id_counter += 1
                    self.enemy_torpedoes.append({
                        'x': enemy['x'], 'y': enemy['y'], 'z': enemy['z'],
                        'vx': enemy['vx'] + random.uniform(-10, 10),
                        'vy': enemy['vy'] + 30, # Drops more visibly
                        'vz': enemy['vz'] + 180, # HEAVY FORWARD THRUST (Increased from 100)
                        'state': 'LAUNCH', # LAUNCH -> TURN -> HOME
                        'timer': random.randint(90, 140), # LONGER LAUNCH (Increased from 70)
                        'life': 800,
                        'hp': 1,
                        'id': self.torpedo_id_counter
                    })
                    enemy['torpedo_timer'] = random.randint(1200, 1800) # Longer cooldown for duel feel
                    self.torpedo_warning_timer = 180 



            # Save prior state for relative visual tracking
            enemy['last_x'] = enemy['x']
            enemy['last_y'] = enemy['y']
            
            # Rotate position around ship (Persistent steering)
            enemy['x'], enemy['y'], enemy['z'] = self.rotate_point(enemy['x'], enemy['y'], enemy['z'], world_yaw, world_pitch)
            
            # Physics: Relative Speed & Collision Avoidance
            # If the player is getting too close, the AI panics and maneuvers away
            evasion_margin = 700
            if enemy['z'] < evasion_margin:
                # 1. Match or exceed player speed to prevent being "run over"
                enemy['vz'] = max(enemy['vz'], self.speed + 15)
                
                # 2. If the player is directly behind, force a hard lateral break
                if abs(enemy['x']) < 300 and abs(enemy['y']) < 250:
                    if abs(enemy['vx']) < 5: # Only if not already in a heavy maneuver
                        enemy['target_vx'] = 25 if enemy['x'] > 0 else -25
                        enemy['target_vy'] = 20 if enemy['y'] > 0 else -20
                        enemy['maneuver_timer'] = 60 # Stay in evasion mode
            
            # Step 1: Store current relative position for next frame comparison
            enemy['last_ty'] = enemy.get('current_ty', 0)
            tx, ty, tz = self.transform_point(enemy['x'], enemy['y'], enemy['z'])
            enemy['current_ty'] = ty
            
            enemy['z'] += (enemy['vz'] - self.speed)
            
            # AI Maneuvering (Evasive Bursts)
            enemy['maneuver_timer'] -= 1
            
            is_being_locked = (self.locked_enemy == enemy and self.lock_timer > 40)
            
            if enemy['maneuver_timer'] <= 0 or (is_being_locked and random.random() < 0.1):
                burst = random.uniform(8, 16)
                
                enemy['target_vx'] = 0
                enemy['target_vy'] = 0
                
                # Limit vertical maneuvers to targets that are far away
                if enemy['z'] > 1200 and random.random() < 0.15:
                    # Occasional quick vertical escape when far
                    direction = random.choice(['up', 'down'])
                    burst_v = random.uniform(18, 28) # Much faster to vanish quickly
                    
                    if direction == 'up': enemy['target_vy'] = -burst_v
                    elif direction == 'down': enemy['target_vy'] = burst_v
                    
                    enemy['maneuver_timer'] = random.randint(100, 200) # Long time before maneuvering again
                else:
                    # Close range or standard maneuvers (horizontal only)
                    direction = random.choice(['left', 'right', 'center', 'center', 'center'])
                    
                    if direction == 'left': enemy['target_vx'] = -burst
                    elif direction == 'right': enemy['target_vx'] = burst
                    
                    # Keep them somewhat constrained to the combat area horizontally
                    if abs(enemy['x']) > 1500: enemy['target_vx'] = -burst if enemy['x'] > 0 else burst
                    # Gently bring them back to center vertically if they drifted
                    if abs(enemy['y']) > 800: enemy['target_vy'] = -abs(burst/2) if enemy['y'] > 0 else abs(burst/2)
                    
                    # Horizontal maneuvers are frequent and quick
                    enemy['maneuver_timer'] = random.randint(30, 80)
            
            # Collision avoidance check (Overtaking)
            if enemy['z'] < 50:
                if enemy == self.locked_enemy: self.locked_enemy = None
                self.enemies.remove(enemy)
                continue
            
            # --- MISSILE EVASION LOGIC ---
            # Check if a missile is tracking THIS enemy
            being_tracked = False
            for p in self.projectiles:
                if p.get('type') == 'missile' and p.get('target') == enemy:
                    being_tracked = True
                    break

            if being_tracked:
                # 10% CHANCE TO DODGE - Successful evasion!
                if random.random() < 0.10:
                    # Find the missile tracking this enemy and remove its target
                    for p in self.projectiles:
                        if p.get('type') == 'missile' and p.get('target') == enemy:
                            p['target'] = None  # Missile loses lock!
                            break
                    # Dramatic evasion maneuver
                    enemy['target_vx'] = random.uniform(-60, 60)
                    enemy['target_vy'] = random.uniform(-50, 50)
                    enemy['vz'] += 30
                    enemy['maneuver_timer'] = 45
                elif random.random() < 0.3:
                    # Panic behavior (90% of the time)
                    enemy['target_vx'] = random.uniform(-35, 35)
                    enemy['target_vy'] = random.uniform(-30, 30)
                    enemy['vz'] += 2
                    enemy['maneuver_timer'] = 20
            
            # Smoothly interpolate towards the target velocity
            lerp_speed = 0.05 if not is_being_locked else 0.15
            enemy['vx'] += (enemy['target_vx'] - enemy['vx']) * lerp_speed
            enemy['vy'] += (enemy['target_vy'] - enemy['vy']) * lerp_speed
            
            enemy['x'] += enemy['vx']
            enemy['y'] += enemy['vy']

            # Distance logic
            if enemy['z'] > 6000: # Escaped too far
                if enemy == self.locked_enemy: self.locked_enemy = None
                self.enemies.remove(enemy)
            elif enemy['z'] < 50: # Overtaken
                if enemy == self.locked_enemy: self.locked_enemy = None
                self.enemies.remove(enemy)
        
        if self.weapon_cooldown > 0:
            self.weapon_cooldown -= 1
        
        # 4. Projectiles
        for proj in self.projectiles[:]:
            proj['x'], proj['y'], proj['z'] = self.rotate_point(proj['x'], proj['y'], proj['z'], world_yaw, world_pitch)
            
            # Homing/Tracking Logic for Missiles
            if proj.get('target') and proj['target'] in self.enemies:
                target = proj['target']
                tx, ty, tz = target['x'], target['y'], target['z']
                
                # Direction vector to target
                dx = tx - proj['x']
                dy = ty - proj['y']
                dz = tz - proj['z']
                dist = max(1, math.sqrt(dx**2 + dy**2 + dz**2))
                
                # Current Speed
                current_speed = math.sqrt(proj['vx']**2 + proj['vy']**2 + proj['vz']**2)
                
                # Steering strength (how fast it turns)
                # Missiles turn faster as they get closer to simulate agility
                steer_factor = 0.25 
                
                # Update velocities to point towards target while maintaining speed
                proj['vx'] += (dx / dist * current_speed - proj['vx']) * steer_factor
                proj['vy'] += (dy / dist * current_speed - proj['vy']) * steer_factor
                proj['vz'] += (dz / dist * current_speed - proj['vz']) * steer_factor

            proj['z'] += proj['vz']
            proj['x'] += proj['vx']
            proj['y'] += proj['vy']

            # DOOM STYLE MISSILE EXHAUST: Continuous flame trail while flying
            if proj.get('type') == 'missile':
                for _ in range(3):
                    if random.random() < 0.5:
                        self.particles.append({
                            'x': proj['x'], 'y': proj['y'], 'z': proj['z'],
                            'vx': random.uniform(-10, 10),
                            'vy': random.uniform(-10, 10),
                            'vz': -30,
                            'color': (255, 180, 50),
                            'life': random.randint(10, 20),
                            'size': random.randint(10, 18),
                            'type': 'fire'
                        })
                for _ in range(2):
                    if random.random() < 0.4:
                        self.particles.append({
                            'x': proj['x'], 'y': proj['y'], 'z': proj['z'],
                            'vx': random.uniform(-20, 20),
                            'vy': random.uniform(-20, 20),
                            'vz': -40,
                            'color': (255, 255, 200),
                            'life': random.randint(5, 12),
                            'size': 5,
                            'type': 'spark'
                        })

            if abs(proj['z']) > 15000 or proj['z'] < -500: # Remove if behind or too far
                self.projectiles.remove(proj)
                continue
            
            for enemy in self.enemies[:]:
                # ADAPTIVE HITBOX: Much larger hitbox at close range to prevent "passing through"
                # If z is 100, radius is much larger than if z is 3000
                z_dist = max(1, abs(enemy['z']))
                base_radius = 80 if proj.get('type') == 'missile' else 65 # Significantly increased

                # Near proximity multiplier - more aggressive
                proximity_multiplier = 1.5 + max(0, (1500 - z_dist) / 800)
                collision_radius = base_radius * proximity_multiplier

                # SWEPT VOLUME: Check both current position AND previous position for collision
                prev_x = proj['x'] - proj['vx']
                prev_y = proj['y'] - proj['vy']
                prev_z = proj['z'] - proj['vz']

                # Check if projectile passed through enemy (swept collision)
                hit_x = abs(proj['x'] - enemy['x']) < collision_radius or abs(prev_x - enemy['x']) < collision_radius
                hit_y = abs(proj['y'] - enemy['y']) < collision_radius or abs(prev_y - enemy['y']) < collision_radius
                hit_z = abs(proj['z'] - enemy['z']) < 400 or abs(prev_z - enemy['z']) < 400  # Much larger Z window

                if hit_x and hit_y and hit_z:
                    
                    # Damage Logic: Cannon Burst vs Torpedo/Ship
                    # Increased damage per user request (Was 12, now 25)
                    damage = 100 if proj.get('type') == 'missile' else 25
                    enemy['health'] -= damage
                    enemy['hit_flash'] = 6 # Set flash for 6 frames

                    
                    if proj in self.projectiles:
                        self.projectiles.remove(proj)
                    
                    self.add_particles(enemy['x'], enemy['y'], enemy['z'], (255, 200, 50))
                    
                    if enemy['health'] <= 0:
                        self.score += 100
                        self.add_explosion(enemy['x'], enemy['y'], enemy['z'])
                        if enemy in self.enemies:
                            self.enemies.remove(enemy)
                    break
        
        # 4.5 Enemy Projectiles - CLEARED (No longer used as only player has PDCs)
        self.enemy_projectiles = []
                
        # 4.6 Enemy Torpedoes Update (Loop Physics)
        for et in self.enemy_torpedoes[:]:
            et['x'], et['y'], et['z'] = self.rotate_point(et['x'], et['y'], et['z'], world_yaw, world_pitch)
            
            if et['state'] == 'LAUNCH':
                et['timer'] -= 1
                if et['timer'] <= 0:
                    et['state'] = 'TURN'
                    et['timer'] = 60 # Frames to complete the turn
            
            elif et['state'] == 'TURN':
                # Apply a more gradual radial force for a WIDER turn
                et['vz'] -= 4.0 # Less aggressive brake for wider arc
                et['vx'] += 1.5 if et['x'] < 0 else -1.5
                et['timer'] -= 1
                if et['timer'] <= 0 or et['vz'] < -20:
                    et['state'] = 'HOME'
            
            elif et['state'] == 'HOME':
                # Homing Logic (Reversed and charging)
                tx, ty, tz = -et['x'], -et['y'], -et['z']
                dist = max(1, math.sqrt(tx**2 + ty**2 + tz**2))
                target_speed = 140 # High speed chase
                et['vx'] += (tx/dist * target_speed - et['vx']) * 0.06
                et['vy'] += (ty/dist * target_speed - et['vy']) * 0.06
                et['vz'] += (tz/dist * target_speed - et['vz']) * 0.06
            
            et['x'] += et['vx']
            et['y'] += et['vy']
            et['z'] += et['vz']
            et['life'] -= 1
            
            # Blue Epstein Trail (Visible during all phases) - INCREASED DENSITY
            for _ in range(3):
                if random.random() < 0.7:
                    self.particles.append({
                        'x': et['x'], 'y': et['y'], 'z': et['z'],
                        'vx': random.uniform(-5, 5), 'vy': random.uniform(-5, 5), 'vz': 30,
                        'color': (60, 160, 255), 'life': random.randint(30, 60), 'size': 12, 'type': 'fire'
                    })


            # Check if hit by player projectiles
            for p in self.projectiles:
                if abs(p['x'] - et['x']) < 80 and abs(p['y'] - et['y']) < 80 and abs(p['z'] - et['z']) < 150:
                    self.add_explosion(et['x'], et['y'], et['z'])
                    if et in self.enemy_torpedoes: self.enemy_torpedoes.remove(et)
                    if p in self.projectiles: self.projectiles.remove(p)
                    break
            
            if et['z'] < 50:
                self.take_damage(80) # Very Deadly Torpedo damage (Increased from 65)
                self.add_explosion(0, 0, 50)
        
        # 4.7 Auto-Defense (REMOVED - MOVED TO 4.9 FOR TRACKING)

        # 4.8 Player Burst Processing (Main Cannon - NASAL/HEAVY)
        if self.player_burst_count > 0:
            if self.player_burst_delay <= 0:
                # Fire Dual Cannon from NASAL position (y = 40)
                # Color: Red/Orange (HOT ammo)
                for offset in [-60, 60]:
                    self.projectiles.append({
                        'x': offset, 'y': 40, 'z': 60,
                        'vx': -offset / 50, 'vy': -40 / 50, 'vz': 350,
                        'type': 'cannon', # Special type for visual
                        'color': (255, 100, 50),
                        'size': 3,
                        'life': 60
                    })
                self.player_burst_count -= 1
                self.player_burst_delay = 3 
            else:
                self.player_burst_delay -= 1

        # 4.9 Automatic PDC Tracking (TOP/DEFENSIVE)
        if self.auto_defense_timer > 0:
            self.auto_defense_timer -= 1
            # Automatic fire from TOP (y = -100)
            # Targets: Torpedoes (priority) OR Locked enemy if within 1200m
            target_pos = None
            if self.enemy_torpedoes:
                target_pos = (self.enemy_torpedoes[0]['x'], self.enemy_torpedoes[0]['y'], self.enemy_torpedoes[0]['z'])
            elif self.locked_enemy and self.locked_enemy['z'] < 1200:
                target_pos = (self.locked_enemy['x'], self.locked_enemy['y'], self.locked_enemy['z'])
            
            if target_pos and random.random() < 0.5:
                # Fire from TOP mount
                ox, oy = 0, -100
                dist = math.sqrt(target_pos[0]**2 + (target_pos[1]-oy)**2 + (target_pos[2]-50)**2) / 15
                self.projectiles.append({
                    'x': ox, 'y': oy, 'z': 50,
                    'vx': (target_pos[0] - ox) / dist,
                    'vy': (target_pos[1] - oy) / dist,
                    'vz': (target_pos[2] - 50) / dist,
                    'type': 'pdc',
                    'color': (200, 240, 255),
                    'size': 1,
                    'life': 15 # Much shorter life - disappears faster
                })

        
        # 5. Particles
        for p in self.particles[:]:
            p['x'], p['y'], p['z'] = self.rotate_point(p['x'], p['y'], p['z'], world_yaw, world_pitch)
            
            # Physics: Inertia and Friction
            fric = p.get('friction', 1.0)
            p['vx'] *= fric
            p['vy'] *= fric
            p['vz'] *= fric
            
            p['x'] += p['vx']
            p['y'] += p['vy']
            p['z'] += p['vz']
            
            p['life'] -= 1
            
            # DOOM-STYLE GROWTH: Expand quickly then stabilize/shrink
            if p.get('type') == 'fire':
                if p['life'] > p.get('max_life', 60) * 0.8:
                    p['size'] += 1.5 # Rapid expansion phase
                else:
                    p['size'] = max(1, p['size'] - 0.2) # Gradual dissipation
                
                # Color Transition (Fire to Smoke)
                initial_life = p.get('max_life', 120.0)
                life_pct = p['life'] / initial_life
                
                if life_pct > 0.8: # White Hot
                    p['color'] = (255, 255, 220)
                elif life_pct > 0.4: # Intense Orange/Red
                    p['color'] = (255, 120, 30)
                elif life_pct > 0.1: # Dimming Red
                    p['color'] = (150, 40, 20)
                else: # Fading Smoke
                    gray = int(80 * life_pct * 10)
                    p['color'] = (gray, gray, gray)
                
                # Size dynamic
                if p['life'] > 50: p['size'] += 1 # Expanding
                else: p['size'] = max(1, p['size'] - 0.4) # Shrinking
            
            if p['life'] <= 0:
                self.particles.remove(p)
        
        if self.health <= 0 and not self.is_dying:
            self.is_dying = True
            # Immediate massive explosion in front of cockpit
            for offset in [(-100, 0, 100), (100, 50, 120), (0, -80, 80)]:
                self.add_explosion(offset[0], offset[1], offset[2])
            self.shake_intensity = 40
            
        if self.is_dying:
            self.death_fade = min(255, self.death_fade + 2)
            if self.death_fade >= 255:
                self.game_over = True

    def get_closest_torpedo(self):
        if not self.enemy_torpedoes: return None
        return min(self.enemy_torpedoes, key=lambda et: et['z'])
        
    def take_damage(self, amount):
        if self.is_dying: return
        
        # Shield absorbs first
        if self.shield > 0:
            self.shield -= amount
            if self.shield < 0:
                excess = abs(self.shield)
                self.health -= excess
                self.shield = 0
        else:
            self.health -= amount
            
        self.damage_flash = 6
        self.shake_intensity = 12
        self.shield_regen_timer = 180 # 3 seconds
    def add_explosion(self, x, y, z):
        # 1. THE FLASH: Quick white/yellow burst - DOOM STYLE HUGE EXPLOSION
        for _ in range(30):
            self.particles.append({
                'x': x, 'y': y, 'z': z,
                'vx': random.uniform(-80, 80),
                'vy': random.uniform(-80, 80),
                'vz': random.uniform(-80, 80),
                'color': (255, 255, 220),
                'life': 10,
                'size': 40,
                'type': 'flash'
            })
            
        # 2. THE FIREBALL: Expanding and fading embers - DOOM STYLE
        for _ in range(120):
            l = random.randint(80, 150)
            # SPHERICAL explosion - separate velocities in each direction
            vx = random.uniform(-50, 50)
            vy = random.uniform(-50, 50)
            vz = random.uniform(-50, 50)
            self.particles.append({
                'x': x, 'y': y, 'z': z,
                'vx': vx,
                'vy': vy,
                'vz': vz,
                'color': (255, 220, 50),
                'life': l,
                'max_life': l,
                'size': random.randint(20, 50),
                'friction': 0.92,
                'type': 'fire'
            })
            
        # 3. SPARKS: Small fast specks - DOOM STYLE INTENSE
        for _ in range(100):
            self.particles.append({
                'x': x, 'y': y, 'z': z,
                'vx': random.uniform(-100, 100),
                'vy': random.uniform(-100, 100),
                'vz': random.uniform(-100, 100),
                'color': (255, 255, 200),
                'life': random.randint(15, 35),
                'size': 5,
                'type': 'spark'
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
            if self.weapon_mode == "GUNS":
                # Trigger Super-Cannon Burst (5 cycles of dual shots = 10 bullets)
                self.player_burst_count = 5
                self.player_burst_delay = 0
                self.weapon_cooldown = 40 # Re-use cooldown between bursts
            else:

                # Missile - Slower but tracks if locked, single fire
                is_locked = (self.locked_enemy and self.lock_timer >= self.max_lock_time)
                self.projectiles.append({
                    'x': 0,
                    'y': 80,
                    'z': 20,
                    'vx': 0,
                    'vy': 5,
                    'vz': 120,
                    'target': self.locked_enemy if is_locked else None,
                    'type': 'missile'
                })
                # DOOM STYLE MISSILE EXHAUST: Massive flame trail on launch
                for _ in range(20):
                    self.particles.append({
                        'x': 0, 'y': 80, 'z': 15,
                        'vx': random.uniform(-15, 15),
                        'vy': random.uniform(-15, 15),
                        'vz': -40,
                        'color': (255, 180, 50),
                        'life': random.randint(15, 30),
                        'size': random.randint(15, 25),
                        'type': 'fire'
                    })
                for _ in range(15):
                    self.particles.append({
                        'x': 0, 'y': 80, 'z': 15,
                        'vx': random.uniform(-30, 30),
                        'vy': random.uniform(-30, 30),
                        'vz': -50,
                        'color': (255, 255, 200),
                        'life': random.randint(8, 15),
                        'size': 8,
                        'type': 'spark'
                    })
                # High recoil/smoke effect simulation via cooldown
                self.weapon_cooldown = self.weapon_delay * 10 

    def draw_cockpit_with_shake(self, sx, sy):
        if self.cockpit_bg:
            self.screen.blit(self.cockpit_bg, (sx, sy))
        
        # Color palette based on user image
        text_neon = (150, 255, 100)
        text_warn = (255, 200, 50)
        
        # --- COORDINATE MAPPING FOR OFFICIAL cockpitt.png ---
        # Radar (Rectangular Tactical Display)
        radar_w, radar_h = 190, 130
        radar_cx, radar_cy = 640 + sx, 505 + sy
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
        
        # Radar Dots (Enemies)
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

        # Radar Dots (Torpedoes)
        for et in self.enemy_torpedoes:
            rx = (et['x'] / 3500) * (radar_w / 2)
            ry = (et['z'] / 3500) * (radar_h / 2)
            dot_x = int(radar_cx + rx)
            dot_y = int(radar_cy - ry)
            if radar_bg_rect.collidepoint(dot_x, dot_y):
                pygame.draw.rect(self.screen, (100, 220, 255), (dot_x-3, dot_y-3, 6, 6))

        # --- TACTICAL ALERTS ---
        if self.torpedo_warning_timer > 0:
            # Flashing Alert in center of screen
            if (pygame.time.get_ticks() // 200) % 2 == 0:
                alert_font = pygame.font.Font(None, 48)
                alert_text = alert_font.render("TORPEDO ALERT - PRESS [ENTER] TO DEFEND", True, (255, 50, 0))
                self.screen.blit(alert_text, (WIDTH//2 - 380, HEIGHT*0.35))
                pygame.draw.rect(self.screen, (255, 50, 0), (WIDTH//2 - 400, HEIGHT*0.33, 800, 60), 2)

        # Left MFD (System Status) - Moved to TOP LEFT
        font = pygame.font.Font(None, 24)
        lx, ly = 20 + sx, 20 + sy
        self.screen.blit(font.render("SHIELDS", True, text_neon), (lx, ly))
        pygame.draw.rect(self.screen, (0, 120, 40), (lx + 80, ly + 5, self.shield * 1.5, 6))
        self.screen.blit(font.render("HULL", True, text_neon), (lx, ly + 25))
        pygame.draw.rect(self.screen, (200, 50, 0), (lx + 80, ly + 30, self.health * 1.5, 6))
        
        # Right MFD (Target Data) - Moved to TOP RIGHT
        rx, ry = WIDTH - 220 + sx, 20 + sy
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
        self.screen.blit(font.render(f"KILLS: {self.score//100}", True, (255, 255, 255)), (WIDTH-150 + sx, HEIGHT-30 + sy))
        self.screen.blit(font.render(f"KPS: {int(self.speed)}", True, text_neon), (WIDTH//2 - 30 + sx, HEIGHT-25 + sy))
        
        # Weapon Mode Indicator (Bottom Center) - More visible
        if self.weapon_mode == "MISSILES":
            w_label = "TORPEDO"
            w_color = (255, 80, 80)  # Red for torpedo
        else:
            w_label = "CANNON"
            w_color = (100, 255, 150)  # Green for cannon

        # Draw weapon label with background box
        font_lg = pygame.font.Font(None, 36)
        text = font_lg.render(w_label, True, w_color)
        # Draw background box
        box_w, box_h = text.get_width() + 20, text.get_height() + 10
        pygame.draw.rect(self.screen, (0, 0, 0), (WIDTH//2 - box_w//2, HEIGHT - 55 + sy, box_w, box_h))
        pygame.draw.rect(self.screen, w_color, (WIDTH//2 - box_w//2, HEIGHT - 55 + sy, box_w, box_h), 2)
        self.screen.blit(text, (WIDTH//2 - text.get_width()//2, HEIGHT - 52 + sy))

        # 7. DYNAMIC HANDS & MANCHE (Blitted LAST to be on top)
        if self.hand_base:
            # Physical limit for the yoke/manche rotation (45 degrees max)
            max_tilt = 35 
            tilt_angle = self.player_yaw * max_tilt
            
            # Subtle Y offset for Pitch (simulating pull/push)
            # Center the hands slightly lower to hide the base edge
            v_offset = -self.player_pitch * 50
            scale_factor = 1.0 - (self.player_pitch * 0.04)
            
            # Rotate hands around center
            # Capping rotation strictly
            rotated_hand = pygame.transform.rotozoom(self.hand_base, tilt_angle, scale_factor)
            
            # Draw at fixed base but with offset
            # We shift X a bit to follow the yoke movement
            # Capping horizontal travel to follow the console slot
            rect = rotated_hand.get_rect(center=(WIDTH // 2 - self.player_yaw * 80 + sx, HEIGHT // 2 + 400 + v_offset + sy))
            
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
        # Base center
        cx, cy = WIDTH // 2, HEIGHT // 2

        is_locked = (self.locked_enemy and self.lock_timer >= self.max_lock_time)

        # SMART RETICLE: If in missile mode and locked, the reticle "glues" to the target
        if self.weapon_mode == "MISSILES" and is_locked:
            tx, ty, tz = self.transform_point(self.locked_enemy['x'], self.locked_enemy['y'], self.locked_enemy['z'])
            proj = self.project_3d_to_2d(tx, ty, tz)
            if proj:
                # Smoothly interpolate reticle position (or jump to it)
                target_sx, target_sy, _ = proj
                cx, cy = target_sx, target_sy

        color = (255, 0, 0) if is_locked else (0, 255, 0)

        # Central HUD circles (Fixed or Dynamic depending on cx, cy)
        pygame.draw.circle(self.screen, color, (int(cx), int(cy)), 100, 1)
        pygame.draw.circle(self.screen, color, (int(cx), int(cy)), 10, 1)

        # Reticle lines
        pygame.draw.line(self.screen, color, (int(cx - 120), int(cy)), (int(cx - 80), int(cy)), 2)
        pygame.draw.line(self.screen, color, (int(cx + 120), int(cy)), (int(cx + 80), int(cy)), 2)
        pygame.draw.line(self.screen, color, (int(cx), int(cy - 120)), (int(cx), int(cy - 80)), 2)
        pygame.draw.line(self.screen, color, (int(cx), int(cy + 120)), (int(cx + 80), int(cy)), 2)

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

        # SMART PDC RETICLE: Always show targeting bracket on locked torpedo
        if self.locked_torpedo:
            is_torpedo_locked = self.torpedo_lock_timer >= self.torpedo_lock_max
            tx, ty, tz = self.transform_point(self.locked_torpedo['x'], self.locked_torpedo['y'], self.locked_torpedo['z'])
            proj = self.project_3d_to_2d(tx, ty, tz)
            if proj:
                sx, sy, scale = proj
                t_color = (255, 50, 50) if is_torpedo_locked else (255, 150, 0)
                t_size = max(30, int(180 * scale))

                # PDC Lock bracket
                pygame.draw.rect(self.screen, t_color, (int(sx - t_size/2), int(sy - t_size/2), t_size, t_size), 3)

                # Draw targeting lines to torpedo
                pygame.draw.line(self.screen, t_color, (cx, cy), (int(sx), int(sy)), 2)

                # PDC Target Text
                font = pygame.font.Font(None, 28)
                if is_torpedo_locked:
                    label = font.render("PDC LOCK - PRESS ENTER", True, (255, 50, 50))
                else:
                    label = font.render("PDC ACQUIRING...", True, (255, 150, 0))
                self.screen.blit(label, (int(sx + t_size//2 + 5), int(sy - t_size//2)))

                                # Distance indicator
                dist = int(self.locked_torpedo['z'])
                dist_label = font.render(f"DST: {dist}m", True, t_color)
                self.screen.blit(dist_label, (int(sx + t_size//2 + 5), int(sy - t_size//2 + 20)))

    def draw(self):
        # Calculate screen shake for impact effect
        shake_x = 0
        shake_y = 0
        if self.shake_intensity > 0:
            shake_x = random.uniform(-self.shake_intensity, self.shake_intensity)
            shake_y = random.uniform(-self.shake_intensity, self.shake_intensity)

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
                sorted_objects.append(['projectile', proj_2d, -tz, proj])
        
        # 4.5 Enemy Projectiles (PDCs)
        for ep in self.enemy_projectiles:
            tx, ty, tz = self.transform_point(ep['x'], ep['y'], ep['z'])
            proj_2d = self.project_3d_to_2d(tx, ty, tz)
            if proj_2d:
                sorted_objects.append(['enemy_pdc', proj_2d, -tz, ep])
        
        # 4.6 Enemy Torpedoes
        for et in self.enemy_torpedoes:
            tx, ty, tz = self.transform_point(et['x'], et['y'], et['z'])
            proj_2d = self.project_3d_to_2d(tx, ty, tz)
            if proj_2d:
                sorted_objects.append(['enemy_torpedo', proj_2d, -tz, et])

        # 5. Particles - ADD TO RENDER LIST
        for particle in self.particles:
            tx, ty, tz = self.transform_point(particle['x'], particle['y'], particle['z'])
            proj = self.project_3d_to_2d(tx, ty, tz)
            if proj:
                sorted_objects.append(['particle', proj, -tz, particle])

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
                # Sprite Selection Logic (Based on Relative Screen Drift)
                sprite = self.enemy_sprites.get('center', self.enemy_sprites['center'])
                
                # Dynamic Scaling (Balanced)
                s_width = int(sprite.get_width() * scale * 0.45)
                s_height = int(sprite.get_height() * scale * 0.45)
                
                if s_width > 0 and s_height > 0:
                    scaled_sprite = pygame.transform.scale(sprite, (s_width, s_height))
                    
                    # Hit Flash Overlay (Stunning Silhoutte)
                    if enemy.get('hit_flash', 0) > 0:
                        # Draw a brighter, more obvious flash
                        flash_surf = scaled_sprite.copy()
                        flash_surf.fill((255, 255, 255, 200), special_flags=pygame.BLEND_RGBA_ADD)
                        self.screen.blit(flash_surf, (sx - s_width // 2, sy - s_height // 2))
                    else:
                        self.screen.blit(scaled_sprite, (sx - s_width // 2, sy - s_height // 2))
                
                # Health Bar - ALWAYS show when enemy is on screen
                health_pct = enemy['health'] / enemy['max_health']
                # Red background, green health
                pygame.draw.rect(self.screen, (100, 0, 0), (sx - 20, sy + s_height//2 + 5, 40, 4))
                pygame.draw.rect(self.screen, (0, 180, 50), (sx - 20, sy + s_height//2 + 5, int(40 * health_pct), 4))
            
            elif obj_type == 'projectile':
                proj = item[3]
                if proj and proj.get('type') == 'missile':
                    # DOOM STYLE MISSILE: Glowing intense trail
                    proj_size = max(8, int(18 * scale))
                    # Outer glow
                    pygame.draw.circle(self.screen, (0, 100, 200), (int(sx), int(sy)), proj_size + 4)
                    # Main body
                    pygame.draw.circle(self.screen, (0, 180, 255), (int(sx), int(sy)), proj_size)
                    # Inner core
                    pygame.draw.circle(self.screen, (200, 255, 255), (int(sx), int(sy)), proj_size // 2)
                    # White hot center
                    pygame.draw.circle(self.screen, (255, 255, 255), (int(sx), int(sy)), max(2, proj_size // 4))
                elif proj:
                    # Dynamic Player Projectiles (Cannon vs PDC)
                    proj_color = proj.get('color', (255, 100, 100))
                    base_size = proj.get('size', 2)
                    proj_size = max(base_size, int(6 * scale * (base_size/2)))
                    
                    # Core effect for cannon shots
                    if proj.get('type') == 'cannon':
                        pygame.draw.circle(self.screen, proj_color, (int(sx), int(sy)), proj_size)
                        pygame.draw.circle(self.screen, (255, 255, 200), (int(sx), int(sy)), proj_size // 2)
                    else:
                        # Thinner tracers for PDCs
                        pygame.draw.circle(self.screen, proj_color, (int(sx), int(sy)), proj_size)
            
            elif obj_type == 'particle':
                particle = item[3]
                # Dynamic Particle Scaling
                p_size = max(2, int(particle.get('size', 2) * scale))
                p_type = particle.get('type', 'fire')
                color_val = particle['color']

                # Draw based on type
                if p_type == 'fire':
                    # Fire with glow - draw multiple layers
                    pygame.draw.circle(self.screen, color_val, (int(sx), int(sy)), p_size)
                    if p_size > 4:
                        pygame.draw.circle(self.screen, (255, 200, 100), (int(sx), int(sy)), int(p_size * 0.7))
                        pygame.draw.circle(self.screen, (255, 255, 200), (int(sx), int(sy)), int(p_size * 0.4))
                elif p_type == 'flash':
                    # Bright flash - draw very bright
                    pygame.draw.circle(self.screen, (255, 255, 255), (int(sx), int(sy)), p_size)
                    pygame.draw.circle(self.screen, (255, 255, 200), (int(sx), int(sy)), int(p_size * 0.6))
                elif p_type == 'spark':
                    # Spark - bright white/yellow
                    pygame.draw.circle(self.screen, (255, 255, 180), (int(sx), int(sy)), max(2, p_size // 2))
                else:
                    # Default
                    pygame.draw.circle(self.screen, color_val, (int(sx), int(sy)), p_size)

            elif obj_type == 'enemy_pdc':
                # PDC Tracers: Thin line logic with longer trails for "show"
                ep = item[3]
                tail_len = 1.3 # Increased for cinematic look
                btx, bty, btz = ep['x'] - ep['vx']*tail_len, ep['y'] - ep['vy']*tail_len, ep['z'] - ep['vz']*tail_len
                bproj = self.project_3d_to_2d(btx, bty, btz)
                if bproj:
                    bsx, bsy, _ = bproj
                    pygame.draw.line(self.screen, (200, 240, 255), (int(sx), int(sy)), (int(bsx), int(bsy)), 2)

            elif obj_type == 'enemy_torpedo':
                # GIGANTIC torpedo with intense glowing tail
                et = item[3]
                t_size = max(8, int(18 * scale)) # Significantly larger
                
                # --- HUD SMART LOCK: Blue Reticle if defense is active ---
                if self.auto_defense_timer > 0 and et == self.get_closest_torpedo():
                    rect_size = t_size + 15
                    pygame.draw.rect(self.screen, (0, 150, 255), (int(sx - rect_size//2), int(sy - rect_size//2), rect_size, rect_size), 2)
                    # HUD Text
                    font = pygame.font.Font(None, 24)
                    label = font.render("SMART LOCK", True, (0, 180, 255))
                    self.screen.blit(label, (int(sx + rect_size//2 + 5), int(sy - rect_size//2)))

                # Draw outer glow
                pygame.draw.circle(self.screen, (0, 100, 255), (int(sx), int(sy)), t_size + 4)
                pygame.draw.circle(self.screen, (100, 180, 255), (int(sx), int(sy)), t_size)
                pygame.draw.circle(self.screen, (255, 255, 255), (int(sx), int(sy)), t_size // 2)

        
        self.draw_crosshair()
        self.draw_cockpit_with_shake(shake_x, shake_y)
        
        # 1. Damage Flash Overlay
        if self.damage_flash > 0:
            flash = pygame.Surface((WIDTH, HEIGHT))
            flash.fill((200, 0, 0))
            flash.set_alpha(100)
            self.screen.blit(flash, (0, 0))
            
        # 2. Death Fade Overlay
        if self.death_fade > 0:
            fade = pygame.Surface((WIDTH, HEIGHT))
            fade.fill((0, 0, 0))
            fade.set_alpha(self.death_fade)
            self.screen.blit(fade, (0, 0))
        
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
                    elif event.key == pygame.K_TAB:
                        self.weapon_mode = "MISSILES" if self.weapon_mode == "GUNS" else "GUNS"
                        self.weapon_cooldown = 0 # Reset cooldown when switching
                    elif event.key == pygame.K_r and self.game_over:
                        self.__init__()
                        self.game_over = False
                    elif event.key == pygame.K_RETURN:
                        # SMART DEFENSE: If torpedo is locked, fire immediately at that target
                        is_torpedo_locked = (self.locked_torpedo and self.torpedo_lock_timer >= self.torpedo_lock_max)
                        if is_torpedo_locked:
                            # Fire immediately at the locked torpedo
                            target_pos = (self.locked_torpedo['x'], self.locked_torpedo['y'], self.locked_torpedo['z'])
                            ox, oy = 0, -100
                            dist = math.sqrt(target_pos[0]**2 + (target_pos[1]-oy)**2 + (target_pos[2]-50)**2) / 15
                            self.projectiles.append({
                                'x': ox, 'y': oy, 'z': 50,
                                'vx': (target_pos[0] - ox) / dist,
                                'vy': (target_pos[1] - oy) / dist,
                                'vz': (target_pos[2] - 50) / dist,
                                'type': 'pdc',
                                'color': (200, 240, 255),
                                'size': 1,
                                'life': 20
                            })
                        else:
                            # Activate Auto-Defense (ENTER triggered anytime)
                            self.auto_defense_timer = 120

            
            self.update()
            self.draw()
            self.clock.tick(60)
        
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    game = Cockpit3DGame()
    game.run()