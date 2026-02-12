import pygame
import math

# --- KONFIGURASI VISUAL ---
WIDTH, HEIGHT = 1000, 700
BG_COLOR = (15, 15, 25)       # Background Gelap
BODY_COLOR = (46, 204, 113)   # Hijau Kadal
BELLY_COLOR = (39, 174, 96)   # Hijau Gelap (untuk detail tengah)
LEG_COLOR = (46, 204, 113)
EYE_COLOR = (241, 196, 15)    # Kuning

# Fisika
NUM_VERTEBRAE = 25    # Lebih banyak segmen agar lebih halus
SPINE_LENGTH = 15     # Jarak lebih rapat
LEG_REACH = 60
LEG_SPEED = 0.25
THIGH_LEN = 35
SHIN_LEN = 35

class Leg:
    def __init__(self, side, anchor_idx, offset_dir):
        self.side = side 
        self.anchor_idx = anchor_idx 
        self.offset_dir = offset_dir 
        
        self.foot_pos = pygame.Vector2(0, 0)
        self.target_pos = pygame.Vector2(0, 0)
        self.moving = False
        self.progress = 0
        self.start_pos = pygame.Vector2(0, 0)

    def update(self, spine_positions, spine_angles):
        idx = self.anchor_idx
        # Pastikan index tidak out of range jika NUM_VERTEBRAE diubah
        idx = min(idx, len(spine_positions)-1)
        
        hip_pos = spine_positions[idx]
        angle = spine_angles[idx]
        
        rad = math.radians(angle + (90 * self.side))
        ideal_offset = pygame.Vector2(math.cos(rad), math.sin(rad)) * 45
        ideal_pos = hip_pos + ideal_offset

        dist = self.foot_pos.distance_to(ideal_pos)
        
        if dist > LEG_REACH and not self.moving:
            self.moving = True
            self.start_pos = pygame.Vector2(self.foot_pos)
            # Prediksi langkah ke depan sedikit
            forward_vec = (ideal_pos - self.foot_pos).normalize() * 40
            self.target_pos = ideal_pos + forward_vec
            self.progress = 0

        if self.moving:
            self.progress += LEG_SPEED
            if self.progress >= 1:
                self.progress = 1
                self.moving = False
                self.foot_pos = self.target_pos
            else:
                # Gerakan melengkung (parabola) sedikit agar terlihat mengangkat kaki
                lerp_pos = self.start_pos.lerp(self.target_pos, self.progress)
                # Tambahkan efek angkat kaki (Z-axis fake) bisa dimainkan di scale nanti
                self.foot_pos = lerp_pos

        return hip_pos

    def draw(self, screen, hip_pos):
        # IK Calculation
        vec_hf = self.foot_pos - hip_pos
        len_hf = vec_hf.length()
        
        if len_hf > (THIGH_LEN + SHIN_LEN):
            len_hf = THIGH_LEN + SHIN_LEN
            vec_hf = vec_hf.normalize() * len_hf

        try:
            angle_a = math.acos((THIGH_LEN**2 + len_hf**2 - SHIN_LEN**2) / (2 * THIGH_LEN * len_hf))
        except ValueError:
            angle_a = 0

        angle_base = math.atan2(vec_hf.y, vec_hf.x)
        knee_angle = angle_base + (angle_a * self.side)

        knee_pos = pygame.Vector2(
            hip_pos.x + math.cos(knee_angle) * THIGH_LEN,
            hip_pos.y + math.sin(knee_angle) * THIGH_LEN
        )

        # GAMBAR KAKI (Lebih Tebal & Membulat)
        # Paha
        pygame.draw.line(screen, LEG_COLOR, hip_pos, knee_pos, 10)
        # Betis
        pygame.draw.line(screen, LEG_COLOR, knee_pos, self.foot_pos, 8)
        # Lutut (Joint)
        pygame.draw.circle(screen, BELLY_COLOR, (int(knee_pos.x), int(knee_pos.y)), 6)
        # Telapak Kaki
        pygame.draw.circle(screen, LEG_COLOR, (int(self.foot_pos.x), int(self.foot_pos.y)), 8)

