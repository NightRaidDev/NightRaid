import pygame
import random
import sys

# ---------------- Settings ----------------
WIDTH, HEIGHT = 800, 600
FPS = 60
BUTTON_WIDTH, BUTTON_HEIGHT = 200, 50
BUTTON_COLOR = (0, 200, 0)
HOVER_COLOR = (0, 255, 0)
TILE = 32
WORLD_WIDTH, WORLD_HEIGHT = 5000, 90  # tiles
GRAVITY = 1
BASE_JUMP_FORCE = -15
BASE_MOVE_SPEED = 10

# ---------------- Colors ----------------
SKY = (135, 206, 235)
GRASS = (34, 139, 34)
DIRT = (139, 69, 19)
STONE = (120, 120, 120)
SAND = (244, 220, 170)
WOOD = (120, 80, 40)
LEAVES = (0, 170, 0)
CACTUS = (0, 150, 0)
FENCE = (160, 82, 45)
BARREL = (100, 60, 40)
TORCH = (255, 215, 0)
FLAG = (200, 0, 0)
DOOR = (180, 120, 60)
LADDER = (200, 170, 120)
BLACKNESS = (0, 0, 0)

# ---------------- Tile IDs ----------------
AIR = 0
GRASS_ID = 1
DIRT_ID = 2
STONE_ID = 3
SAND_ID = 4
WOOD_ID = 5
LEAVES_ID = 6
CACTUS_ID = 7
FENCE_ID = 8
BARREL_ID = 9
TORCH_ID = 10
FLAG_ID = 11
DOOR_ID = 12
LADDER_ID = 13

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Night Raid I — Outposts, Caves & Combat Progression")
button_font = pygame.font.SysFont('Arial', 30)

# ---------------- Utility ----------------
def is_solid(tile_id):
    return tile_id in (GRASS_ID, DIRT_ID, STONE_ID, SAND_ID, WOOD_ID, CACTUS_ID, FENCE_ID, BARREL_ID)

