import pygame
import random
import math
import json
import os
import sys
from dataclasses import dataclass

pygame.init()

# ============================================================
# DUNGEON ESCAPE - FOREST EDITION
# ============================================================

WIDTH = 1100
HEIGHT = 720
FPS = 60
TILE = 32

GRAVITY = 0.62
MAX_FALL_SPEED = 15

SAVE_PATH = "savegame.json"
RECORD_PATH = "leaderboard.json"

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("DUNGEON ESCAPE")
clock = pygame.time.Clock()

FONT = pygame.font.SysFont("consolas", 19)
SMALL = pygame.font.SysFont("consolas", 14)
MEDIUM = pygame.font.SysFont("consolas", 27, bold=True)
BIG = pygame.font.SysFont("consolas", 52, bold=True)

WHITE = (240, 240, 240)
BLACK = (12, 16, 19)
GREEN = (80, 220, 110)
RED = (235, 65, 65)
BLUE = (70, 150, 255)
YELLOW = (255, 215, 70)
PURPLE = (180, 90, 255)
ORANGE = (255, 135, 45)
CYAN = (60, 220, 225)

DARK_GREEN = (20, 55, 35)
FOREST_GREEN = (35, 95, 48)
LIGHT_GREEN = (105, 165, 65)
GRASS_GREEN = (125, 185, 65)

SOIL = (105, 66, 42)
SOIL_DARK = (76, 45, 32)
SOIL_LIGHT = (145, 91, 55)

STONE = (100, 103, 108)
STONE_DARK = (65, 68, 75)

# ============================================================
# GENERAL FUNCTIONS
# ============================================================

def clamp(value, minimum, maximum):
    return max(minimum, min(value, maximum))


def distance(x1, y1, x2, y2):
    return math.hypot(x2 - x1, y2 - y1)


def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)
    except (OSError, ValueError, TypeError):
        return default


def save_json(path, data):
    try:
        temporary = path + ".tmp"

        with open(temporary, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=4)

        os.replace(temporary, path)

    except (OSError, TypeError):
        pass


def draw_text(surface, value, x, y, color=WHITE, font=FONT):
    image = font.render(str(value), True, color)
    surface.blit(image, (int(x), int(y)))


