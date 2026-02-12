import pygame
import math

# --- KONFIGURASI ---
WIDTH, HEIGHT = 1000, 700
BG_COLOR = (230, 230, 230) # Abu-abu muda (seperti di video)
TEXT_COLOR = (50, 50, 50)
ORCA_COLOR = (20, 20, 20)  # Hitam Peat
WHITE = (255, 255, 255)

# --- CLASS UNTUK MEMBUAT GRAFIS ORCA ---
# Kita menggambar bentuk orca secara manual menggunakan primitives (lingkaran/poligon)
# agar kamu tidak perlu download file gambar terpisah.
def create_surface(width, height):
    return pygame.Surface((width, height), pygame.SRCALPHA)

def get_orca_assets():
    assets = {}
    
    # 1. KEPALA (Head)
    surf = create_surface(100, 80)
    # Bentuk dasar kepala
    pygame.draw.ellipse(surf, ORCA_COLOR, (0, 0, 100, 80))
    # Bercak mata putih (Eye patch)
    pygame.draw.ellipse(surf, WHITE, (20, 20, 30, 15)) 
    assets['head'] = surf

    # 2. BADAN DEPAN (Body 1 - Sirip Samping)
    surf = create_surface(110, 90)
    pygame.draw.ellipse(surf, ORCA_COLOR, (0, 0, 110, 90))
    # Perut Putih
    pygame.draw.ellipse(surf, WHITE, (30, 50, 50, 30))
    # Sirip Samping (Pectoral Fin) - Kiri & Kanan
    pygame.draw.polygon(surf, ORCA_COLOR, [(10, 45), (-10, 70), (30, 60)])
    pygame.draw.polygon(surf, ORCA_COLOR, [(100, 45), (120, 70), (80, 60)])
    assets['body1'] = surf

    # 3. BADAN TENGAH (Body 2 - Sirip Punggung)
    surf = create_surface(100, 110)
    # Badan
    pygame.draw.ellipse(surf, ORCA_COLOR, (0, 20, 100, 90))
    # Sirip Punggung Tinggi (Dorsal Fin)
    pygame.draw.polygon(surf, ORCA_COLOR, [(50, 20), (30, 90), (70, 90)])
    # Perut Putih
    pygame.draw.ellipse(surf, WHITE, (25, 70, 50, 30))
    assets['body2'] = surf

    # 4. BADAN BELAKANG (Body 3)
    surf = create_surface(80, 70)
    pygame.draw.ellipse(surf, ORCA_COLOR, (0, 0, 80, 70))
    assets['body3'] = surf

    # 5. EKOR (Tail)
    surf = create_surface(90, 80)
    # Menggambar bentuk bulan sabit untuk ekor
    pygame.draw.polygon(surf, ORCA_COLOR, [(45, 40), (0, 0), (20, 50), (45, 80), (70, 50), (90, 0)])
    assets['tail'] = surf

    return assets

# --- CLASS UNTUK SEGMEN TUBUH ---
class OrcaPart:
    def __init__(self, image, x, y, spacing, dragging_power=0.1):
        self.original_image = image
        self.image = image
        self.rect = self.image.get_rect(center=(x, y))
        self.pos = pygame.Vector2(x, y)
        self.angle = 0
        self.spacing = spacing # Jarak ideal dari segmen di depannya
        self.dragging_power = dragging_power # Seberapa cepat dia mengejar (Lerp)

    def follow(self, target_pos, target_angle=None):
        # 1. Hitung vektor arah ke target
        delta = target_pos - self.pos
        dist = delta.length()
        
        # 2. Hitung Sudut agar menghadap target
        # atan2 mengembalikan radian, kita konversi ke derajat
        # -math.degrees karena rotasi pygame berlawanan arah jarum jam
        if dist > 0:
            self.angle = math.degrees(math.atan2(-delta.y, delta.x)) + 180

        # 3. Logika Pergerakan (Inverse Kinematics / Constraint)
        # Tentukan di mana posisi "seharusnya" (di belakang target sejauh self.spacing)
        # Kita hitung mundur dari target
        if dist > 0:
            direction = delta.normalize()
            # Target ideal adalah posisi target DIKURANGI jarak spacing
            desired_pos = target_pos - (direction * self.spacing)
            
            # Gerakkan posisi sekarang menuju posisi ideal secara halus (Lerp)
            self.pos = self.pos.lerp(desired_pos, self.dragging_power)
            
        # Update posisi rect gambar
        self.rect.center = round(self.pos.x), round(self.pos.y)

    def draw(self, screen):
        # Rotasi gambar
        # Pygame rotation bersifat destruktif, jadi selalu rotate dari original_image
        rotated_img = pygame.transform.rotate(self.original_image, self.angle)
        new_rect = rotated_img.get_rect(center=self.rect.center)
        
        # Gambar Bayangan (Shadow) simpel
        shadow = pygame.Surface(rotated_img.get_size(), pygame.SRCALPHA)
        shadow.fill((0, 0, 0, 50)) # Hitam transparan
        # Masking bayangan agar sesuai bentuk orca
        rotated_mask = pygame.mask.from_surface(rotated_img)
        shadow_surf = rotated_mask.to_surface(setcolor=(0,0,0,30), unsetcolor=(0,0,0,0))
        
        screen.blit(shadow_surf, (new_rect.x, new_rect.y + 15)) # Bayangan agak turun
        screen.blit(rotated_img, new_rect)

