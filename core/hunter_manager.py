import pygame
import random
import os
from core.map_manager import TILE_SIZE, HEADER_HEIGHT, MAP_WIDTH, MAP_HEIGHT

class Hunter:
    def __init__(self, grid_x, grid_y, image):
        self.grid_pos = pygame.Vector2(grid_x, grid_y)
        self.position = pygame.Vector2(grid_x * TILE_SIZE, grid_y * TILE_SIZE + HEADER_HEIGHT)
        self.target_grid = self.grid_pos.copy()
        self.target_pos = self.position.copy()
        self.image = image
        self.speed = 45  # A bit faster than animals
        self.state = "HUNTING"
        self.wait_timer = random.uniform(2, 4)
        self.path = []
        self.hunting_range = 5  # How many tiles around the hunter it can detect animals
        self.hunt_cooldown = 0
        self.hunt_cooldown_max = 5  # Seconds between hunting attempts
        self.wait_timer = 0.0
        self.path_retry_interval = 2.0
        self.retry_timer = 0
        
    def update(self, dt, map_manager, animals, popup_manager):
        self.retry_timer -= dt
        self.hunt_cooldown -= dt
        
        # If hunting cooldown is up, try to hunt animals nearby
        if self.hunt_cooldown <= 0:
            # Check if any animals are in hunting range
            for animal in animals[:]:  # Copy to avoid modification during iteration
                if not animal.dead:
                    # Check distance to animal
                    dist = ((self.grid_pos.x - animal.grid_pos.x) ** 2 + 
                           (self.grid_pos.y - animal.grid_pos.y) ** 2) ** 0.5
                    
                    if dist <= self.hunting_range:
                        # Hunt the animal
                        animal.die(f"shot by hunter", popup_manager, animals)
                        popup_manager.add_popup(f"Hunter killed a {animal.name}!", self.position)
                        # Reset hunting cooldown
                        self.hunt_cooldown = self.hunt_cooldown_max
                        # After hunting, take a break
                        self.wait_timer = random.uniform(3, 6)
                        return
        
        # Follow path or find new path
        if self.path:
            self.follow_path(dt, map_manager)
        else:
            self.wait_timer -= dt
            if self.wait_timer <= 0:
                self.random_walk(map_manager)
                self.wait_timer = random.uniform(4, 8)
    
    def seek_animals(self, animals, map_manager):
        if not animals:
            return
        
        # Find closest animal
        target_animal = None
        closest_dist = float('inf')
        
        for animal in animals:
            if not animal.dead:
                dist = ((self.grid_pos.x - animal.grid_pos.x) ** 2 + 
                       (self.grid_pos.y - animal.grid_pos.y) ** 2) ** 0.5
                
                if dist < closest_dist:
                    closest_dist = dist
                    target_animal = animal
        
        if target_animal:
            # Pathfind to the animal
            start = (int(self.grid_pos.x), int(self.grid_pos.y))
            goal = (int(target_animal.grid_pos.x), int(target_animal.grid_pos.y))
            self.path = self.a_star(start, goal, map_manager)
    
    def random_walk(self, map_manager):
        # Pick a random target within reasonable range
        # Use big map dimensions if it's a big map, otherwise use constants
        map_width = 40 if map_manager.is_big_map else MAP_WIDTH
        map_height = 25 if map_manager.is_big_map else MAP_HEIGHT
        
        range_x = int(map_width / 2)
        range_y = int(map_height / 2)
        
        target_x = max(0, min(map_width - 1, int(self.grid_pos.x) + random.randint(-range_x, range_x)))
        target_y = max(0, min(map_height - 1, int(self.grid_pos.y) + random.randint(-range_y, range_y)))
        
        start = (int(self.grid_pos.x), int(self.grid_pos.y))
        goal = (target_x, target_y)
        
        self.path = self.a_star(start, goal, map_manager)
    
    def a_star(self, start, goal, map_manager):
        # A* pathfinding algorithm
        import heapq
        
        def heuristic(a, b):
            return abs(a[0] - b[0]) + abs(a[1] - b[1])
        
        def get_neighbors(pos):
            # Returns valid neighboring positions (4-directional movement)
            x, y = pos
            # Use big map dimensions if it's a big map, otherwise use constants
            map_width = 40 if map_manager.is_big_map else MAP_WIDTH
            map_height = 25 if map_manager.is_big_map else MAP_HEIGHT
            
            neighbors = []
            for nx, ny in [(x+1, y), (x-1, y), (x, y+1), (x, y-1)]:
                if 0 <= nx < map_width and 0 <= ny < map_height:
                    # Check if position is in a valid terrain (not a road or water)
                    if (nx, ny) not in map_manager.road_path:
                        neighbors.append((nx, ny))
            return neighbors
        
        # Initialize data structures for A*
        open_set = []
        heapq.heappush(open_set, (0, start))
        came_from = {start: None}
        g_score = {start: 0}
        f_score = {start: heuristic(start, goal)}
        
        while open_set:
            _, current = heapq.heappop(open_set)
            
            if current == goal:
                # Reconstruct path
                path = []
                while current != start:
                    path.append(current)
                    current = came_from[current]
                path.reverse()
                return path
            
            for neighbor in get_neighbors(current):
                tentative_g = g_score[current] + 1
                
                if neighbor not in g_score or tentative_g < g_score[neighbor]:
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative_g
                    f_score[neighbor] = tentative_g + heuristic(neighbor, goal)
                    if neighbor not in [i[1] for i in open_set]:
                        heapq.heappush(open_set, (f_score[neighbor], neighbor))
        
        # No path found
        return []
    
    def follow_path(self, dt, map_manager):
        if not self.path:
            return
        
        next_tile = self.path[0]
        next_pos = pygame.Vector2(next_tile[0] * TILE_SIZE, next_tile[1] * TILE_SIZE + HEADER_HEIGHT)
        
        # Calculate direction and distance to next tile
        direction = next_pos - self.position
        distance = direction.length()
        
        if distance < 2:  # Close enough, move to next waypoint
            self.grid_pos.x = next_tile[0]
            self.grid_pos.y = next_tile[1]
            self.position = next_pos.copy()
            self.path.pop(0)
        else:
            # Move towards the next tile
            if distance > 0:
                direction.normalize_ip()
            self.position += direction * self.speed * dt
            self.grid_pos.x = self.position.x / TILE_SIZE
            self.grid_pos.y = (self.position.y - HEADER_HEIGHT) / TILE_SIZE
    
    def draw(self, screen):
        screen.blit(self.image, (self.position.x, self.position.y))


