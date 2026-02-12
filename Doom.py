import pygame
import math
import random

# --- KONFIGURASI GAME ---
WIDTH, HEIGHT = 1000, 700
HALF_WIDTH, HALF_HEIGHT = WIDTH // 2, HEIGHT // 2
FPS = 60
TILE_SIZE = 100

# Raycasting
FOV = math.pi / 3
HALF_FOV = FOV / 2
NUM_RAYS = WIDTH // 2      
DELTA_ANGLE = FOV / NUM_RAYS
MAX_DEPTH = 1200
DIST = NUM_RAYS / (2 * math.tan(HALF_FOV))
PROJ_COEFF = 3 * DIST * TILE_SIZE
SCALE = WIDTH // NUM_RAYS

# Kontrol Mouse
MOUSE_SENSITIVITY = 0.002
MOUSE_PITCH_SENSITIVITY = 1.5 

# Warna
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
DARKGRAY = (40, 40, 40)
SKYBLUE = (20, 20, 50)

# --- MAP ---
text_map = [
    '111111111111111111111111',
    '100000000000000000000001',
    '101111111101111111111101',
    '101000000101000000000101',
    '101011110101011111110101',
    '101010010101010000010101',
    '101010010101010111010101',
    '100000000000000000000001',
    '101111110111110111111101',
    '101002010100010100020001',
    '101000010100010100000001',
    '101111110100010111111101',
    '100000000002000000000001',
    '101110111111111111101101',
    '100000000000000000000001',
    '111111111111111111111111'
]