# --- MAIN PROGRAM ---
def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("404 Orca - Pygame Edition")
    clock = pygame.time.Clock()
    
    # Font untuk teks "404"
    font_large = pygame.font.SysFont("Arial", 100, bold=True)
    font_small = pygame.font.SysFont("Arial", 30)
    
    text_404 = font_large.render("404", True, TEXT_COLOR)
    text_notfound = font_small.render("Not Found", True, TEXT_COLOR)
    
    rect_404 = text_404.get_rect(center=(WIDTH//2, HEIGHT//2 - 20))
    rect_nf = text_notfound.get_rect(center=(WIDTH//2, HEIGHT//2 + 40))

    # Generate Aset Orca
    assets = get_orca_assets()
    
    center_x, center_y = WIDTH//2, HEIGHT//2
    
    # Inisialisasi Segmen (Urutan: Kepala -> Badan -> Ekor)
    # Param: Image, X, Y, Spacing (Jarak dari depan), Speed
    parts = [
        OrcaPart(assets['head'], center_x, center_y, 0, 0.15),      # Kepala (Cepat)
        OrcaPart(assets['body1'], center_x, center_y, 35, 0.4),     # Badan 1
        OrcaPart(assets['body2'], center_x, center_y, 40, 0.4),     # Badan 2 (Sirip Punggung)
        OrcaPart(assets['body3'], center_x, center_y, 40, 0.4),     # Badan 3
        OrcaPart(assets['tail'], center_x, center_y, 35, 0.3)       # Ekor
    ]

    running = True
    while running:
        # 1. Background
        screen.fill(BG_COLOR)
        # Gambar Teks 404 di belakang
        screen.blit(text_404, rect_404)
        screen.blit(text_notfound, rect_nf)

        # 2. Event Handling
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        # 3. Update Logika
        mouse_pos = pygame.Vector2(pygame.mouse.get_pos())
        
        # Kepala mengejar mouse
        # Kita gunakan logika Lerp langsung ke mouse untuk kepala
        parts[0].pos = parts[0].pos.lerp(mouse_pos, 0.1)
        # Hitung sudut kepala menghadap mouse
        delta_mouse = mouse_pos - parts[0].pos
        if delta_mouse.length() > 0:
            parts[0].angle = math.degrees(math.atan2(-delta_mouse.y, delta_mouse.x)) + 180
        parts[0].rect.center = parts[0].pos

        # Bagian tubuh sisanya mengejar bagian di depannya
        # Kita render dari BELAKANG ke DEPAN agar tumpukan layernya benar
        # (Ekor di bawah, Kepala di atas)
        
        # Update posisi dulu (Logic Physics)
        for i in range(1, len(parts)):
            prev_part = parts[i-1]
            curr_part = parts[i]
            # Badan mengejar posisi asli (pos) dari bagian depannya
            curr_part.follow(prev_part.pos)

        # 4. Rendering (Gambar)
        # Gambar dari index terakhir (ekor) ke index 0 (kepala)
        # supaya kepala menumpuk di atas badan
        for part in reversed(parts):
            part.draw(screen)

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()

if __name__ == "__main__":
    main()