# ---------------- Heightmap ----------------
def generate_heightmap(width, base, amplitude, smooth):
    points = [base + random.randint(-amplitude, amplitude) for _ in range(width // smooth + 2)]
    heights = []
    for i in range(width):
        a = i // smooth
        t = (i % smooth) / smooth
        h = int(points[a] * (1 - t) + points[a + 1] * t)
        heights.append(h)
    return heights

# ---------------- Cave generation ----------------
def carve_caves(world, width, height, start_y, fill_prob=0.45, steps=4):
    cave_mask = [[False for _ in range(width)] for _ in range(height)]
    for y in range(start_y, height):
        for x in range(width):
            cave_mask[y][x] = random.random() < fill_prob

    def neighbors_open(y, x):
        count = 0
        for ny in range(y - 1, y + 2):
            for nx in range(x - 1, x + 2):
                if ny == y and nx == x:
                    continue
                if 0 <= ny < height and 0 <= nx < width:
                    if cave_mask[ny][nx]:
                        count += 1
        return count

    for _ in range(steps):
        new_mask = [[False for _ in range(width)] for _ in range(height)]
        for y in range(start_y, height):
            for x in range(width):
                open_neighbors = neighbors_open(y, x)
                new_mask[y][x] = open_neighbors >= 5
        cave_mask = new_mask

    for y in range(start_y, height):
        for x in range(width):
            if cave_mask[y][x] and world[y][x] in (DIRT_ID, STONE_ID, SAND_ID):
                world[y][x] = AIR

# ---------------- Entities ----------------
class Bullet:
    def __init__(self, x, y, target_x, target_y, color=(0,0,0), speed=8, dmg=1, owner="player"):
        self.rect = pygame.Rect(x, y, 6, 6)
        dx, dy = target_x - x, target_y - y
        dist = max(1, (dx**2 + dy**2)**0.5)
        self.vel_x = dx / dist * speed
        self.vel_y = dy / dist * speed
        self.color = color
        self.dmg = dmg
        self.alive = True
        self.owner = owner  # "player" or "enemy"

    def update(self, world):
        self.rect.x += self.vel_x
        self.rect.y += self.vel_y
        # collide with solid tiles
        tx = self.rect.centerx // TILE
        ty = self.rect.centery // TILE
        if 0 <= ty < WORLD_HEIGHT and 0 <= tx < WORLD_WIDTH:
            if is_solid(world[ty][tx]):
                self.alive = False
        # out of bounds
        if not (0 <= self.rect.x < WORLD_WIDTH * TILE and 0 <= self.rect.y < WORLD_HEIGHT * TILE):
            self.alive = False

    def draw(self, cam_x, cam_y):
        pygame.draw.rect(screen, self.color,
                         pygame.Rect(self.rect.x - cam_x, self.rect.y - cam_y,
                                     self.rect.width, self.rect.height))

class Enemy:
    def __init__(self, x, y, hp=3, shoot_speed=7, shoot_cool=(45, 90), enemy_type="cave"):
        self.rect = pygame.Rect(x, y, TILE, TILE)
        self.cooldown = random.randint(*shoot_cool)
        self.alive = True
        self.hp = hp
        self.max_hp = hp
        self.shoot_speed = shoot_speed
        self.type = enemy_type   # <-- NEW: store type ("pirate" or "cave")


    def update(self, player, bullets):
        if not self.alive:
            return
        if self.cooldown > 0:
            self.cooldown -= 1
        else:
            bullets.append(Bullet(self.rect.centerx, self.rect.centery,
                                  player.rect.centerx, player.rect.centery,
                                  color=(200,0,0), speed=self.shoot_speed, dmg=1, owner="enemy"))
            self.cooldown = random.randint(45, 90)

    def hit(self, dmg=1):
        self.hp -= dmg
        if self.hp <= 0:
            self.alive = False

    def draw(self, cam_x, cam_y):
        if not self.alive:
            return
        # body
        pygame.draw.rect(screen, (0,0,200),
                         pygame.Rect(self.rect.x - cam_x, self.rect.y - cam_y, TILE, TILE))
        # health bar
        bar_w = TILE
        bar_h = 5
        health_ratio = self.hp / self.max_hp
        pygame.draw.rect(screen, (255,0,0),
                         (self.rect.x - cam_x, self.rect.y - 10 - cam_y, bar_w, bar_h))
        pygame.draw.rect(screen, (0,255,0),
                         (self.rect.x - cam_x, self.rect.y - 10 - cam_y,
                          int(bar_w * health_ratio), bar_h))

# ---------------- Pirate Outpost ----------------

def place_pirate_outpost(world, x, y, enemies):
    height = len(world)
    width = len(world[0])

    def safe_set(xx, yy, tile):
        if 0 <= xx < width and 0 <= yy < height:
            world[yy][xx] = tile

    # --- Dock with posts + door at entrance ---
    for dx in range(0, 12):
        safe_set(x + dx, y, WOOD_ID)
        if dx % 3 == 0:
            safe_set(x + dx, y - 1, FENCE_ID)
    safe_set(x, y - 1, DOOR_ID)

    # --- Watchtower with ladder, balcony, flag, door ---
    tower_x = x + 14
    tower_h = 12
    for dy in range(tower_h):
        yy = y - dy
        safe_set(tower_x, yy, WOOD_ID)
        if dy % 3 == 0:
            safe_set(tower_x - 1, yy, LADDER_ID)
    safe_set(tower_x, y - 1, DOOR_ID)
    balcony_y = y - tower_h // 2
    for dx in range(-2, 3):
        safe_set(tower_x + dx, balcony_y, WOOD_ID)
    flag_y = y - tower_h
    for lx in range(-2, 3):
        safe_set(tower_x + lx, flag_y, FLAG_ID)

    # --- Multiple huts with doors, ladders, torches, barrels ---
    hut_positions = [(x + 3, y), (x + 9, y), (x + 20, y)]
    for hx, hy in hut_positions:
        hut_w, hut_h = 5, 4
        for dy in range(hut_h):
            for dx in range(hut_w):
                xx, yy = hx + dx, hy - dy
                if dy == 0:
                    safe_set(xx, yy, WOOD_ID)
                elif dx in (0, hut_w - 1):
                    safe_set(xx, yy, WOOD_ID)
                else:
                    safe_set(xx, yy, AIR)
        # Sloped roof
        roof_y = hy - hut_h
        for dx in range(-1, hut_w + 1):
            xx = hx + dx
            if abs(dx - hut_w // 2) <= 2:
                safe_set(xx, roof_y, WOOD_ID)
        # Door
        door_x = hx + hut_w // 2
        door_y = hy - 1
        safe_set(door_x, door_y, DOOR_ID)
        # Ladder inside
        for dy in range(1, hut_h):
            yy = hy - dy
            safe_set(hx + 1, yy, LADDER_ID)
        # Torch outside
        safe_set(hx + hut_w, hy - 2, TORCH_ID)
        # Barrel outside
        safe_set(hx - 1, hy - 1, BARREL_ID)

    # --- Pirates stationed OUTSIDE only ---
    # Place them one tile forward from huts/tower so they’re never inside
    spawn_positions = [
        (x + 2, y -1),    # dock guard (just in front of dock)
        (x + 8, y -1),    # hut guard (in front of hut)
        (x + 20, y -1)    # tower guard (in front of tower)
    ]

    for sx, sy in spawn_positions:
        if 0 <= sx < width and 0 <= sy < height:
            enemy = Enemy(sx * TILE, sy * TILE, hp=3, shoot_speed=7, enemy_type="pirate")
            # Give each pirate a patrol range (walk back and forth 2 tiles)
            enemy.patrol_min = (sx - 2) * TILE
            enemy.patrol_max = (sx + 2) * TILE
            enemy.patrol_dir = 1
            enemies.append(enemy)



# ---------------- World generation ----------------
def generate_world(width, height, enemies):
    world = [[AIR for _ in range(width)] for _ in range(height)]
    biome_width = 45
    biomes = []
    x = 0
    while x < width:
        biome_type = random.choice(["hills", "plains", "forest", "desert"])
        biomes.append((x, min(x + biome_width, width), biome_type))
        x += biome_width

    for start_x, end_x, biome in biomes:
        if biome == "hills":
            heights = generate_heightmap(end_x - start_x, base=height // 2, amplitude=9, smooth=6)
        elif biome == "plains":
            heights = generate_heightmap(end_x - start_x, base=height // 2 + random.randint(-2, 2),
                                         amplitude=2, smooth=12)
        elif biome == "forest":
            heights = generate_heightmap(end_x - start_x, base=height // 2, amplitude=6, smooth=8)
        elif biome == "desert":
            heights = generate_heightmap(end_x - start_x, base=height // 2 + random.randint(-1, 1),
                                         amplitude=3, smooth=12)

        for i, h in enumerate(heights):
            xx = start_x + i
            for yy in range(height):
                if yy < h:
                    world[yy][xx] = AIR
                else:
                    if biome == "desert":
                        if yy == h:
                            world[yy][xx] = SAND_ID
                        else:
                            world[yy][xx] = STONE_ID
                    else:
                        if yy == h:
                            world[yy][xx] = GRASS_ID
                        elif h < yy <= h + 3:
                            world[yy][xx] = DIRT_ID
                        else:
                            world[yy][xx] = STONE_ID

            # Forest trees
            if biome == "forest" and random.random() < 0.12:
                tree_height = random.randint(3, 6)
                for ty in range(tree_height):
                    yy = h - ty
                    if 0 <= yy < height:
                        world[yy][xx] = WOOD_ID
                for lx in range(-2, 3):
                    for ly in range(-2, 3):
                        if abs(lx) + abs(ly) < 4:
                            yy = h - tree_height + ly
                            xxx = xx + lx
                            if 0 <= yy < height and 0 <= xxx < width and world[yy][xxx] == AIR:
                                world[yy][xxx] = LEAVES_ID

            # Desert cacti
            if biome == "desert" and random.random() < 0.06:
                cactus_height = random.randint(2, 5)
                for ty in range(cactus_height):
                    yy = h - ty
                    if 0 <= yy < height:
                        world[yy][xx] = CACTUS_ID

        # Pirate Outpost spawn only in plains/desert, safe from edges
        if biome in ("plains", "desert") and random.random() < 0.6:
            spawn_x = start_x + (end_x - start_x) // 2
            ground_y = heights[len(heights) // 2]
            if 5 < spawn_x < width - 20:
                place_pirate_outpost(world, spawn_x, ground_y, enemies)

    carve_caves(world, width, height, start_y=height // 2, fill_prob=0.47, steps=4)

    # Spawn cave enemies on open cave floors
    for y in range(height // 2, height - 5):
        for x in range(5, width - 5):
            if world[y][x] == AIR and world[y + 1][x] in (DIRT_ID, STONE_ID, SAND_ID):
                if random.random() < 0.01:  # 1% chance per tile
                    enemies.append(Enemy(x * TILE, y * TILE, hp=3, shoot_speed=6))

    return world

# ---------------- Collision helpers ----------------
def get_nearby_blocks(rect):
    tiles = []
    start_x = max(0, rect.left // TILE - 2)
    end_x = min(WORLD_WIDTH - 1, rect.right // TILE + 2)
    start_y = max(0, rect.top // TILE - 2)
    end_y = min(WORLD_HEIGHT - 1, rect.bottom // TILE + 2)

    for ty in range(start_y, end_y + 1):
        for tx in range(start_x, end_x + 1):
            block = WORLD[ty][tx]
            if is_solid(block):
                tiles.append(pygame.Rect(tx * TILE, ty * TILE, TILE, TILE))
    return tiles

# ---------------- Player ----------------
class Player:
    def __init__(self, x, y):
        self.rect = pygame.Rect(x, y, TILE, TILE)
        self.vel_y = 0
        self.on_ground = False
        self.jump_count = 0  # double jump
        # progression stats
        self.bullet_strength = 1
        self.speed = BASE_MOVE_SPEED
        self.jump_force = BASE_JUMP_FORCE
        self.hp = 5
        self.max_hp = 5

    def move(self, keys):
        dx = 0
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            dx = -self.speed
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            dx = self.speed

        # Gravity
        self.vel_y += GRAVITY
        dy = self.vel_y

        # Horizontal collisions
        self.rect.x += dx
        for block in get_nearby_blocks(self.rect):
            if self.rect.colliderect(block):
                if dx > 0:
                    self.rect.right = block.left
                elif dx < 0:
                    self.rect.left = block.right

        # Vertical collisions
        self.rect.y += dy
        self.on_ground = False
        for block in get_nearby_blocks(self.rect):
            if self.rect.colliderect(block):
                if dy > 0:
                    self.rect.bottom = block.top
                    self.vel_y = 0
                    self.on_ground = True
                    self.jump_count = 0
                elif dy < 0:
                    self.rect.top = block.bottom
                    self.vel_y = 0

    def jump(self):
        if self.jump_count < 2:
            self.vel_y = self.jump_force
            self.jump_count += 1

# ---------------- Rendering ----------------
def draw_world(cam_x, cam_y):
    start_tx = max(0, cam_x // TILE)
    end_tx = min(WORLD_WIDTH - 1, (cam_x + WIDTH) // TILE + 1)
    start_ty = max(0, cam_y // TILE)
    end_ty = min(WORLD_HEIGHT - 1, (cam_y + HEIGHT) // TILE + 1)

    for ty in range(start_ty, end_ty + 1):
        for tx in range(start_tx, end_tx + 1):
            block = WORLD[ty][tx]
            if block == AIR:
                continue
            screen_x = tx * TILE - cam_x
            screen_y = ty * TILE - cam_y

            # thin decorations
            if block == DOOR_ID:
                pygame.draw.rect(screen, DOOR, pygame.Rect(screen_x + 8, screen_y, TILE - 16, TILE))
            elif block == LADDER_ID:
                pygame.draw.rect(screen, LADDER, pygame.Rect(screen_x + 12, screen_y, TILE - 24, TILE))
            elif block == TORCH_ID:
                pygame.draw.rect(screen, TORCH, pygame.Rect(screen_x + 14, screen_y + 8, TILE - 28, TILE - 20))
            else:
                color = {
                    GRASS_ID: GRASS,
                    DIRT_ID: DIRT,
                    STONE_ID: STONE,
                    SAND_ID: SAND,
                    WOOD_ID: WOOD,
                    LEAVES_ID: LEAVES,
                    CACTUS_ID: CACTUS,
                    FENCE_ID: FENCE,
                    BARREL_ID: BARREL,
                    FLAG_ID: FLAG
                }.get(block, BLACKNESS)
                pygame.draw.rect(screen, color, pygame.Rect(screen_x, screen_y, TILE, TILE))

def draw_player(player, cam_x, cam_y):
    pygame.draw.rect(
        screen,
        (255, 0, 0),
        pygame.Rect(player.rect.x - cam_x, player.rect.y - cam_y, player.rect.width, player.rect.height)
    )
    # player health bar
    bar_w = 80
    bar_h = 8
    ratio = player.hp / player.max_hp
    pygame.draw.rect(screen, (255,0,0), (10, 10, bar_w, bar_h))
    pygame.draw.rect(screen, (0,255,0), (10, 10, int(bar_w * ratio), bar_h))

# ---------------- Spawn helpers ----------------
def find_spawn_x():
    return WORLD_WIDTH // 2

def find_spawn_y(x):
    for y in range(WORLD_HEIGHT):
        if is_solid(WORLD[y][x]):
            return max(0, y - 3)
    return WORLD_HEIGHT // 2

# ---------------- UI ----------------
class Button:
    def __init__(self, text, x, y, width, height, color, hover_color, action=None):
        self.text = text
        self.rect = pygame.Rect(x, y, width, height)
        self.color = color
        self.hover_color = hover_color
        self.action = action
        self.hover = False

    def draw(self, surface):
        pygame.draw.rect(surface, self.hover_color if self.hover else self.color, self.rect)
        text = button_font.render(self.text, True, (0, 0, 0))
        text_rect = text.get_rect(center=self.rect.center)
        surface.blit(text, text_rect)

    def check_click(self, mouse_pos):
        if self.rect.collidepoint(mouse_pos) and self.action:
            self.action()

def start_game():
    play_game()

def quit_game():
    pygame.quit()
    sys.exit()

def main_menu():
    try:
        background_image_path = "C:/Users/mattw/OneDrive/Desktop/nrbg.jpg"
        background = pygame.image.load(background_image_path)
        background = pygame.transform.scale(background, (WIDTH, HEIGHT))
        screen.blit(background, (0, 0))
    except Exception:
        screen.fill(SKY)

    start_button = Button("Start Game", WIDTH // 2 - BUTTON_WIDTH // 2, HEIGHT // 2 - 100,
                          BUTTON_WIDTH, BUTTON_HEIGHT, BUTTON_COLOR, HOVER_COLOR, start_game)
    quit_button = Button("Quit", WIDTH // 2 - BUTTON_WIDTH // 2, HEIGHT // 2 + 100,
                         BUTTON_WIDTH, BUTTON_HEIGHT, BUTTON_COLOR, HOVER_COLOR, quit_game)

    clock = pygame.time.Clock()
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                quit_game()
            if event.type == pygame.MOUSEMOTION:
                start_button.hover = start_button.rect.collidepoint(event.pos)
                quit_button.hover = quit_button.rect.collidepoint(event.pos)
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                start_button.check_click(event.pos)
                quit_button.check_click(event.pos)

        start_button.draw(screen)
        quit_button.draw(screen)

        pygame.display.flip()
        clock.tick(FPS)

# ---------------- Game loop ----------------
def play_game():
    clock = pygame.time.Clock()
    enemies = []
    global WORLD
    WORLD = generate_world(WORLD_WIDTH, WORLD_HEIGHT, enemies)
    print("Enemies spawned:", len(enemies))  # debug

    spawn_x = find_spawn_x()
    spawn_y = find_spawn_y(spawn_x)
    player = Player(spawn_x * TILE, spawn_y * TILE)

    bullets = []
    cam_x, cam_y = 0, 0
    running = True
    while running:
        screen.fill(SKY)

        # --- Events ---
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                quit_game()
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_SPACE, pygame.K_w, pygame.K_UP):
                    player.jump()
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                # Bullet creation
                mx, my = event.pos
                bullets.append(
                    Bullet(
                        player.rect.centerx, player.rect.centery,
                        mx + cam_x, my + cam_y,
                        color=(0, 0, 0),
                        speed=9,
                        dmg=player.bullet_strength,
                        owner="player"
                    )
                )

        # --- Player movement ---
        keys = pygame.key.get_pressed()
        player.move(keys)

        # --- Bullet collision loop ---
        for b in bullets[:]:
            b.update(WORLD)

            # Player bullets hitting enemies
            if b.owner == "player":
                for e in enemies:
                    if e.alive and b.alive and e.rect.colliderect(b.rect):
                        e.hit(b.dmg)
                        b.alive = False
                        if not e.alive:
                            # reward player progression
                            player.bullet_strength += 1
                            player.speed += 0.4
                            player.jump_force -= 0.8
                            player.hp = min(player.max_hp, player.hp + 1)

            # Enemy bullets hitting player
            if b.owner == "enemy" and b.alive and player.rect.colliderect(b.rect):
                player.hp -= b.dmg
                b.alive = False
                if player.hp <= 0:
                    # simple respawn
                    player.hp = player.max_hp
                    player.rect.x = spawn_x * TILE
                    player.rect.y = spawn_y * TILE
                    player.vel_y = 0

            # Remove dead bullets
            if not b.alive:
                bullets.remove(b)

        # --- Enemy update loop ---
        for e in enemies:
            e.update(player, bullets)

        # --- Camera ---
        cam_x = max(0, min(player.rect.centerx - WIDTH // 2, WORLD_WIDTH * TILE - WIDTH))
        cam_y = max(0, min(player.rect.centery - HEIGHT // 2, WORLD_HEIGHT * TILE - HEIGHT))

        # --- Draw world ---
        draw_world(cam_x, cam_y)

        # --- Draw player ---
        draw_player(player, cam_x, cam_y)

        # --- Enemy draw loop ---
        for e in enemies:
            e.draw(cam_x, cam_y)

        # --- Draw bullets ---
        for b in bullets:
            b.draw(cam_x, cam_y)

        pygame.display.flip()
        clock.tick(FPS)


# ---------------- Entry ----------------
if __name__ == "__main__":
    main_menu()