def centered_text(surface, value, y, color=WHITE, font=FONT):
    image = font.render(str(value), True, color)

    surface.blit(
        image,
        (WIDTH // 2 - image.get_width() // 2, y)
    )


def draw_panel(surface, rect, color=(20, 27, 30), alpha=225):
    panel = pygame.Surface(
        (rect.width, rect.height),
        pygame.SRCALPHA
    )

    panel.fill((*color, alpha))

    surface.blit(panel, rect.topleft)

    pygame.draw.rect(
        surface,
        (90, 105, 100),
        rect,
        1,
        border_radius=8
    )


def draw_bar(surface, x, y, width, height, value, maximum, color):
    pygame.draw.rect(
        surface,
        (35, 38, 42),
        (x, y, width, height),
        border_radius=4
    )

    if maximum <= 0:
        return

    ratio = clamp(value / maximum, 0, 1)

    pygame.draw.rect(
        surface,
        color,
        (x, y, int(width * ratio), height),
        border_radius=4
    )


def random_color(base, amount=15):
    return tuple(
        clamp(channel + random.randint(-amount, amount), 0, 255)
        for channel in base
    )


def create_surface(width, height, color=None):
    surface = pygame.Surface(
        (width, height),
        pygame.SRCALPHA
    )

    if color:
        surface.fill(color)

    return surface


# ============================================================
# PARTICLES
# ============================================================

class Particle:
    def __init__(
        self,
        x,
        y,
        color,
        count=10,
        speed=4,
        gravity=0.12,
        size=4
    ):
        self.items = []

        for _ in range(count):
            angle = random.random() * math.tau
            velocity = random.uniform(0.5, speed)

            self.items.append({
                "x": float(x),
                "y": float(y),
                "vx": math.cos(angle) * velocity,
                "vy": math.sin(angle) * velocity,
                "life": random.randint(18, 45),
                "maximum": 45,
                "color": color,
                "size": random.randint(2, size),
                "gravity": gravity
            })

    def update(self):
        for particle in self.items:
            particle["x"] += particle["vx"]
            particle["y"] += particle["vy"]

            particle["vy"] += particle["gravity"]

            particle["vx"] *= 0.98

            particle["life"] -= 1

        self.items = [
            particle
            for particle in self.items
            if particle["life"] > 0
        ]

    def draw(self, camera):
        for particle in self.items:
            x = int(particle["x"] - camera.x)
            y = int(particle["y"] - camera.y)

            size = particle["size"]

            pygame.draw.rect(
                screen,
                particle["color"],
                (x, y, size, size)
            )


class ParticleManager:
    def __init__(self):
        self.effects = []

    def add(self, x, y, color, count=10, speed=4, gravity=0.12):
        self.effects.append(
            Particle(
                x,
                y,
                color,
                count,
                speed,
                gravity
            )
        )

    def update(self):
        for effect in self.effects:
            effect.update()

        self.effects = [
            effect
            for effect in self.effects
            if effect.items
        ]

    def draw(self, camera):
        for effect in self.effects:
            effect.draw(camera)


# ============================================================
# CAMERA
# ============================================================

@dataclass
class Camera:
    x: float = 0
    y: float = 0
    shake: float = 0

    def follow(self, target, world_width, world_height):
        target_x = target.centerx - WIDTH // 2
        target_y = target.centery - HEIGHT // 2

        target_x = clamp(
            target_x,
            0,
            max(0, world_width - WIDTH)
        )

        target_y = clamp(
            target_y,
            0,
            max(0, world_height - HEIGHT)
        )

        self.x += (target_x - self.x) * 0.12
        self.y += (target_y - self.y) * 0.12

        if self.shake > 0:
            self.shake -= 1

    def apply(self, rect):
        offset_x = random.uniform(-self.shake, self.shake)
        offset_y = random.uniform(-self.shake, self.shake)

        return pygame.Rect(
            int(rect.x - self.x + offset_x),
            int(rect.y - self.y + offset_y),
            rect.width,
            rect.height
        )

    def position(self, x, y):
        return (
            int(x - self.x),
            int(y - self.y)
        )


# ============================================================
# PROCEDURAL GRAPHICS
# ============================================================

class Graphics:
    def __init__(self):
        self.tiles = {}
        self.trees = {}
        self.bushes = {}
        self.rocks = {}

        self.generate_tiles()
        self.generate_trees()
        self.generate_bushes()
        self.generate_rocks()

    def generate_tiles(self):
        for kind in ("grass", "dirt", "stone", "platform"):
            tile = create_surface(TILE, TILE)

            if kind == "grass":
                tile.fill(SOIL)

                pygame.draw.rect(
                    tile,
                    GRASS_GREEN,
                    (0, 0, TILE, 8)
                )

                pygame.draw.rect(
                    tile,
                    LIGHT_GREEN,
                    (0, 0, TILE, 3)
                )

                for x in range(0, TILE, 5):
                    pygame.draw.line(
                        tile,
                        random_color(GRASS_GREEN),
                        (x, 7),
                        (x + random.randint(-2, 2), 10),
                        2
                    )

                self.add_dirt_details(tile)

            elif kind == "dirt":
                tile.fill(SOIL)

                self.add_dirt_details(tile)

            elif kind == "stone":
                tile.fill(STONE)

                pygame.draw.rect(
                    tile,
                    STONE_DARK,
                    (0, 0, TILE, 3)
                )

                pygame.draw.line(
                    tile,
                    (130, 133, 140),
                    (3, 7),
                    (25, 7),
                    2
                )

                pygame.draw.line(
                    tile,
                    STONE_DARK,
                    (16, 0),
                    (16, 15),
                    2
                )

            elif kind == "platform":
                tile.fill((0, 0, 0, 0))

                pygame.draw.rect(
                    tile,
                    SOIL_DARK,
                    (0, 7, TILE, 25)
                )

                pygame.draw.rect(
                    tile,
                    GRASS_GREEN,
                    (0, 0, TILE, 9)
                )

                pygame.draw.line(
                    tile,
                    LIGHT_GREEN,
                    (0, 2),
                    (TILE, 2),
                    2
                )

                self.add_dirt_details(tile, 8)

            self.tiles[kind] = tile

    def add_dirt_details(self, surface, offset=0):
        for _ in range(12):
            x = random.randint(1, TILE - 4)
            y = random.randint(10 + offset, TILE - 4)

            radius = random.randint(1, 3)

            pygame.draw.circle(
                surface,
                random.choice(
                    [
                        SOIL_DARK,
                        SOIL_LIGHT,
                        (90, 55, 37),
                        (125, 77, 49)
                    ]
                ),
                (x, y),
                radius
            )

    def generate_trees(self):
        for size in ("large", "medium", "small"):
            dimensions = {
                "large": (120, 155),
                "medium": (85, 110),
                "small": (55, 70)
            }

            width, height = dimensions[size]

            tree = create_surface(width, height)

            trunk_width = max(8, width // 9)

            pygame.draw.polygon(
                tree,
                (105, 66, 38),
                [
                    (width // 2 - trunk_width // 2, height),
                    (width // 2 - trunk_width, height // 2),
                    (width // 2 - 3, height // 3),
                    (width // 2 + 3, height // 3),
                    (width // 2 + trunk_width, height // 2),
                    (width // 2 + trunk_width // 2, height)
                ]
            )

            pygame.draw.line(
                tree,
                (145, 95, 55),
                (width // 2, height // 2),
                (width // 2 - 10, height // 3),
                4
            )

            pygame.draw.line(
                tree,
                (145, 95, 55),
                (width // 2, height // 2),
                (width // 2 + 12, height // 3),
                4
            )

            for _ in range(30):
                x = random.randint(0, width)
                y = random.randint(0, height // 2 + 25)

                radius = random.randint(
                    max(5, width // 12),
                    max(8, width // 5)
                )

                color = random.choice(
                    [
                        (30, 95, 38),
                        (38, 115, 43),
                        (48, 135, 48),
                        (65, 150, 55),
                        (80, 155, 60)
                    ]
                )

                pygame.draw.circle(
                    tree,
                    color,
                    (x, y),
                    radius
                )

            self.trees[size] = tree

    def generate_bushes(self):
        for size, width, height in (
            ("large", 100, 55),
            ("medium", 65, 38),
            ("small", 38, 25)
        ):
            bush = create_surface(width, height)

            for _ in range(18):
                x = random.randint(5, width - 5)
                y = random.randint(5, height - 5)

                pygame.draw.circle(
                    bush,
                    random.choice(
                        [
                            (35, 100, 35),
                            (50, 125, 40),
                            (65, 145, 45),
                            (90, 155, 50)
                        ]
                    ),
                    (x, y),
                    random.randint(5, 12)
                )

            self.bushes[size] = bush

    def generate_rocks(self):
        for size, radius in (
            ("large", 26),
            ("medium", 17),
            ("small", 10)
        ):
            rock = create_surface(radius * 3, radius * 2)

            points = [
                (radius // 2, radius * 2 - 4),
                (radius // 3, radius),
                (radius, 3),
                (radius * 2, radius // 3),
                (radius * 3 - 3, radius),
                (radius * 3 - 5, radius * 2 - 4)
            ]

            pygame.draw.polygon(
                rock,
                (105, 110, 112),
                points
            )

            pygame.draw.polygon(
                rock,
                (155, 160, 158),
                [
                    points[0],
                    points[1],
                    points[2],
                    points[3],
                    points[4]
                ]
            )

            pygame.draw.line(
                rock,
                (75, 80, 82),
                points[2],
                points[4],
                2
            )

            self.rocks[size] = rock


GRAPHICS = Graphics()


# ============================================================
# WORLD TILES
# ============================================================

class Tile:
    def __init__(self, x, y, kind="grass"):
        self.rect = pygame.Rect(
            x,
            y,
            TILE,
            TILE
        )

        self.kind = kind

        self.solid = kind in (
            "grass",
            "dirt",
            "stone",
            "platform"
        )

    def draw(self, camera):
        rect = camera.apply(self.rect)

        if (
            rect.right < -TILE
            or rect.left > WIDTH + TILE
            or rect.bottom < -TILE
            or rect.top > HEIGHT + TILE
        ):
            return

        tile = GRAPHICS.tiles.get(self.kind)

        if tile:
            screen.blit(tile, rect)


# ============================================================
# DECORATIONS
# ============================================================

class Decoration:
    def __init__(self, x, y, kind, size="medium"):
        self.x = x
        self.y = y
        self.kind = kind
        self.size = size

        self.phase = random.random() * math.tau

    def draw(self, camera):
        x, y = camera.position(self.x, self.y)

        if (
            x < -200
            or x > WIDTH + 200
            or y < -200
            or y > HEIGHT + 200
        ):
            return

        if self.kind == "tree":
            image = GRAPHICS.trees[self.size]

            screen.blit(
                image,
                (
                    x - image.get_width() // 2,
                    y - image.get_height()
                )
            )

        elif self.kind == "bush":
            image = GRAPHICS.bushes[self.size]

            screen.blit(
                image,
                (
                    x - image.get_width() // 2,
                    y - image.get_height()
                )
            )

        elif self.kind == "rock":
            image = GRAPHICS.rocks[self.size]

            screen.blit(
                image,
                (
                    x - image.get_width() // 2,
                    y - image.get_height()
                )
            )

        elif self.kind == "mushroom":
            self.draw_mushroom(x, y)

        elif self.kind == "grass":
            self.draw_grass(x, y)

        elif self.kind == "stump":
            pygame.draw.rect(
                screen,
                (105, 65, 38),
                (x - 13, y - 15, 26, 17),
                border_radius=5
            )

            pygame.draw.ellipse(
                screen,
                (170, 115, 70),
                (x - 13, y - 19, 26, 9)
            )

            pygame.draw.ellipse(
                screen,
                (100, 65, 40),
                (x - 7, y - 17, 14, 5)
            )

    def draw_mushroom(self, x, y):
        pygame.draw.rect(
            screen,
            (235, 225, 190),
            (x - 3, y - 12, 6, 12)
        )

        pygame.draw.ellipse(
            screen,
            random.choice(
                [
                    (190, 55, 50),
                    (235, 80, 125),
                    (230, 150, 45)
                ]
            ),
            (x - 10, y - 19, 20, 12)
        )

        pygame.draw.circle(
            screen,
            WHITE,
            (x - 4, y - 14),
            2
        )

    def draw_grass(self, x, y):
        for offset in (-6, 0, 6):
            pygame.draw.line(
                screen,
                (90, 145, 55),
                (x + offset, y),
                (x + offset - 3, y - random.randint(5, 12)),
                2
            )


# ============================================================
# BACKGROUND
# ============================================================

class Background:
    def __init__(self):
        self.clouds = []

        for _ in range(12):
            self.clouds.append({
                "x": random.randint(0, WIDTH),
                "y": random.randint(45, 230),
                "speed": random.uniform(0.1, 0.4),
                "size": random.randint(25, 55)
            })

        self.mountains = []

        for i in range(10):
            self.mountains.append({
                "x": i * 250,
                "height": random.randint(100, 220),
                "width": random.randint(180, 300)
            })

    def update(self):
        for cloud in self.clouds:
            cloud["x"] -= cloud["speed"]

            if cloud["x"] < -120:
                cloud["x"] = WIDTH + 100

    def draw(self, camera, level):
        screen.fill((115, 180, 210))

        self.draw_sky()
        self.draw_clouds(camera)
        self.draw_mountains(camera)
        self.draw_far_forest(camera)
        self.draw_fog(camera)

    def draw_sky(self):
        for y in range(0, HEIGHT, 4):
            ratio = y / HEIGHT

            color = (
                int(105 - ratio * 35),
                int(175 - ratio * 40),
                int(220 - ratio * 45)
            )

            pygame.draw.rect(
                screen,
                color,
                (0, y, WIDTH, 4)
            )

    def draw_clouds(self, camera):
        for cloud in self.clouds:
            x = int(
                cloud["x"] - camera.x * 0.12
            ) % (WIDTH + 150)

            y = int(
                cloud["y"] - camera.y * 0.08
            )

            size = cloud["size"]

            pygame.draw.circle(
                screen,
                (225, 235, 230),
                (x, y),
                size
            )

            pygame.draw.circle(
                screen,
                (230, 240, 235),
                (x + size, y + 7),
                int(size * 0.8)
            )

            pygame.draw.circle(
                screen,
                (220, 235, 235),
                (x - size, y + 10),
                int(size * 0.7)
            )

    def draw_mountains(self, camera):
        for mountain in self.mountains:
            x = int(
                mountain["x"] - camera.x * 0.22
            )

            width = mountain["width"]
            height = mountain["height"]

            x %= WIDTH + 400
            x -= 200

            pygame.draw.polygon(
                screen,
                (85, 130, 130),
                [
                    (x - width // 2, 560),
                    (x, 560 - height),
                    (x + width // 2, 560)
                ]
            )

            pygame.draw.polygon(
                screen,
                (115, 155, 145),
                [
                    (x, 560 - height),
                    (x + 25, 560 - height + 45),
                    (x + width // 2, 560)
                ]
            )

    def draw_far_forest(self, camera):
        for i in range(20):
            x = int(
                i * 90 - camera.x * 0.38
            ) % (WIDTH + 100)

            y = 560

            pygame.draw.rect(
                screen,
                (65, 90, 55),
                (x - 5, y - 45, 10, 55)
            )

            pygame.draw.circle(
                screen,
                (45, 105, 65),
                (x, y - 60),
                32
            )

            pygame.draw.circle(
                screen,
                (55, 120, 65),
                (x - 18, y - 48),
                23
            )

    def draw_fog(self, camera):
        fog = pygame.Surface(
            (WIDTH, HEIGHT),
            pygame.SRCALPHA
        )

        fog.fill((210, 225, 215, 12))

        screen.blit(fog, (0, 0))


# ============================================================
# COINS
# ============================================================

class Coin:
    def __init__(self, x, y):
        self.rect = pygame.Rect(x, y, 20, 20)

        self.phase = random.random() * math.tau
        self.collected = False

    def update(self):
        pass

    def draw(self, camera):
        if self.collected:
            return

        rect = camera.apply(self.rect)

        bob = math.sin(
            pygame.time.get_ticks() / 180 + self.phase
        ) * 4

        x = rect.centerx
        y = int(rect.centery + bob)

        pygame.draw.ellipse(
            screen,
            (160, 100, 20),
            (x - 7, y - 10, 14, 20)
        )

        pygame.draw.ellipse(
            screen,
            YELLOW,
            (x - 6, y - 10, 12, 20)
        )

        pygame.draw.line(
            screen,
            (255, 245, 150),
            (x - 2, y - 6),
            (x - 2, y + 5),
            2
        )


# ============================================================
# PLAYER
# ============================================================

class Player:
    def __init__(self):
        self.rect = pygame.Rect(
            100,
            450,
            30,
            44
        )

        self.x = float(self.rect.x)
        self.y = float(self.rect.y)

        self.vx = 0
        self.vy = 0

        self.speed = 4.5
        self.jump_power = 13

        self.health = 5
        self.max_health = 5

        self.damage = 1

        self.facing = 1

        self.on_ground = False
        self.crouching = False

        self.invincible = 0
        self.attack_cooldown = 0

        self.animation = 0
        self.jump_bonus = 0

        self.coins = 0
        self.kills = 0

        self.attack_animation = 0

    def move_horizontal(self, tiles):
        self.x += self.vx

        self.rect.x = int(self.x)

        for tile in tiles:
            if not tile.solid:
                continue

            if self.rect.colliderect(tile.rect):
                if self.vx > 0:
                    self.rect.right = tile.rect.left

                elif self.vx < 0:
                    self.rect.left = tile.rect.right

                self.x = float(self.rect.x)

    def move_vertical(self, tiles):
        self.y += self.vy

        self.rect.y = int(self.y)

        self.on_ground = False

        for tile in tiles:
            if not tile.solid:
                continue

            if self.rect.colliderect(tile.rect):
                if self.vy > 0:
                    self.rect.bottom = tile.rect.top
                    self.on_ground = True

                elif self.vy < 0:
                    self.rect.top = tile.rect.bottom

                self.vy = 0

                self.y = float(self.rect.y)

    def update(self, keys, tiles):
        self.vx = 0

        self.crouching = False

        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.vx = -self.speed
            self.facing = -1

        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.vx = self.speed
            self.facing = 1

        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            self.crouching = True

        if self.crouching and self.on_ground:
            self.rect.height = 29

        else:
            self.rect.height = 44

        self.vy += GRAVITY

        self.vy = min(
            self.vy,
            MAX_FALL_SPEED
        )

        self.move_horizontal(tiles)
        self.move_vertical(tiles)

        if self.invincible > 0:
            self.invincible -= 1

        if self.attack_cooldown > 0:
            self.attack_cooldown -= 1

        if self.attack_animation > 0:
            self.attack_animation -= 1

        self.animation += 1

    def jump(self):
        if self.on_ground and not self.crouching:
            self.vy = -self.jump_power - self.jump_bonus
            self.on_ground = False

    def damage_player(self, amount=1):
        if self.invincible > 0:
            return False

        self.health -= amount

        self.invincible = 90

        self.vy = -5

        return True

    def heal(self, amount):
        self.health = min(
            self.max_health,
            self.health + amount
        )

    def draw(self, camera):
        rect = camera.apply(self.rect)

        if self.invincible > 0 and self.invincible % 10 < 5:
            return

        self.draw_shadow(rect)

        self.draw_body(rect)

        self.draw_head(rect)

        self.draw_legs(rect)

        if self.attack_animation > 0:
            self.draw_attack(rect)

    def draw_shadow(self, rect):
        pygame.draw.ellipse(
            screen,
            (20, 35, 25),
            (
                rect.x - 4,
                rect.bottom - 4,
                rect.width + 8,
                7
            )
        )

    def draw_body(self, rect):
        pygame.draw.rect(
            screen,
            (45, 75, 115),
            (
                rect.x + 4,
                rect.y + 16,
                rect.width - 8,
                rect.height - 21
            ),
            border_radius=5
        )

        pygame.draw.rect(
            screen,
            (70, 110, 160),
            (
                rect.x + 5,
                rect.y + 18,
                6,
                15
            )
        )

        pygame.draw.rect(
            screen,
            (95, 65, 40),
            (
                rect.x + 3,
                rect.y + 28,
                rect.width - 6,
                5
            )
        )

    def draw_head(self, rect):
        pygame.draw.ellipse(
            screen,
            (190, 145, 105),
            (
                rect.x + 5,
                rect.y + 1,
                20,
                21
            )
        )

        pygame.draw.rect(
            screen,
            (65, 45, 35),
            (
                rect.x + 5,
                rect.y + 1,
                20,
                7
            ),
            border_radius=4
        )

        eye_x = (
            rect.x + 19
            if self.facing > 0
            else rect.x + 9
        )

        pygame.draw.circle(
            screen,
            WHITE,
            (eye_x, rect.y + 12),
            3
        )

        pygame.draw.circle(
            screen,
            BLACK,
            (eye_x, rect.y + 12),
            1
        )

    def draw_legs(self, rect):
        movement = 0

        if abs(self.vx) > 0:
            movement = int(
                math.sin(self.animation * 0.25) * 4
            )

        pygame.draw.rect(
            screen,
            (45, 40, 38),
            (
                rect.x + 5,
                rect.bottom - 8,
                8,
                10 + movement
            ),
            border_radius=2
        )

        pygame.draw.rect(
            screen,
            (45, 40, 38),
            (
                rect.x + 17,
                rect.bottom - 8,
                8,
                10 - movement
            ),
            border_radius=2
        )

    def draw_attack(self, rect):
        direction = self.facing

        start_x = rect.centerx + direction * 10
        end_x = rect.centerx + direction * 42

        pygame.draw.line(
            screen,
            (210, 220, 225),
            (start_x, rect.centery),
            (end_x, rect.centery - 5),
            5
        )


# ============================================================
# PROJECTILES
# ============================================================

class Projectile:
    def __init__(self, x, y, vx, vy, kind, damage=1):
        self.x = float(x)
        self.y = float(y)

        self.vx = vx
        self.vy = vy

        self.kind = kind
        self.damage = damage

        self.rect = pygame.Rect(
            x,
            y,
            15,
            15
        )

        self.life = 180

    def update(self):
        self.x += self.vx
        self.y += self.vy

        self.rect.center = (
            int(self.x),
            int(self.y)
        )

        self.life -= 1

    def draw(self, camera):
        rect = camera.apply(self.rect)

        colors = {
            "magic": PURPLE,
            "arrow": (180, 145, 90),
            "fire": ORANGE,
            "poison": GREEN
        }

        color = colors.get(
            self.kind,
            WHITE
        )

        pygame.draw.circle(
            screen,
            color,
            rect.center,
            7
        )

        pygame.draw.circle(
            screen,
            WHITE,
            rect.center,
            3
        )


# ============================================================
# ENEMIES
# ============================================================

class Enemy:
    TYPES = (
        "slime",
        "archer",
        "mage",
        "poison",
        "jumper",
        "brute"
    )

    COLORS = {
        "slime": (75, 200, 75),
        "archer": (155, 110, 75),
        "mage": (155, 75, 210),
        "poison": (110, 190, 40),
        "jumper": (230, 135, 45),
        "brute": (145, 55, 55)
    }

    def __init__(self, x, y, kind, level):
        self.kind = kind

        sizes = {
            "slime": (32, 26),
            "archer": (30, 42),
            "mage": (32, 42),
            "poison": (32, 42),
            "jumper": (32, 38),
            "brute": (48, 52)
        }

        self.rect = pygame.Rect(
            x,
            y,
            *sizes[kind]
        )

        self.x = float(x)
        self.y = float(y)

        self.level = level

        self.health = 2 + level // 3
        self.max_health = self.health

        self.speed = 1.2 + level * 0.05

        self.direction = random.choice((-1, 1))

        self.timer = random.randint(60, 130)

        self.vy = 0

        self.points = 50 + level * 10

        self.dead = False

        self.animation = random.random() * 10

        self.start_x = x

        self.patrol_distance = random.randint(100, 220)

    def update(self, player, projectiles, clouds):
        self.timer -= 1

        self.animation += 0.08

        dx = player.rect.centerx - self.rect.centerx
        dy = player.rect.centery - self.rect.centery

        if self.kind == "slime":
            self.update_slime(dx)

        elif self.kind == "archer":
            self.update_archer(dx, player, projectiles)

        elif self.kind == "mage":
            self.update_mage(dx, player, projectiles)

        elif self.kind == "poison":
            self.update_poison(dx, clouds)

        elif self.kind == "jumper":
            self.update_jumper(dx)

        elif self.kind == "brute":
            self.update_brute(dx)

        self.rect.x = int(self.x)
        self.rect.y = int(self.y)

    def update_slime(self, dx):
        if abs(dx) < 400:
            self.direction = 1 if dx > 0 else -1

        self.x += self.direction * self.speed

        if (
            self.x > self.start_x + self.patrol_distance
            or self.x < self.start_x - self.patrol_distance
        ):
            self.direction *= -1

    def update_archer(self, dx, player, projectiles):
        if abs(dx) < 600 and self.timer <= 0:
            direction = 1 if dx > 0 else -1

            projectiles.append(
                Projectile(
                    self.rect.centerx,
                    self.rect.centery,
                    direction * 5,
                    0,
                    "arrow",
                    1
                )
            )

            self.timer = 120

        if abs(dx) < 180:
            self.x -= (1 if dx > 0 else -1) * self.speed

    def update_mage(self, dx, player, projectiles):
        if abs(dx) < 650 and self.timer <= 0:
            direction = 1 if dx > 0 else -1

            projectiles.append(
                Projectile(
                    self.rect.centerx,
                    self.rect.centery,
                    direction * 4,
                    random.uniform(-1.5, 1.5),
                    "fire",
                    2
                )
            )

            self.timer = 145

    def update_poison(self, dx, clouds):
        if abs(dx) < 420 and self.timer <= 0:
            clouds.append(
                PoisonCloud(
                    self.rect.centerx - 35,
                    self.rect.bottom - 10
                )
            )

            self.timer = 180

    def update_jumper(self, dx):
        if abs(dx) < 500:
            self.direction = 1 if dx > 0 else -1

            self.x += self.direction * self.speed * 1.5

            self.vy += GRAVITY

            self.y += self.vy

            if self.y >= 580:
                self.y = 580
                self.vy = 0

            elif self.vy == 0:
                self.vy = -11

    def update_brute(self, dx):
        if abs(dx) < 350:
            self.direction = 1 if dx > 0 else -1

            self.x += self.direction * self.speed * 0.5

    def draw(self, camera):
        rect = camera.apply(self.rect)

        self.draw_shadow(rect)

        self.draw_body(rect)

        self.draw_eyes(rect)

        self.draw_health(rect)

    def draw_shadow(self, rect):
        pygame.draw.ellipse(
            screen,
            (20, 30, 20),
            (
                rect.x - 4,
                rect.bottom - 3,
                rect.width + 8,
                6
            )
        )

    def draw_body(self, rect):
        color = self.COLORS[self.kind]

        if self.kind == "slime":
            bounce = int(
                abs(math.sin(self.animation)) * 5
            )

            pygame.draw.ellipse(
                screen,
                color,
                (
                    rect.x,
                    rect.y + bounce,
                    rect.width,
                    rect.height - bounce
                )
            )

            pygame.draw.ellipse(
                screen,
                random_color(color),
                (
                    rect.x + 7,
                    rect.y + 5 + bounce,
                    8,
                    5
                )
            )

        elif self.kind == "brute":
            pygame.draw.rect(
                screen,
                color,
                rect,
                border_radius=7
            )

            pygame.draw.rect(
                screen,
                (95, 40, 40),
                (
                    rect.x + 5,
                    rect.y + 20,
                    rect.width - 10,
                    8
                )
            )

        else:
            pygame.draw.rect(
                screen,
                color,
                rect,
                border_radius=5
            )

            pygame.draw.rect(
                screen,
                (45, 40, 40),
                (
                    rect.x + 5,
                    rect.bottom - 12,
                    rect.width - 10,
                    8
                )
            )

    def draw_eyes(self, rect):
        if self.kind == "slime":
            y = rect.y + 10
        else:
            y = rect.y + 12

        pygame.draw.circle(
            screen,
            WHITE,
            (rect.x + 9, y),
            4
        )

        pygame.draw.circle(
            screen,
            WHITE,
            (rect.right - 9, y),
            4
        )

        pygame.draw.circle(
            screen,
            BLACK,
            (rect.x + 9, y),
            2
        )

        pygame.draw.circle(
            screen,
            BLACK,
            (rect.right - 9, y),
            2
        )

    def draw_health(self, rect):
        pygame.draw.rect(
            screen,
            (45, 35, 35),
            (
                rect.x,
                rect.y - 9,
                rect.width,
                5
            )
        )

        draw_bar(
            screen,
            rect.x,
            rect.y - 9,
            rect.width,
            5,
            self.health,
            self.max_health,
            RED
        )


# ============================================================
# POISON CLOUD
# ============================================================

class PoisonCloud:
    def __init__(self, x, y):
        self.rect = pygame.Rect(
            x,
            y,
            75,
            28
        )

        self.timer = 240
        self.animation = 0

    def update(self):
        self.timer -= 1
        self.animation += 1

    def draw(self, camera):
        rect = camera.apply(self.rect)

        if self.timer < 50 and self.timer % 8 < 4:
            return

        pygame.draw.ellipse(
            screen,
            (70, 155, 35),
            rect
        )

        pygame.draw.circle(
            screen,
            (100, 200, 45),
            (rect.x + 20, rect.y + 8),
            12
        )

        pygame.draw.circle(
            screen,
            (125, 225, 60),
            (rect.x + 45, rect.y + 5),
            13
        )


# ============================================================
# ABILITIES
# ============================================================

class Ability:
    DATA = [
        ("STRONG ATTACK", "Increase weapon damage", 100, "damage"),
        ("FAST MOVEMENT", "Increase movement speed", 80, "speed"),
        ("EXTRA HEALTH", "Increase maximum health", 120, "health"),
        ("HIGH JUMP", "Increase jump power", 90, "jump"),
        ("QUICK ATTACK", "Reduce attack cooldown", 110, "attack"),
        ("COIN BONUS", "Receive 10 coins", 70, "coins"),
        ("SHIELD", "Temporary protection", 130, "shield"),
        ("VITALITY", "Restore some health", 85, "heal"),
        ("POWER JUMP", "Improve air mobility", 115, "air"),
        ("BERSERKER", "Increase damage and speed", 180, "berserk")
    ]

    @classmethod
    def choices(cls):
        return random.sample(cls.DATA, 3)

    @staticmethod
    def apply(player, ability):
        name, description, cost, kind = ability

        if kind == "damage":
            player.damage += 1

        elif kind == "speed":
            player.speed += 0.7

        elif kind == "health":
            player.max_health += 1
            player.health += 1

        elif kind == "jump":
            player.jump_bonus += 2

        elif kind == "attack":
            player.attack_cooldown = 0

        elif kind == "coins":
            player.coins += 10

        elif kind == "shield":
            player.invincible = max(
                player.invincible,
                180
            )

        elif kind == "heal":
            player.heal(2)

        elif kind == "air":
            player.jump_power += 1

        elif kind == "berserk":
            player.damage += 1
            player.speed += 0.5


# ============================================================
# LEVEL GENERATOR
# ============================================================

class Level:
    def __init__(self, number):
        self.number = number

        self.width = 4200 + number * 500
        self.height = 900

        self.tiles = []
        self.decorations = []
        self.enemies = []
        self.coins = []

        self.projectiles = []
        self.clouds = []

        self.particles = ParticleManager()

        self.key = pygame.Rect(
            self.width - 480,
            530,
            28,
            28
        )

        self.exit = pygame.Rect(
            self.width - 130,
            500,
            65,
            120
        )

        self.checkpoints = []

        self.generate()

    def generate(self):
        self.generate_ground()

        self.generate_platforms()

        self.generate_underground()

        self.generate_decoration()

        self.generate_coins()

        self.generate_enemies()

        self.generate_checkpoints()

    def generate_ground(self):
        for x in range(
            0,
            self.width,
            TILE
        ):
            self.tiles.append(
                Tile(
                    x,
                    620,
                    "grass"
                )
            )

            self.tiles.append(
                Tile(
                    x,
                    652,
                    "dirt"
                )
            )

            self.tiles.append(
                Tile(
                    x,
                    684,
                    "dirt"
                )
            )

    def generate_platforms(self):
        sections = 20 + self.number * 2

        for _ in range(sections):
            x = random.randint(
                250,
                self.width - 450
            )

            y = random.randint(
                330,
                520
            )

            length = random.randint(3, 7)

            for part in range(length):
                self.tiles.append(
                    Tile(
                        x + part * TILE,
                        y,
                        "platform"
                    )
                )

            if random.random() < 0.4:
                self.decorations.append(
                    Decoration(
                        x + length * TILE // 2,
                        y,
                        "bush",
                        "small"
                    )
                )

    def generate_underground(self):
        for x in range(
            0,
            self.width,
            TILE
        ):
            if random.random() < 0.03:
                continue

            self.tiles.append(
                Tile(
                    x,
                    716,
                    "dirt"
                )
            )

    def generate_decoration(self):
        for _ in range(self.width // 110):
            x = random.randint(
                30,
                self.width - 30
            )

            kind = random.choices(
                [
                    "tree",
                    "bush",
                    "rock",
                    "mushroom",
                    "grass",
                    "stump"
                ],
                weights=[
                    25,
                    20,
                    15,
                    15,
                    20,
                    5
                ]
            )[0]

            size = random.choice(
                [
                    "small",
                    "medium",
                    "large"
                ]
            )

            if kind == "tree":
                self.decorations.append(
                    Decoration(
                        x,
                        620,
                        kind,
                        size
                    )
                )

            elif kind == "bush":
                self.decorations.append(
                    Decoration(
                        x,
                        620,
                        kind,
                        size
                    )
                )

            elif kind == "rock":
                self.decorations.append(
                    Decoration(
                        x,
                        620,
                        kind,
                        size
                    )
                )

            else:
                self.decorations.append(
                    Decoration(
                        x,
                        620,
                        kind,
                        "small"
                    )
                )

        self.generate_special_decorations()

    def generate_special_decorations(self):
        for _ in range(15):
            x = random.randint(
                100,
                self.width - 200
            )

            self.decorations.append(
                Decoration(
                    x,
                    620,
                    "mushroom",
                    "small"
                )
            )

        for _ in range(12):
            x = random.randint(
                100,
                self.width - 200
            )

            self.decorations.append(
                Decoration(
                    x,
                    620,
                    "rock",
                    random.choice(
                        ["small", "medium"]
                    )
                )
            )

    def generate_coins(self):
        amount = 25 + self.number * 5

        for _ in range(amount):
            x = random.randint(
                180,
                self.width - 220
            )

            y = random.choice(
                [
                    430,
                    470,
                    510,
                    550,
                    570
                ]
            )

            self.coins.append(
                Coin(x, y)
            )

    def generate_enemies(self):
        amount = 10 + self.number * 3

        for _ in range(amount):
            x = random.randint(
                500,
                self.width - 300
            )

            kind = random.choice(
                Enemy.TYPES
            )

            self.enemies.append(
                Enemy(
                    x,
                    580,
                    kind,
                    self.number
                )
            )

    def generate_checkpoints(self):
        for x in range(
            1200,
            self.width - 700,
            1100
        ):
            self.checkpoints.append(
                pygame.Rect(
                    x,
                    540,
                    24,
                    80
                )
            )

    def draw(self, camera):
        self.draw_tiles(camera)

        self.draw_decorations(camera)

        self.draw_coins(camera)

        self.draw_checkpoints(camera)

    def draw_tiles(self, camera):
        for tile in self.tiles:
            tile.draw(camera)

    def draw_decorations(self, camera):
        for decoration in self.decorations:
            decoration.draw(camera)

    def draw_coins(self, camera):
        for coin in self.coins:
            coin.draw(camera)

    def draw_checkpoints(self, camera):
        for checkpoint in self.checkpoints:
            rect = camera.apply(checkpoint)

            pygame.draw.rect(
                screen,
                (100, 70, 40),
                (rect.x + 8, rect.y, 7, rect.height)
            )

            pygame.draw.polygon(
                screen,
                YELLOW,
                [
                    (rect.x + 15, rect.y),
                    (rect.x + 45, rect.y + 10),
                    (rect.x + 15, rect.y + 25)
                ]
            )


# ============================================================
# HUD
# ============================================================

class HUD:
    def draw(self, game):
        pygame.draw.rect(
            screen,
            (15, 21, 25),
            (0, 0, WIDTH, 75)
        )

        pygame.draw.line(
            screen,
            (80, 95, 85),
            (0, 74),
            (WIDTH, 74),
            1
        )

        draw_text(
            screen,
            f"LEVEL {game.level.number}",
            20,
            10,
            YELLOW
        )

        draw_text(
            screen,
            f"SCORE {game.score}",
            210,
            10,
            GREEN
        )

        draw_text(
            screen,
            f"COINS {game.player.coins}",
            390,
            10,
            YELLOW
        )

        draw_text(
            screen,
            f"KILLS {game.player.kills}",
            570,
            10,
            ORANGE
        )

        draw_text(
            screen,
            f"HP {game.player.health}/{game.player.max_health}",
            790,
            10,
            RED
        )

        draw_bar(
            screen,
            790,
            38,
            150,
            8,
            game.player.health,
            game.player.max_health,
            RED
        )

        draw_text(
            screen,
            "A/D MOVE",
            20,
            46,
            WHITE,
            SMALL
        )

        draw_text(
            screen,
            "SPACE JUMP",
            140,
            46,
            WHITE,
            SMALL
        )

        draw_text(
            screen,
            "X ATTACK",
            275,
            46,
            WHITE,
            SMALL
        )

        draw_text(
            screen,
            "ESC MENU",
            395,
            46,
            WHITE,
            SMALL
        )

        draw_text(
            screen,
            "R RESTART",
            515,
            46,
            WHITE,
            SMALL
        )


# ============================================================
# MENUS
# ============================================================

class Menu:
    def draw_background(self, background):
        background.draw(
            Camera(),
            None
        )

    def draw(self):
        overlay = create_surface(
            WIDTH,
            HEIGHT,
            (5, 12, 15, 185)
        )

        screen.blit(
            overlay,
            (0, 0)
        )

        pygame.draw.rect(
            screen,
            (30, 45, 40),
            (260, 145, 580, 400),
            border_radius=15
        )

        pygame.draw.rect(
            screen,
            (110, 140, 95),
            (260, 145, 580, 400),
            2,
            border_radius=15
        )

        centered_text(
            screen,
            "DUNGEON ESCAPE",
            195,
            YELLOW,
            BIG
        )

        centered_text(
            screen,
            "FOREST EDITION",
            265,
            GREEN,
            MEDIUM
        )

        centered_text(
            screen,
            "ENTER  -  START GAME",
            365,
            WHITE
        )

        centered_text(
            screen,
            "ESC  -  EXIT",
            420,
            WHITE
        )

        centered_text(
            screen,
            "A/D: MOVE     SPACE: JUMP     X: ATTACK",
            485,
            (170, 185, 170),
            SMALL
        )


class AbilityMenu:
    def draw(self, game):
        overlay = create_surface(
            WIDTH,
            HEIGHT,
            (5, 10, 15, 230)
        )

        screen.blit(
            overlay,
            (0, 0)
        )

        centered_text(
            screen,
            "CHOOSE YOUR ABILITY",
            90,
            PURPLE,
            BIG
        )

        centered_text(
            screen,
            f"AVAILABLE SCORE: {game.score}",
            165,
            YELLOW
        )

        for index, ability in enumerate(game.abilities):
            name, description, cost, kind = ability

            y = 230 + index * 110

            rect = pygame.Rect(
                185,
                y,
                730,
                85
            )

            pygame.draw.rect(
                screen,
                (30, 42, 48),
                rect,
                border_radius=10
            )

            pygame.draw.rect(
                screen,
                PURPLE,
                (rect.x, rect.y, 6, rect.height),
                border_radius=5
            )

            draw_text(
                screen,
                f"{index + 1}. {name}",
                rect.x + 25,
                rect.y + 10,
                WHITE,
                MEDIUM
            )

            draw_text(
                screen,
                description,
                rect.x + 25,
                rect.y + 52,
                BLUE,
                SMALL
            )

            draw_text(
                screen,
                f"{cost} POINTS",
                rect.right - 160,
                rect.y + 30,
                YELLOW
            )

        centered_text(
            screen,
            "0 - SKIP",
            585,
            WHITE
        )


class GameOver:
    def draw(self, game):
        overlay = create_surface(
            WIDTH,
            HEIGHT,
            (0, 0, 0, 225)
        )

        screen.blit(
            overlay,
            (0, 0)
        )

        centered_text(
            screen,
            "GAME OVER",
            180,
            RED,
            BIG
        )

        centered_text(
            screen,
            f"FINAL SCORE: {game.score}",
            285,
            YELLOW,
            MEDIUM
        )

        centered_text(
            screen,
            f"LEVEL REACHED: {game.level.number}",
            340,
            WHITE
        )

        centered_text(
            screen,
            f"COINS COLLECTED: {game.player.coins}",
            385,
            YELLOW
        )

        centered_text(
            screen,
            "ENTER - RESTART",
            465,
            GREEN
        )

        centered_text(
            screen,
            "ESC - EXIT",
            515,
            WHITE
        )


# ============================================================
# GAME
# ============================================================

class Game:
    def __init__(self):
        self.player = Player()

        self.level = Level(1)

        self.camera = Camera()

        self.background = Background()

        self.hud = HUD()

        self.menu = Menu()

        self.ability_menu = AbilityMenu()

        self.game_over_menu = GameOver()

        self.state = "menu"

        self.score = 0

        self.has_key = False

        self.abilities = Ability.choices()

        self.records = load_json(
            RECORD_PATH,
            []
        )

        self.best = load_json(
            SAVE_PATH,
            {
                "best_score": 0,
                "best_level": 1,
                "total_coins": 0
            }
        )

        self.message = ""

        self.message_timer = 0

        self.checkpoint_x = 100

        self.level_time = 0

        self.pause_state = False

    # --------------------------------------------------------
    # START
    # --------------------------------------------------------

    def start(self):
        self.state = "ability"

        self.abilities = Ability.choices()

    # --------------------------------------------------------
    # RESTART
    # --------------------------------------------------------

    def restart(self):
        self.__init__()

        self.state = "ability"

    # --------------------------------------------------------
    # NEXT LEVEL
    # --------------------------------------------------------

    def start_level(self):
        self.level = Level(
            self.level.number + 1
        )

        self.player.rect.x = 100
        self.player.rect.y = 450

        self.player.x = float(
            self.player.rect.x
        )

        self.player.y = float(
            self.player.rect.y
        )

        self.player.vx = 0
        self.player.vy = 0

        self.has_key = False

        self.abilities = Ability.choices()

        self.checkpoint_x = 100

        self.camera.x = 0

        self.state = "ability"

        self.message = "NEW LEVEL"

        self.message_timer = 120

    # --------------------------------------------------------
    # RECORDS
    # --------------------------------------------------------

    def save_record(self):
        record = {
            "score": self.score,
            "level": self.level.number,
            "coins": self.player.coins,
            "kills": self.player.kills
        }

        self.records.append(record)

        self.records.sort(
            key=lambda item: item["score"],
            reverse=True
        )

        self.records = self.records[:20]

        save_json(
            RECORD_PATH,
            self.records
        )

        self.best["best_score"] = max(
            self.best.get("best_score", 0),
            self.score
        )

        self.best["best_level"] = max(
            self.best.get("best_level", 1),
            self.level.number
        )

        self.best["total_coins"] = (
            self.best.get("total_coins", 0)
            + self.player.coins
        )

        save_json(
            SAVE_PATH,
            self.best
        )

    # --------------------------------------------------------
    # ATTACK
    # --------------------------------------------------------

    def shoot(self):
        if self.player.attack_cooldown > 0:
            return

        self.player.attack_cooldown = 20

        self.player.attack_animation = 10

        direction = self.player.facing

        self.level.projectiles.append(
            Projectile(
                self.player.rect.centerx + direction * 15,
                self.player.rect.centery,
                direction * 9,
                0,
                "magic",
                self.player.damage
            )
        )

    # --------------------------------------------------------
    # PROJECTILES
    # --------------------------------------------------------

    def update_projectiles(self):
        for projectile in self.level.projectiles:
            projectile.update()

            if projectile.kind != "magic":
                if projectile.rect.colliderect(
                    self.player.rect
                ):
                    if self.player.damage_player(
                        projectile.damage
                    ):
                        self.camera.shake = 5

                    projectile.life = 0

            else:
                for enemy in self.level.enemies:
                    if enemy.dead:
                        continue

                    if projectile.rect.colliderect(
                        enemy.rect
                    ):
                        enemy.health -= projectile.damage

                        projectile.life = 0

                        self.level.particles.add(
                            enemy.rect.centerx,
                            enemy.rect.centery,
                            PURPLE,
                            8
                        )

                        if enemy.health <= 0:
                            self.kill_enemy(enemy)

                        break

        self.level.projectiles = [
            projectile
            for projectile in self.level.projectiles
            if (
                projectile.life > 0
                and -100 < projectile.x < self.level.width + 100
                and -100 < projectile.y < self.level.height + 100
            )
        ]

    # --------------------------------------------------------
    # KILL ENEMY
    # --------------------------------------------------------

    def kill_enemy(self, enemy):
        if enemy.dead:
            return

        enemy.dead = True

        self.score += enemy.points

        self.player.kills += 1

        self.level.particles.add(
            enemy.rect.centerx,
            enemy.rect.centery,
            Enemy.COLORS[enemy.kind],
            18,
            5
        )

        if random.random() < 0.35:
            self.level.coins.append(
                Coin(
                    enemy.rect.centerx,
                    enemy.rect.centery
                )
            )

    # --------------------------------------------------------
    # CLOUDS
    # --------------------------------------------------------

    def update_clouds(self):
        for cloud in self.level.clouds:
            cloud.update()

            if cloud.rect.colliderect(
                self.player.rect
            ):
                self.player.damage_player()

        self.level.clouds = [
            cloud
            for cloud in self.level.clouds
            if cloud.timer > 0
        ]

    # --------------------------------------------------------
    # ENEMIES
    # --------------------------------------------------------

    def update_enemies(self):
        for enemy in self.level.enemies:
            if enemy.dead:
                continue

            enemy.update(
                self.player,
                self.level.projectiles,
                self.level.clouds
            )

            if enemy.rect.colliderect(
                self.player.rect
            ):
                if self.player.damage_player():
                    self.camera.shake = 6

        self.level.enemies = [
            enemy
            for enemy in self.level.enemies
            if not enemy.dead
        ]

    # --------------------------------------------------------
    # COINS
    # --------------------------------------------------------

    def update_coins(self):
        for coin in self.level.coins[:]:
            if coin.rect.colliderect(
                self.player.rect
            ):
                self.level.coins.remove(coin)

                self.score += 10

                self.player.coins += 1

                self.level.particles.add(
                    coin.rect.centerx,
                    coin.rect.centery,
                    YELLOW,
                    8
                )

    # --------------------------------------------------------
    # KEY
    # --------------------------------------------------------

    def update_key(self):
        if self.has_key:
            return

        if self.level.key.colliderect(
            self.player.rect
        ):
            self.has_key = True

            self.score += 100

            self.message = "KEY COLLECTED"

            self.message_timer = 120

            self.level.particles.add(
                self.level.key.centerx,
                self.level.key.centery,
                YELLOW,
                20
            )

    # --------------------------------------------------------
    # EXIT
    # --------------------------------------------------------

    def update_exit(self):
        if not self.has_key:
            return

        if self.level.exit.colliderect(
            self.player.rect
        ):
            self.score += 250

            self.start_level()

    # --------------------------------------------------------
    # CHECKPOINT
    # --------------------------------------------------------

    def update_checkpoints(self):
        for checkpoint in self.level.checkpoints:
            if checkpoint.colliderect(
                self.player.rect
            ):
                if checkpoint.x > self.checkpoint_x:
                    self.checkpoint_x = checkpoint.x

                    self.message = "CHECKPOINT SAVED"

                    self.message_timer = 100

                    self.score += 25

    # --------------------------------------------------------
    # PARTICLES
    # --------------------------------------------------------

    def update_particles(self):
        self.level.particles.update()

    # --------------------------------------------------------
    # GAME UPDATE
    # --------------------------------------------------------

    def update(self):
        if self.state != "playing":
            return

        keys = pygame.key.get_pressed()

        self.level_time += 1

        self.player.update(
            keys,
            self.level.tiles
        )

        if (
            keys[pygame.K_SPACE]
            or keys[pygame.K_w]
            or keys[pygame.K_UP]
        ):
            if self.player.on_ground:
                self.player.jump()

        if keys[pygame.K_x] or keys[pygame.K_j]:
            self.shoot()

        self.background.update()

        self.update_enemies()

        self.update_projectiles()

        self.update_clouds()

        self.update_coins()

        self.update_key()

        self.update_exit()

        self.update_checkpoints()

        self.update_particles()

        self.camera.follow(
            self.player.rect,
            self.level.width,
            self.level.height
        )

        if self.message_timer > 0:
            self.message_timer -= 1

        if self.player.rect.top > self.level.height:
            self.player.health = 0

        if self.player.health <= 0:
            self.save_record()

            self.state = "lost"

    # --------------------------------------------------------
    # BACKGROUND DRAW
    # --------------------------------------------------------

    def draw_background(self):
        self.background.draw(
            self.camera,
            self.level
        )

    # --------------------------------------------------------
    # KEY DRAW
    # --------------------------------------------------------

    def draw_key(self):
        if self.has_key:
            return

        rect = self.camera.apply(
            self.level.key
        )

        pygame.draw.circle(
            screen,
            YELLOW,
            (rect.centerx, rect.centery - 5),
            9,
            4
        )

        pygame.draw.rect(
            screen,
            YELLOW,
            (
                rect.centerx - 2,
                rect.centery,
                5,
                15
            )
        )

        pygame.draw.rect(
            screen,
            ORANGE,
            (
                rect.centerx + 2,
                rect.centery + 7,
                8,
                3
            )
        )

    # --------------------------------------------------------
    # EXIT DRAW
    # --------------------------------------------------------

    def draw_exit(self):
        rect = self.camera.apply(
            self.level.exit
        )

        color = GREEN if self.has_key else RED

        pygame.draw.rect(
            screen,
            (55, 40, 30),
            rect,
            border_radius=5
        )

        pygame.draw.rect(
            screen,
            color,
            rect,
            4,
            border_radius=5
        )

        pygame.draw.rect(
            screen,
            (25, 30, 32),
            (
                rect.x + 9,
                rect.y + 10,
                rect.width - 18,
                rect.height - 10
            ),
            border_radius=4
        )

        pygame.draw.circle(
            screen,
            YELLOW,
            (
                rect.centerx + 10,
                rect.centery
            ),
            4
        )

        if self.has_key:
            pygame.draw.circle(
                screen,
                GREEN,
                (
                    rect.centerx,
                    rect.y - 15
                ),
                8
            )

    # --------------------------------------------------------
    # WORLD DRAW
    # --------------------------------------------------------

    def draw_world(self):
        self.draw_background()

        self.level.draw(
            self.camera
        )

        self.draw_key()

        self.draw_exit()

        for cloud in self.level.clouds:
            cloud.draw(self.camera)

        for projectile in self.level.projectiles:
            projectile.draw(self.camera)

        for enemy in self.level.enemies:
            enemy.draw(self.camera)

        self.level.particles.draw(
            self.camera
        )

        self.player.draw(
            self.camera
        )

        self.hud.draw(self)

        if self.has_key:
            draw_panel(
                screen,
                pygame.Rect(
                    WIDTH // 2 - 190,
                    85,
                    380,
                    36
                ),
                (20, 70, 35),
                220
            )

            centered_text(
                screen,
                "KEY FOUND - REACH THE EXIT",
                93,
                GREEN,
                SMALL
            )

        if self.message_timer > 0:
            draw_panel(
                screen,
                pygame.Rect(
                    WIDTH // 2 - 140,
                    145,
                    280,
                    45
                )
            )

            centered_text(
                screen,
                self.message,
                157,
                YELLOW
            )

    # --------------------------------------------------------
    # MAIN DRAW
    # --------------------------------------------------------

    def draw(self):
        if self.state == "menu":
            self.draw_background()

            self.menu.draw()

        elif self.state == "ability":
            self.draw_world()

            self.ability_menu.draw(self)

        elif self.state == "playing":
            self.draw_world()

        elif self.state == "lost":
            self.draw_world()

            self.game_over_menu.draw(self)

        pygame.display.flip()

    # --------------------------------------------------------
    # EVENTS
    # --------------------------------------------------------

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:

            if self.state == "menu":
                self.handle_menu_event(event)

            elif self.state == "ability":
                self.handle_ability_event(event)

            elif self.state == "playing":
                self.handle_playing_event(event)

            elif self.state == "lost":
                self.handle_game_over_event(event)

    # --------------------------------------------------------
    # MENU EVENTS
    # --------------------------------------------------------

    def handle_menu_event(self, event):
        if event.key == pygame.K_RETURN:
            self.start()

        elif event.key == pygame.K_ESCAPE:
            pygame.quit()
            sys.exit()

    # --------------------------------------------------------
    # ABILITY EVENTS
    # --------------------------------------------------------

    def handle_ability_event(self, event):
        if event.key in (
            pygame.K_1,
            pygame.K_2,
            pygame.K_3
        ):
            index = event.key - pygame.K_1

            ability = self.abilities[index]

            if self.score >= ability[2]:
                self.score -= ability[2]

                Ability.apply(
                    self.player,
                    ability
                )

            self.state = "playing"

        elif event.key == pygame.K_0:
            self.state = "playing"

        elif event.key == pygame.K_ESCAPE:
            self.state = "menu"

    # --------------------------------------------------------
    # PLAYING EVENTS
    # --------------------------------------------------------

    def handle_playing_event(self, event):
        if event.key == pygame.K_ESCAPE:
            self.state = "menu"

        elif event.key == pygame.K_SPACE:
            self.player.jump()

        elif event.key == pygame.K_r:
            self.reset_current_level()

        elif event.key in (
            pygame.K_x,
            pygame.K_j
        ):
            self.shoot()

    # --------------------------------------------------------
    # RESET CURRENT LEVEL
    # --------------------------------------------------------

    def reset_current_level(self):
        self.level = Level(
            self.level.number
        )

        self.player.rect.x = self.checkpoint_x

        self.player.rect.y = 450

        self.player.x = float(
            self.player.rect.x
        )

        self.player.y = float(
            self.player.rect.y
        )

        self.player.vx = 0
        self.player.vy = 0

        self.has_key = False

    # --------------------------------------------------------
    # GAME OVER EVENTS
    # --------------------------------------------------------

    def handle_game_over_event(self, event):
        if event.key == pygame.K_RETURN:
            self.restart()

        elif event.key == pygame.K_ESCAPE:
            pygame.quit()
            sys.exit()

    # --------------------------------------------------------
    # MAIN LOOP
    # --------------------------------------------------------

    def run(self):
        running = True

        while running:
            clock.tick(FPS)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

                self.handle_event(event)

            self.update()

            self.draw()

        pygame.quit()
        sys.exit()


# ============================================================
# INITIALIZATION
# ============================================================

def main():
    os.makedirs(
        "assets",
        exist_ok=True
    )

    game = Game()

    game.run()


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":
    main()