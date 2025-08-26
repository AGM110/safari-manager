import pygame
import random
import os
import math
from core.map_manager import TILE_SIZE, HEADER_HEIGHT

class Jeep:
    def __init__(self, grid_pos, image):
        self.grid_pos = pygame.Vector2(grid_pos)
        self.position = pygame.Vector2(grid_pos[0] * TILE_SIZE, grid_pos[1] * TILE_SIZE + HEADER_HEIGHT)
        self.image = image
        self.passengers = []  # List of tourist references
        self.max_passengers = 4
        self.speed = 80  # Faster than tourists
        self.path = []
        self.target_tile = self.grid_pos
        self.target_pos = self.position
        self.is_moving = False
        self.wait_timer = random.uniform(3, 5)  # Time to wait between trips
        self.tour_completed = False
        
        # For animation when passengers board
        self.boarding_animation = False
        self.boarding_timer = 0
        self.boarding_duration = 0.5
        self.boarding_flash = 0
        
    def is_full(self):
        return len(self.passengers) >= self.max_passengers
        
    def add_passenger(self, tourist):
        if len(self.passengers) < self.max_passengers:
            self.passengers.append(tourist)
            tourist.is_in_jeep = True
            tourist.jeep = self
            
            # Start boarding animation
            self.boarding_animation = True
            self.boarding_timer = self.boarding_duration
            self.boarding_flash = 0
            
            # If full, prepare to start the tour
            if self.is_full():
                self.is_moving = True
                self.wait_timer = 1.0  # Short wait before starting tour
            
            return True
        return False
    
    def update(self, dt, map_manager, popup_manager=None, visitor_manager=None):
        # Handle boarding animation
        if self.boarding_animation:
            self.boarding_timer -= dt
            self.boarding_flash += dt * 10  # Flash effect speed
            if self.boarding_timer <= 0:
                self.boarding_animation = False
        
        # If not full yet, just wait
        if not self.is_full() and not self.is_moving:
            return
        
        # If tour completed, wait before accepting new passengers
        if self.tour_completed:
            self.wait_timer -= dt
            if self.wait_timer <= 0:
                self.tour_completed = False
                self.is_moving = False
                
                # Only empty passengers when the timer expires
                if self.passengers:
                    # Notify passengers that they're leaving the safari
                    for passenger in self.passengers:
                        passenger.is_in_jeep = False
                        passenger.jeep = None
                        passenger.is_leaving = True
                        passenger.leaving_timer = random.uniform(2.0, 4.0)
                        
                    # Decrease visitor count as tourists leave
                    if visitor_manager:
                        visitor_manager.remove_visitors(len(self.passengers))
                    
                    self.passengers = []
            return
            
        # If waiting to start tour
        if self.is_moving and not self.path:
            self.wait_timer -= dt
            if self.wait_timer <= 0:
                self.find_road_path(map_manager)
                
        # Follow path if available
        if self.path:
            self.move_towards_target(dt, map_manager, popup_manager)
    
    def move_towards_target(self, dt, map_manager, popup_manager):
        direction = self.target_pos - self.position
        if direction.length() < 2:
            self.position = self.target_pos
            self.grid_pos = self.target_tile
            self.path.pop(0)
            if self.path:
                self.set_next_target(self.path[0])
            else:
                # Tour complete, wait before accepting new passengers
                self.tour_completed = True
                self.wait_timer = random.uniform(3, 5)
                if popup_manager:
                    popup_manager.add_popup("Tour complete! Tourists enjoyed it!", self.position)
        else:
            self.position += direction.normalize() * self.speed * dt
            
            # Also move all passengers with the jeep
            for passenger in self.passengers:
                # Offset each passenger slightly for visual effect
                passenger_index = self.passengers.index(passenger)
                x_offset = (passenger_index % 2) * 12 - 6  # -6, 6, -6, 6
                y_offset = (passenger_index // 2) * 12 - 6  # -6, -6, 6, 6
                
                passenger.position.x = self.position.x + x_offset
                passenger.position.y = self.position.y + y_offset
                passenger.grid_pos = self.grid_pos
    
    def set_next_target(self, tile):
        self.target_tile = pygame.Vector2(tile)
        self.target_pos = pygame.Vector2(tile[0] * TILE_SIZE, tile[1] * TILE_SIZE + HEADER_HEIGHT)
    
    def find_road_path(self, map_manager):
        # Start by finding road tiles near the jeep
        road_tiles = map_manager.road_path
        if not road_tiles:
            return  # No roads in map
            
        # Find the nearest road tile
        jeep_pos = (int(self.grid_pos.x), int(self.grid_pos.y))
        nearest_road = min(road_tiles, key=lambda pos: ((pos[0] - jeep_pos[0])**2 + (pos[1] - jeep_pos[1])**2))
        
        # Find a path to the nearest road
        path_to_road = self.a_star(jeep_pos, nearest_road, map_manager)
        
        # Once on the road, follow a segment of the road for the tour
        if path_to_road:
            # Choose a random length segment of road to follow (5-15 tiles)
            road_tour_length = min(random.randint(5, 15), len(road_tiles))
            
            # Find starting point in the road path
            start_idx = road_tiles.index(nearest_road)
            
            # Follow the road for the tour length
            road_tour = []
            for i in range(road_tour_length):
                idx = (start_idx + i) % len(road_tiles)
                road_tour.append(road_tiles[idx])
            
            # Find exit after the tour is complete
            exit_pos = self.find_exit_position(map_manager, road_tour[-1])
            exit_path = []
            
            if exit_pos:
                # Find path from end of road tour to exit
                exit_path = self.a_star(road_tour[-1], exit_pos, map_manager)
            
            # Combine paths: first go to road, then follow the road, then go to exit
            self.path = path_to_road + road_tour + exit_path
            
            if self.path:
                self.set_next_target(self.path[0])
    
    def find_exit_position(self, map_manager, end_pos):
        # Try to find an exit in the map
        exit_pos = next((d["pos"] for d in map_manager.decorations if d["type"] == "exit"), None)
        
        # If no exit found, check for entrance (can be used as exit too)
        if not exit_pos:
            exit_pos = next((d["pos"] for d in map_manager.decorations if d["type"] == "entrance"), None)
            
        # If still no exit/entrance found, just use the edge of the map closest to end position
        if not exit_pos:
            # Find the closest edge of the map
            x, y = end_pos
            edges = [
                (0, y),  # Left edge
                (59, y),  # Right edge
                (x, 0),  # Top edge
                (x, 34)   # Bottom edge
            ]
            # Return the closest edge point
            exit_pos = min(edges, key=lambda pos: ((pos[0] - x)**2 + (pos[1] - y)**2))
            
        return exit_pos
    
    def a_star(self, start, goal, map_manager):
        open_set = [start]
        came_from = {}
        g_score = {start: 0}
        f_score = {start: self.heuristic(start, goal)}
        
        while open_set:
            current = min(open_set, key=lambda x: f_score.get(x, float("inf")))
            if current == goal:
                path = []
                while current in came_from:
                    path.insert(0, current)
                    current = came_from[current]
                return path
                
            open_set.remove(current)
            for neighbor in self.get_neighbors(current, map_manager):
                tentative = g_score[current] + 1
                if tentative < g_score.get(neighbor, float("inf")):
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative
                    f_score[neighbor] = tentative + self.heuristic(neighbor, goal)
                    if neighbor not in open_set:
                        open_set.append(neighbor)
                        
        return []  # No path found
    
    def get_neighbors(self, pos, map_manager):
        x, y = pos
        neighbors = []
        for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            nx, ny = x + dx, y + dy
            if not (0 <= nx < 60 and 0 <= ny < 35):
                continue
                
            # Can move on roads or empty spaces
            if (nx, ny) in map_manager.road_path or not any(d["pos"] == (nx, ny) for d in map_manager.decorations):
                neighbors.append((nx, ny))
                
        return neighbors
    
    def heuristic(self, a, b):
        return abs(a[0] - b[0]) + abs(a[1] - b[1])
    
    def draw(self, screen):
        # Remove Y-offset since we now use Y-sorting in BigMapView
        adjusted_position = (self.position.x, self.position.y)
        
        if self.boarding_animation:
            # Flash effect during boarding
            flash_value = int(abs(math.sin(self.boarding_flash)) * 200)
            flash_surface = pygame.Surface(self.image.get_size(), pygame.SRCALPHA)
            flash_surface.fill((255, 255, 255, flash_value))
            
            # Blend the flash with the original image
            temp_img = self.image.copy()
            temp_img.blit(flash_surface, (0, 0), special_flags=pygame.BLEND_ADD)
            screen.blit(temp_img, adjusted_position)
        else:
            # Draw a better shadow first for improved visual appearance
            shadow = self.image.copy()
            shadow.fill((0, 0, 0, 100), None, pygame.BLEND_RGBA_MULT)
            shadow_offset = 3
            screen.blit(shadow, (adjusted_position[0] + shadow_offset, adjusted_position[1] + shadow_offset))
            
            # Draw the jeep
            screen.blit(self.image, adjusted_position)
            
        # Draw passenger capacity indicator
        capacity_width = 40
        capacity_height = 4
        
        # Draw background bar
        capacity_bg = pygame.Rect(
            adjusted_position[0] + (TILE_SIZE - capacity_width) // 2,
            adjusted_position[1] - 10,
            capacity_width,
            capacity_height
        )
        pygame.draw.rect(screen, (100, 100, 100), capacity_bg)
        
        # Draw fill based on number of passengers
        fill_width = int(capacity_width * (len(self.passengers) / self.max_passengers))
        capacity_fill = pygame.Rect(
            adjusted_position[0] + (TILE_SIZE - capacity_width) // 2,
            adjusted_position[1] - 10,
            fill_width,
            capacity_height
        )
        
        # Color based on capacity
        if len(self.passengers) == self.max_passengers:
            color = (50, 200, 50)  # Green for full
        else:
            color = (0, 120, 255)  # Blue for available
            
        pygame.draw.rect(screen, color, capacity_fill)


class JeepManager:
    def __init__(self, map_manager):
        self.map_manager = map_manager
        self.jeeps = []
        
        # Load jeep image
        path = os.path.join("assets", "jeep.png")
        if os.path.exists(path):
            self.jeep_image = pygame.image.load(path).convert_alpha()
            self.jeep_image = pygame.transform.scale(self.jeep_image, (TILE_SIZE, TILE_SIZE))
        else:
            print("⚠️ Warning: jeep.png not found in assets folder!")
            # Create a default jeep image (green rectangle)
            self.jeep_image = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)
            pygame.draw.rect(self.jeep_image, (0, 150, 0), pygame.Rect(0, 0, TILE_SIZE, TILE_SIZE))
    
    def add_jeep(self, grid_pos):
        jeep = Jeep(grid_pos, self.jeep_image)
        self.jeeps.append(jeep)
        return jeep
    
    def get_jeep_at_position(self, grid_pos):
        for jeep in self.jeeps:
            if (int(jeep.grid_pos.x), int(jeep.grid_pos.y)) == grid_pos and not jeep.is_full() and not jeep.is_moving:
                return jeep
        return None
    
    def update(self, dt, popup_manager=None, visitor_manager=None):
        for jeep in self.jeeps:
            jeep.update(dt, self.map_manager, popup_manager, visitor_manager)
    
    def draw(self, screen):
        for jeep in self.jeeps:
            jeep.draw(screen) 