def draw_body_polygon(screen, spine, angles):
    left_points = []
    right_points = []

    # Loop untuk membuat outline tubuh
    for i, pos in enumerate(spine):
        # Lebar tubuh bervariasi: Kepala kecil, Dada lebar, Ekor lancip
        if i < 5:
            width = 15 + (i * 4) # Leher melebar
        else:
            # Mengecil perlahan ke ekor
            width = 40 * (1 - (i / len(spine))) 
            width = max(width, 2) # Minimal lebar ekor 2px

        # Hitung titik kiri dan kanan rusuk
        rad = math.radians(angles[i] + 90)
        perp = pygame.Vector2(math.cos(rad), math.sin(rad)) * width
        
        left_points.append(pos - perp)
        right_points.append(pos + perp)

    # Gabungkan titik menjadi satu poligon tertutup
    # Kiri (urutan normal) + Kanan (urutan dibalik)
    full_body_points = left_points + right_points[::-1]
    
    if len(full_body_points) > 2:
        pygame.draw.polygon(screen, BODY_COLOR, full_body_points)
        pygame.draw.lines(screen, BELLY_COLOR, True, full_body_points, 2) # Outline

    # Gambar Garis Punggung (Spine Ridge)
    if len(spine) > 1:
        pygame.draw.lines(screen, BELLY_COLOR, False, spine, 3)

def draw_head(screen, pos, angle_deg):
    # Buat surface temporary untuk rotasi kepala
    head_surf = pygame.Surface((60, 80), pygame.SRCALPHA)
    
    # Gambar bentuk kepala (seperti telur/segitiga tumpul)
    pygame.draw.ellipse(head_surf, BODY_COLOR, (10, 20, 40, 50))
    
    # Mata
    pygame.draw.circle(head_surf, EYE_COLOR, (20, 35), 4) # Mata Kiri
    pygame.draw.circle(head_surf, EYE_COLOR, (40, 35), 4) # Mata Kanan
    
    # Rotasi Surface
    # -90 karena ellipse digambar vertikal, perlu diputar agar menghadap kanan dulu
    rotated_head = pygame.transform.rotate(head_surf, -angle_deg - 90) 
    
    # Posisi blit (tengah di pos tulang pertama)
    rect = rotated_head.get_rect(center=(pos.x, pos.y))
    screen.blit(rotated_head, rect)

def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Procedural Lizard")
    clock = pygame.time.Clock()

    spine = [pygame.Vector2(WIDTH//2, HEIGHT//2 + i*SPINE_LENGTH) for i in range(NUM_VERTEBRAE)]
    angles = [0] * NUM_VERTEBRAE

    # Kaki (Depan & Belakang)
    legs = [
        Leg(-1, 5, -1), # Depan Kiri
        Leg(1, 5, 1),   # Depan Kanan
        Leg(-1, 16, -1),# Belakang Kiri
        Leg(1, 16, 1)   # Belakang Kanan
    ]

    running = True
    while running:
        # Efek Fade Trail (Opsional, matikan jika ingin background solid)
        fade = pygame.Surface((WIDTH, HEIGHT))
        fade.set_alpha(50)
        fade.fill(BG_COLOR)
        screen.blit(fade, (0,0))
        # screen.fill(BG_COLOR) # Gunakan ini jika tidak ingin efek trail
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        # LOGIKA TULANG (Sama seperti sebelumnya)
        mouse_pos = pygame.Vector2(pygame.mouse.get_pos())
        
        # Smooth follow mouse
        spine[0] = spine[0].lerp(mouse_pos, 0.15) 

        for i in range(1, len(spine)):
            prev = spine[i-1]
            curr = spine[i]
            direction = curr - prev
            distance = direction.length()
            
            # Hitung sudut
            if distance != 0:
                angle = math.degrees(math.atan2(direction.y, direction.x))
                angles[i] = angle
            
            # Constraint Jarak
            if distance > 0:
                direction = direction.normalize()
                spine[i] = prev + direction * SPINE_LENGTH

        # Sudut kepala mengikuti tulang leher pertama
        angles[0] = angles[1] 

        # --- RENDERING (Urutan: Kaki -> Badan -> Kepala) ---
        
        # 1. Gambar Kaki
        for leg in legs:
            hip_loc = leg.update(spine, angles)
            leg.draw(screen, hip_loc)

        # 2. Gambar Tubuh (Polygon Skin)
        draw_body_polygon(screen, spine, angles)

        # 3. Gambar Kepala
        draw_head(screen, spine[0], angles[0])

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()

if __name__ == "__main__":
    main()