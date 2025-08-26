import pygame
import os

TILE_SIZE = 96
MAP_WIDTH = 13
MAP_HEIGHT = 7
HEADER_HEIGHT = 100
SAND_COLOR = (245, 222, 179)

class MapManager:
    def __init__(self, is_big_map=False):
        self.is_big_map = is_big_map

        self.images = {
            "entrance": self.load_image("entrance.png"),
            "exit": self.load_image("exit.png"),
            "bush": self.load_image("bush.png"),
            "tree": self.load_image("tree.png"),
            "grass": self.load_image("grass.png"),
            "water": self.load_image("water.png"),
            "tent": self.load_image("tent.png"),
            "jeep": self.load_image("jeep.png"),
            "hills": self.load_image("hills.png"),
            "river": self.load_image("river.png"),
        }

        if is_big_map:
            self.road_path = [
                *[(x, 0) for x in range(40)],  
                *[(39, y) for y in range(1, 25)]  
            ]

            self.decorations = [
                {"type": "entrance", "pos": (0, 0)},
                {"type": "exit", "pos": (39, 24)},

                # Bushes
                {"type": "bush", "pos": (5, 5)},
                {"type": "bush", "pos": (15, 8)},
                {"type": "bush", "pos": (25, 12)},
                {"type": "bush", "pos": (35, 16)},

                # Trees
                {"type": "tree", "pos": (10, 6)},
                {"type": "tree", "pos": (20, 10)},
                {"type": "tree", "pos": (30, 14)},
                {"type": "tree", "pos": (40, 18)},

                # Grass
                {"type": "grass", "pos": (8, 18)},
                {"type": "grass", "pos": (18, 22)},
                {"type": "grass", "pos": (28, 26)},
                {"type": "grass", "pos": (38, 30)},

                # Water
                {"type": "water", "pos": (12, 25)},
                {"type": "water", "pos": (22, 28)},
                {"type": "water", "pos": (32, 31)},
                {"type": "water", "pos": (42, 34)},

                # Hills Group 1
                {"type": "hills", "pos": (10, 20)},
                {"type": "hills", "pos": (11, 20)},
                {"type": "hills", "pos": (12, 20)},
                {"type": "hills", "pos": (10, 21)},
                {"type": "hills", "pos": (11, 21)},
                {"type": "hills", "pos": (12, 21)},
                {"type": "hills", "pos": (11, 22)},

                # Hills Group 2
                {"type": "hills", "pos": (35, 10)},
                {"type": "hills", "pos": (36, 10)},
                {"type": "hills", "pos": (37, 10)},
                {"type": "hills", "pos": (35, 11)},
                {"type": "hills", "pos": (36, 11)},
                {"type": "hills", "pos": (37, 11)},
                {"type": "hills", "pos": (36, 12)},

                # Rivers
                {"type": "river", "pos": (25, 5)},
                {"type": "river", "pos": (34, 18)},
                {"type": "river", "pos": (48, 26)},
            ]

        else:
            self.road_path = [
                (0, 6), (1, 6), (2, 6), (3, 5), (4, 4), (5, 3), (6, 3),
                (7, 4), (8, 5), (9, 5), (10, 4), (11, 3), (12, 2), (12, 1), (12, 0)
            ]

            self.decorations = [
                {"type": "entrance", "pos": (0, 6)},
                {"type": "exit", "pos": (12, 0)},
                {"type": "tent", "pos": (0, 5)},
                {"type": "jeep", "pos": (11, 6)},
                {"type": "tree", "pos": (4, 0)},
                {"type": "tree", "pos": (5, 0)},
                {"type": "bush", "pos": (2, 2)},
                {"type": "bush", "pos": (1, 2)},
                {"type": "water", "pos": (7, 2)},
                {"type": "water", "pos": (8, 2)},
                {"type": "grass", "pos": (1, 4)}
            ]

    def load_image(self, filename):
        path = os.path.join("assets", filename)
        if os.path.exists(path):
            image = pygame.image.load(path).convert_alpha()
            return pygame.transform.scale(image, (TILE_SIZE, TILE_SIZE))
        else:
            print(f"Warning: {filename} not found.")
            return pygame.Surface((TILE_SIZE, TILE_SIZE))

    def draw(self, screen):
        screen.fill(SAND_COLOR, pygame.Rect(0, HEADER_HEIGHT, screen.get_width(), screen.get_height() - HEADER_HEIGHT))

        pixel_path = [
            (x * TILE_SIZE + TILE_SIZE // 2, y * TILE_SIZE + TILE_SIZE // 2 + HEADER_HEIGHT)
            for (x, y) in self.road_path
        ]

        if len(pixel_path) >= 2:
            pygame.draw.lines(screen, (50, 50, 50), False, pixel_path, 32)
            pygame.draw.lines(screen, (255, 255, 255), False, pixel_path, 36)

            for i in range(len(pixel_path) - 1):
                start = pygame.Vector2(pixel_path[i])
                end = pygame.Vector2(pixel_path[i + 1])
                direction = end - start
                length = direction.length()
                direction = direction.normalize()
                dash_length = 15
                gap = 10
                drawn = 0
                while drawn < length:
                    dash_start = start + direction * drawn
                    dash_end = start + direction * min(drawn + dash_length, length)
                    pygame.draw.line(screen, (255, 215, 0), dash_start, dash_end, 3)
                    drawn += dash_length + gap

        for deco in self.decorations:
            x, y = deco["pos"]
            image = self.images.get(deco["type"])
            if image:
                screen.blit(image, (x * TILE_SIZE, y * TILE_SIZE + HEADER_HEIGHT))

    def get_tile_info(self, grid_x, grid_y):
        for deco in self.decorations:
            if deco["pos"] == (grid_x, grid_y):
                return {"type": deco["type"]}
        return {"type": "sand"}

    def get_empty_tiles(self):
        blocked = set(self.road_path)
        blocked.update(deco["pos"] for deco in self.decorations)
        
        if self.is_big_map:
            # Use big map dimensions (40x25)
            return [
                (x, y)
                for y in range(25)
                for x in range(40)
                if (x, y) not in blocked
            ]
        else:
            # Use small map dimensions
            return [
                (x, y)
                for y in range(MAP_HEIGHT)
                for x in range(MAP_WIDTH)
                if (x, y) not in blocked
            ]