class Ranger:
    def __init__(self, grid_x, grid_y, image):
        self.grid_pos = pygame.Vector2(grid_x, grid_y)
        self.position = pygame.Vector2(grid_x * TILE_SIZE, grid_y * TILE_SIZE + HEADER_HEIGHT)
        self.target_grid = self.grid_pos.copy()
        self.target_pos = self.position.copy()
        self.image = image
        self.speed = 60  # Faster than hunters
        self.state = "PATROLLING"
        self.path = []
        self.detection_range = 8  # How many tiles around the ranger it can detect hunters
        self.wait_timer = 0.0
        self.path_retry_interval = 1.5
        self.retry_timer = 0
        self.patrol_timer = random.uniform(2, 4)
        
    def update(self, dt, map_manager, hunters, popup_manager):
        self.retry_timer -= dt
        
        # Check if any hunters are in detection range
        closest_hunter = None
        closest_dist = float('inf')
        
        for hunter in hunters[:]:  # Copy to avoid modification during iteration
            # Check distance to hunter
            dist = ((self.grid_pos.x - hunter.grid_pos.x) ** 2 + 
                   (self.grid_pos.y - hunter.grid_pos.y) ** 2) ** 0.5
            
            if dist <= self.detection_range and dist < closest_dist:
                closest_dist = dist
                closest_hunter = hunter
        
        # If hunter is detected, seek it
        if closest_hunter:
            self.state = "SEEKING"
            
            # If hunter is adjacent, catch it
            if closest_dist < 1.5:
                hunters.remove(closest_hunter)
                popup_manager.add_popup("Ranger caught a hunter!", self.position)
                # After catching, take a short break
                self.wait_timer = random.uniform(1, 2)
                self.path = []
                return
            
            # Otherwise, pathfind to it if we don't already have a path
            if not self.path and self.retry_timer <= 0:
                self.seek_hunter(closest_hunter, map_manager)
                self.retry_timer = self.path_retry_interval
        else:
            self.state = "PATROLLING"
            
            # If patrolling and no path, occasionally pick a new random path
            if not self.path:
                self.patrol_timer -= dt
                if self.patrol_timer <= 0:
                    self.random_patrol(map_manager)
                    self.patrol_timer = random.uniform(8, 15)
        
        # Follow path if exists
        if self.path:
            self.follow_path(dt, map_manager)
    
    def seek_hunter(self, hunter, map_manager):
        start = (int(self.grid_pos.x), int(self.grid_pos.y))
        goal = (int(hunter.grid_pos.x), int(hunter.grid_pos.y))
        self.path = self.a_star(start, goal, map_manager)
    
    def random_patrol(self, map_manager):
        # Pick a random target within reasonable range
        # Use big map dimensions if it's a big map, otherwise use constants
        map_width = 40 if map_manager.is_big_map else MAP_WIDTH
        map_height = 25 if map_manager.is_big_map else MAP_HEIGHT
        
        range_x = int(map_width / 3)
        range_y = int(map_height / 3)
        
        target_x = max(0, min(map_width - 1, int(self.grid_pos.x) + random.randint(-range_x, range_x)))
        target_y = max(0, min(map_height - 1, int(self.grid_pos.y) + random.randint(-range_y, range_y)))
        
        start = (int(self.grid_pos.x), int(self.grid_pos.y))
        goal = (target_x, target_y)
        
        self.path = self.a_star(start, goal, map_manager)
    
    def a_star(self, start, goal, map_manager):
        # A* pathfinding algorithm (same as hunter)
        import heapq
        
        def heuristic(a, b):
            return abs(a[0] - b[0]) + abs(a[1] - b[1])
        
        def get_neighbors(pos):
            x, y = pos
            # Use big map dimensions if it's a big map, otherwise use constants
            map_width = 40 if map_manager.is_big_map else MAP_WIDTH
            map_height = 25 if map_manager.is_big_map else MAP_HEIGHT
            
            neighbors = []
            for nx, ny in [(x+1, y), (x-1, y), (x, y+1), (x, y-1)]:
                if 0 <= nx < map_width and 0 <= ny < map_height:
                    # Rangers can use roads
                    neighbors.append((nx, ny))
            return neighbors
        
        open_set = []
        heapq.heappush(open_set, (0, start))
        came_from = {start: None}
        g_score = {start: 0}
        f_score = {start: heuristic(start, goal)}
        
        while open_set:
            _, current = heapq.heappop(open_set)
            
            if current == goal:
                # Reconstruct path
                path = []
                while current != start:
                    path.append(current)
                    current = came_from[current]
                path.reverse()
                return path
            
            for neighbor in get_neighbors(current):
                tentative_g = g_score[current] + 1
                
                if neighbor not in g_score or tentative_g < g_score[neighbor]:
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative_g
                    f_score[neighbor] = tentative_g + heuristic(neighbor, goal)
                    if neighbor not in [i[1] for i in open_set]:
                        heapq.heappush(open_set, (f_score[neighbor], neighbor))
        
        return []
    
    def follow_path(self, dt, map_manager):
        if not self.path:
            return
        
        next_tile = self.path[0]
        next_pos = pygame.Vector2(next_tile[0] * TILE_SIZE, next_tile[1] * TILE_SIZE + HEADER_HEIGHT)
        
        # Calculate direction and distance to next tile
        direction = next_pos - self.position
        distance = direction.length()
        
        if distance < 2:  # Close enough, move to next waypoint
            self.grid_pos.x = next_tile[0]
            self.grid_pos.y = next_tile[1]
            self.position = next_pos.copy()
            self.path.pop(0)
        else:
            # Move towards the next tile
            if distance > 0:
                direction.normalize_ip()
            self.position += direction * self.speed * dt
            self.grid_pos.x = self.position.x / TILE_SIZE
            self.grid_pos.y = (self.position.y - HEADER_HEIGHT) / TILE_SIZE
    
    def draw(self, screen):
        screen.blit(self.image, (self.position.x, self.position.y))