world_map = {}
enemy_spawns = []
for j, row in enumerate(text_map):
    for i, char in enumerate(row):
        if char == '1':
            world_map[(i * TILE_SIZE, j * TILE_SIZE)] = 1
        elif char == '2':
            enemy_spawns.append((i * TILE_SIZE + TILE_SIZE//2, j * TILE_SIZE + TILE_SIZE//2))

# --- CLASS PLAYER ---
class Player:
    def __init__(self):
        self.x, self.y = WIDTH // 2, HEIGHT // 2
        self.angle = 0
        self.pitch = 0
        self.health = 100
        self.max_health = 100
        self.speed = 5
        self.shoot_cooldown = 0
        self.is_shooting = False
        self.damage_flash = 0
        self.rel_mouse_x = 0 # Simpan gerakan mouse terakhir untuk sway

    def movement(self):
        # MOUSE LOOK
        mx, my = pygame.mouse.get_rel()
        self.rel_mouse_x = mx # Simpan untuk weapon sway
        
        self.angle += mx * MOUSE_SENSITIVITY
        self.pitch -= my * MOUSE_PITCH_SENSITIVITY
        self.pitch = max(-300, min(300, self.pitch))

        # KEYBOARD MOVEMENT
        keys = pygame.key.get_pressed()
        sin_a = math.sin(self.angle)
        cos_a = math.cos(self.angle)
        dx, dy = 0, 0
        
        speed_mod = self.speed
        if keys[pygame.K_LSHIFT]: speed_mod *= 1.5

        if keys[pygame.K_w]: dx += speed_mod * cos_a; dy += speed_mod * sin_a
        if keys[pygame.K_s]: dx -= speed_mod * cos_a; dy -= speed_mod * sin_a
        if keys[pygame.K_a]: dx += speed_mod * sin_a; dy -= speed_mod * cos_a
        if keys[pygame.K_d]: dx -= speed_mod * sin_a; dy += speed_mod * cos_a

        self.check_collision(dx, dy)

    def check_collision(self, dx, dy):
        scale = 3 # Ukuran badan player
        if not (int(self.x + dx * scale) // TILE_SIZE * TILE_SIZE, int(self.y) // TILE_SIZE * TILE_SIZE) in world_map:
            self.x += dx
        if not (int(self.x) // TILE_SIZE * TILE_SIZE, int(self.y + dy * scale) // TILE_SIZE * TILE_SIZE) in world_map:
            self.y += dy

    def update(self):
        self.movement()
        if self.shoot_cooldown > 0: self.shoot_cooldown -= 1
        if self.damage_flash > 0: self.damage_flash -= 5

    def shoot(self):
        if self.shoot_cooldown == 0:
            self.is_shooting = True
            self.shoot_cooldown = 15
            return True
        return False

# --- CLASS ENEMY (HUMANOID) ---
class Enemy:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.health = 100
        self.speed = 3
        self.dead = False
        self.animation_tick = 0

    def update(self, player):
        if self.dead: return
        dx = player.x - self.x
        dy = player.y - self.y
        dist = math.hypot(dx, dy)

        # AI Mengejar + Collision Check
        if 50 < dist < 800: # Jarak pandang musuh diperjauh
            move_x = (dx / dist) * self.speed
            move_y = (dy / dist) * self.speed
            
            # Cek Tabrakan Tembok untuk Musuh
            check_x = int(self.x + move_x * 5) // TILE_SIZE * TILE_SIZE
            check_y = int(self.y + move_y * 5) // TILE_SIZE * TILE_SIZE
            
            # Gerak X jika aman
            if not (check_x, int(self.y) // TILE_SIZE * TILE_SIZE) in world_map:
                self.x += move_x
            # Gerak Y jika aman
            if not (int(self.x) // TILE_SIZE * TILE_SIZE, check_y) in world_map:
                self.y += move_y
                
            self.animation_tick += 0.2
        
        if dist < 60:
            player.health -= 1
            player.damage_flash = 150

    def draw_3d(self, screen, player, z_buffer):
        if self.dead: return
        dx = self.x - player.x
        dy = self.y - player.y
        dist = math.hypot(dx, dy)
        
        # Hitung sudut musuh relatif terhadap arah pandang player
        enemy_angle = math.atan2(dy, dx) - player.angle
        
        # Normalisasi sudut agar selalu di range -PI sampai PI
        if enemy_angle < -math.pi: enemy_angle += 2 * math.pi
        if enemy_angle > math.pi: enemy_angle -= 2 * math.pi

        # Cek apakah musuh ada di depan kamera
        if -HALF_FOV < enemy_angle < HALF_FOV:
            # === PERBAIKAN LOGIKA POSISI ===
            # Rumus sebelumnya menggunakan (-enemy_angle), yang terbalik.
            # Rumus yang benar adalah menggunakan enemy_angle secara langsung.
            # Jika player nengok kanan (angle bertambah), enemy_angle (target - player) berkurang.
            # Jadi musuh harus geser ke kiri layar.
            
            screen_dist = DIST 
            proj_height = (TILE_SIZE / (dist + 0.1)) * screen_dist 
            
            # Rumus Posisi X di Layar yang sudah diperbaiki:
            screen_x = (0.5 * WIDTH) + (enemy_angle / FOV * WIDTH) - (proj_height // 2)
            
            # Z-Buffer Check (Agar musuh tidak tembus tembok)
            # Kita cek sinar tengah objek
            center_ray = int(screen_x + proj_height // 2) // SCALE
            if 0 <= center_ray < NUM_RAYS:
                if dist > z_buffer[center_ray]: # Jika musuh lebih jauh dari tembok
                    return # Jangan gambar (sembunyi di balik tembok)

            # --- GAMBAR STICKMAN ---
            intensity = max(40, min(255, 255 - dist * 0.4))
            skin_color = (intensity, int(intensity*0.8), int(intensity*0.6))
            shirt_color = (intensity, 0, 0)
            
            base_y = HALF_HEIGHT + proj_height//2 + player.pitch 
            bob_y = math.sin(self.animation_tick) * (proj_height * 0.05)
            
            center_x = screen_x + proj_height//2
            top_y = base_y - proj_height + bob_y
            
            # Kepala
            head_radius = int(proj_height * 0.15)
            pygame.draw.circle(screen, skin_color, (center_x, top_y + head_radius), head_radius)
            # Badan
            body_w = int(proj_height * 0.25)
            body_h = int(proj_height * 0.35)
            pygame.draw.rect(screen, shirt_color, (center_x - body_w//2, top_y + head_radius*2, body_w, body_h))
            # Tangan
            hand_y = top_y + head_radius*2 + body_h//2
            pygame.draw.line(screen, skin_color, (center_x - body_w//2, hand_y), (center_x - body_w, hand_y + body_h//2), int(proj_height*0.08))
            pygame.draw.line(screen, skin_color, (center_x + body_w//2, hand_y), (center_x + body_w, hand_y + body_h//2), int(proj_height*0.08))
            # Kaki
            leg_len = int(proj_height * 0.35)
            leg_start_y = top_y + head_radius*2 + body_h
            pygame.draw.line(screen, (intensity//2, intensity//2, intensity//2), (center_x - body_w//3, leg_start_y), (center_x - body_w//2, leg_start_y + leg_len), int(proj_height*0.08))
            pygame.draw.line(screen, (intensity//2, intensity//2, intensity//2), (center_x + body_w//3, leg_start_y), (center_x + body_w//2, leg_start_y + leg_len), int(proj_height*0.08))
            # Mata
            eye_r = int(head_radius * 0.3)
            pygame.draw.circle(screen, WHITE, (center_x - eye_r, top_y + head_radius), eye_r)
            pygame.draw.circle(screen, WHITE, (center_x + eye_r, top_y + head_radius), eye_r)
            pygame.draw.circle(screen, BLACK, (center_x - eye_r, top_y + head_radius), int(eye_r/3))
            pygame.draw.circle(screen, BLACK, (center_x + eye_r, top_y + head_radius), int(eye_r/3))

# --- RAYCASTING ---
def raycasting(screen, player):
    ox, oy = player.x, player.y
    map_x, map_y = int(ox // TILE_SIZE), int(oy // TILE_SIZE)
    ray_angle = player.angle - HALF_FOV
    
    z_buffer = [] # Menyimpan jarak tembok untuk setiap sinar

    for ray in range(NUM_RAYS):
        sin_a = math.sin(ray_angle)
        cos_a = math.cos(ray_angle)
        if cos_a == 0: cos_a = 0.0001 

        # Horizontal Check
        y_hor, dy = (map_y + 1) * TILE_SIZE, TILE_SIZE
        if sin_a < 0: y_hor, dy = map_y * TILE_SIZE - 0.0001, -TILE_SIZE
        depth_hor = (y_hor - oy) / sin_a
        x_hor = ox + depth_hor * cos_a
        delta_depth = dy / sin_a
        dx = delta_depth * cos_a

        for i in range(20): # Max depth check reduced for optimization
            tile_hor = (int(x_hor) // TILE_SIZE * TILE_SIZE, int(y_hor) // TILE_SIZE * TILE_SIZE)
            if tile_hor in world_map: break
            x_hor += dx; y_hor += dy; depth_hor += delta_depth

        # Vertical Check
        x_vert, dx = (map_x + 1) * TILE_SIZE, TILE_SIZE
        if cos_a < 0: x_vert, dx = map_x * TILE_SIZE - 0.0001, -TILE_SIZE
        depth_vert = (x_vert - ox) / cos_a
        y_vert = oy + depth_vert * sin_a
        delta_depth = dx / cos_a
        dy = delta_depth * sin_a

        for i in range(20):
            tile_vert = (int(x_vert) // TILE_SIZE * TILE_SIZE, int(y_vert) // TILE_SIZE * TILE_SIZE)
            if tile_vert in world_map: break
            x_vert += dx; y_vert += dy; depth_vert += delta_depth

        if depth_vert < depth_hor: depth, color_mod = depth_vert, 255 
        else: depth, color_mod = depth_hor, 200 

        # Fisheye correction
        depth *= math.cos(player.angle - ray_angle)
        
        # Simpan depth ke buffer untuk musuh
        z_buffer.append(depth)

        proj_height = PROJ_COEFF / (depth + 0.0001)
        intensity = 255 / (1 + depth * depth * 0.00001)
        intensity = max(20, min(255, intensity))
        wall_color = (int(intensity * (color_mod/255)*0.5), int(intensity * (color_mod/255)), int(intensity * (color_mod/255)*0.5)) 

        wall_y = HALF_HEIGHT - proj_height // 2 + player.pitch
        pygame.draw.rect(screen, wall_color, (ray * SCALE, wall_y, SCALE, proj_height))
        
        ray_angle += DELTA_ANGLE
        
    return z_buffer

# --- UI & WEAPON SWAY ---
def draw_ui(screen, player):
    # -- WEAPON SWAY LOGIC --
    # Gunakan pergerakan mouse X (rel_mouse_x) untuk menggeser senjata
    # Batasi agar tidak terlalu jauh
    sway_offset = max(-30, min(30, player.rel_mouse_x * -1.5))
    
    # Reset rel_mouse_x perlahan agar senjata kembali ke tengah
    player.rel_mouse_x *= 0.9 

    gun_offset_y = player.is_shooting * 15
    gun_pitch_offset = player.pitch * 0.5 
    
    # Posisi Senjata (Dipengaruhi Sway)
    gun_x = WIDTH // 2 + 100 + sway_offset
    gun_y = HEIGHT - 250 + gun_offset_y + gun_pitch_offset
    
    # Gambar Senjata
    pygame.draw.rect(screen, (40, 40, 40), (gun_x, gun_y, 60, 300))
    pygame.draw.rect(screen, (20, 20, 20), (gun_x-10, gun_y+50, 80, 20)) 
    
    # Muzzle Flash (Ikut bergoyang)
    if player.is_shooting:
        pygame.draw.circle(screen, (255, 200, 50), (gun_x+30, gun_y), random.randint(30, 60))

    # Crosshair (Tetap di tengah layar)
    pygame.draw.line(screen, (0, 255, 0), (WIDTH//2 - 10, HEIGHT//2), (WIDTH//2 + 10, HEIGHT//2), 2)
    pygame.draw.line(screen, (0, 255, 0), (WIDTH//2, HEIGHT//2 - 10), (WIDTH//2, HEIGHT//2 + 10), 2)

    # HP & UI Lain
    pygame.draw.rect(screen, DARKGRAY, (20, HEIGHT - 50, 250, 30))
    hp_ratio = player.health / player.max_health
    pygame.draw.rect(screen, RED if hp_ratio < 0.3 else (0, 255, 0), (20, HEIGHT - 50, 250 * hp_ratio, 30))
    
    # Damage Screen
    if player.damage_flash > 0:
        s = pygame.Surface((WIDTH, HEIGHT))
        s.set_alpha(player.damage_flash)
        s.fill((255, 0, 0))
        screen.blit(s, (0, 0))

    if player.health <= 0:
        f = pygame.font.SysFont('Arial', 100, bold=True)
        t = f.render("YOU DIED", True, (255, 0, 0))
        screen.blit(t, (WIDTH//2 - 200, HEIGHT//2 - 50))

# --- MAIN ---
def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Doom Advanced - Fixed Tracking")
    clock = pygame.time.Clock()
    
    pygame.mouse.set_visible(False)
    pygame.event.set_grab(True)
    
    player = Player()
    enemies = [Enemy(pos[0], pos[1]) for pos in enemy_spawns]

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT: running = False
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE: running = False
            
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if player.shoot():
                    for e in enemies:
                        if not e.dead:
                            dx, dy = e.x - player.x, e.y - player.y
                            dist = math.hypot(dx, dy)
                            angle = math.atan2(dy, dx) - player.angle
                            if angle < -math.pi: angle += 2*math.pi
                            if angle > math.pi: angle -= 2*math.pi
                            if abs(angle) < 0.15 and dist < 600:
                                e.health -= 35
                                if e.health <= 0: e.dead = True

        if player.health > 0:
            player.update()
            for e in enemies: e.update(player)

        # Draw Background
        horizon = HALF_HEIGHT + int(player.pitch)
        pygame.draw.rect(screen, SKYBLUE, (0, 0, WIDTH, horizon))
        pygame.draw.rect(screen, (30, 30, 30), (0, horizon, WIDTH, HEIGHT - horizon))

        # Render 3D World (Returns Z-Buffer)
        z_buffer = raycasting(screen, player)
        
        # Draw Enemies (With Z-Buffer Check)
        enemies.sort(key=lambda e: math.hypot(player.x - e.x, player.y - e.y), reverse=True)
        for e in enemies: e.draw_3d(screen, player, z_buffer)
        
        draw_ui(screen, player)
        
        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()

if __name__ == "__main__":
    main()