class HunterManager:
    def __init__(self, map_manager):
        self.hunters = []
        self.rangers = []
        self.map_manager = map_manager
        
        # Load hunter and ranger images
        hunter_path = os.path.join("assets", "hunter.png")
        ranger_path = os.path.join("assets", "ranger.png")
        
        self.hunter_image = pygame.image.load(hunter_path).convert_alpha()
        self.hunter_image = pygame.transform.scale(self.hunter_image, (TILE_SIZE, TILE_SIZE))
        
        self.ranger_image = pygame.image.load(ranger_path).convert_alpha()
        self.ranger_image = pygame.transform.scale(self.ranger_image, (TILE_SIZE, TILE_SIZE))
        
        # Hunter spawn timer
        self.spawn_timer = random.uniform(5, 10)  # First hunter appears after 5-10 seconds
        self.max_hunters = 3  # Maximum number of hunters allowed at once
    
    def update(self, dt, animal_manager, popup_manager):
        # Update hunters
        for hunter in self.hunters[:]:  # Use a copy for safe iteration
            hunter.update(dt, self.map_manager, animal_manager.animals, popup_manager)
        
        # Update rangers
        for ranger in self.rangers[:]:  # Use a copy for safe iteration
            ranger.update(dt, self.map_manager, self.hunters, popup_manager)
        
        # Spawn new hunters periodically
        self.spawn_timer -= dt
        if self.spawn_timer <= 0 and len(self.hunters) < self.max_hunters:
            self.spawn_hunter()
            self.spawn_timer = random.uniform(15, 30)  # Next hunter in 15-30 seconds
    
    def spawn_hunter(self):
        # Spawn hunter at a random edge of the map
        # Use big map dimensions if it's a big map, otherwise use constants
        map_width = 40 if self.map_manager.is_big_map else MAP_WIDTH
        map_height = 25 if self.map_manager.is_big_map else MAP_HEIGHT
        
        edge = random.randint(0, 3)  # 0: top, 1: right, 2: bottom, 3: left
        
        if edge == 0:  # Top
            x = random.randint(0, map_width - 1)
            y = 0
        elif edge == 1:  # Right
            x = map_width - 1
            y = random.randint(0, map_height - 1)
        elif edge == 2:  # Bottom
            x = random.randint(0, map_width - 1)
            y = map_height - 1
        else:  # Left
            x = 0
            y = random.randint(0, map_height - 1)
        
        hunter = Hunter(x, y, self.hunter_image)
        self.hunters.append(hunter)
        return hunter
    
    def add_ranger(self, pos):
        x, y = pos
        ranger = Ranger(x, y, self.ranger_image)
        self.rangers.append(ranger)
        return ranger
    
    def draw(self, screen):
        for hunter in self.hunters:
            hunter.draw(screen)
        
        for ranger in self.rangers:
            ranger.draw(screen) 