###################


import pygame
import os
import random
from core.map_manager import TILE_SIZE, HEADER_HEIGHT

class Tourist:
    def __init__(self, image, grid_pos, map_manager=None):
        self.grid_pos = pygame.Vector2(grid_pos)
        self.position = pygame.Vector2(grid_pos[0] * TILE_SIZE, grid_pos[1] * TILE_SIZE + HEADER_HEIGHT)
        self.image = image
        self.speed = 50
        self.path = []
        self.target_tile = self.grid_pos
        self.target_pos = self.position
        self.idle_timer = 0
        self.comment_timer = 0
        self.comment = ""
        self.comment_initial_timer = 4.0  # Store initial time for fade effect
        self.rise_offset = 0  # For floating effect
        
        # Store reference to map_manager to access animals
        self.map_manager = map_manager
        
        # Add entrance animation properties
        self.entrance_animation = True
        self.entrance_timer = 0.8  # Animation duration in seconds
        self.alpha = 0  # Start fully transparent
        
        # Jeep-related properties
        self.is_in_jeep = False
        self.jeep = None
        self.seeking_jeep = False
        self.jeep_search_cooldown = 0
        
        # Leaving safari properties
        self.is_leaving = False
        self.leaving_timer = 0
        self.fade_out_alpha = 255
        
        # Add exit-seeking behavior
        self.time_in_safari = 0
        self.exit_threshold = random.uniform(60, 120)  # Between 1-2 minutes
        self.seeking_exit = False

    def update(self, dt, map_manager, animals, tourists, jeep_manager=None, time_manager=None):
        # Handle entrance animation
        if self.entrance_animation:
            self.entrance_timer -= dt
            # Calculate alpha based on remaining animation time
            self.alpha = int(255 * (1 - (self.entrance_timer / 0.8)))
            self.alpha = max(0, min(255, self.alpha))  # Ensure it's in valid range
            
            if self.entrance_timer <= 0:
                self.entrance_animation = False
                self.alpha = 255
            return  # Don't move or interact during entrance animation
        
        # Handle leaving animation
        if self.is_leaving:
            self.leaving_timer -= dt
            self.fade_out_alpha = int(255 * (self.leaving_timer / 4.0))
            self.fade_out_alpha = max(0, min(255, self.fade_out_alpha))
            
            # When timer expires, mark for removal
            if self.leaving_timer <= 0:
                self.dead = True
                return
                
        # If in a jeep, skip regular tourist behavior
        if self.is_in_jeep:
            return
            
        # Update time in safari and check for exit desire
        self.time_in_safari += dt
        if not self.seeking_exit and self.time_in_safari > self.exit_threshold and random.random() < 0.02:  # 2% chance after threshold
            self.seeking_exit = True
            self.comment = "I think I'll head out now."
            self.comment_timer = 3.0
            self.comment_initial_timer = 3.0
            
        # Handle jeep search cooldown
        if self.jeep_search_cooldown > 0:
            self.jeep_search_cooldown -= dt
            
        self.idle_timer -= dt
        
        # Update comment timer
        if self.comment_timer > 0:
            self.comment_timer -= dt
            self.rise_offset += dt * 8  # Make comment float up 8 pixels per second
        else:
            self.comment = ""
            self.rise_offset = 0  # Reset the rise offset when the comment is gone

        # Priority decision tree for tourist behavior
        # 1. If seeking exit, find and go to exit
        if self.seeking_exit and not self.path:
            self.seek_exit(map_manager, tourists)
        # 2. Try to find a jeep if not already seeking one and not seeking exit
        elif jeep_manager and not self.seeking_jeep and not self.seeking_exit and self.jeep_search_cooldown <= 0 and random.random() < 0.01:  # 1% chance per update
            self.seek_jeep(map_manager, tourists, jeep_manager)
        
        # Continue with regular movement
        if self.path:
            if self.seeking_exit:
                # Check if we've reached an exit
                if self.path and len(self.path) <= 1:
                    exit_pos = (int(self.target_tile.x), int(self.target_tile.y))
                    if any(d["type"] == "exit" and d["pos"] == exit_pos for d in map_manager.decorations):
                        self.comment = "Goodbye! It was a great safari!"
                        self.comment_timer = 2.0
                        self.comment_initial_timer = 2.0
                        self.is_leaving = True
                        self.leaving_timer = 3.0
                        return
            elif self.seeking_jeep:
                # Check if we've reached a jeep
                if self.path and len(self.path) <= 1:
                    jeep_pos = (int(self.target_tile.x), int(self.target_tile.y))
                    jeep = jeep_manager.get_jeep_at_position(jeep_pos)
                    if jeep and not jeep.is_full() and not jeep.is_moving:
                        if jeep.add_passenger(self):
                            self.comment = "Got on the jeep!"
                            self.comment_timer = 2.0
                            self.comment_initial_timer = 2.0
                            return
                    # If we can't board the jeep, reset and try again later
                    self.seeking_jeep = False
                    self.jeep_search_cooldown = random.uniform(5, 10)
                    
            self.move_towards_target(dt)
        else:
            if self.idle_timer <= 0:
                if self.seeking_jeep:
                    self.seeking_jeep = False
                    self.jeep_search_cooldown = random.uniform(5, 10)
                
                if self.seeking_exit:
                    self.seek_exit(map_manager, tourists)
                else:
                    self.pick_random_path(map_manager, tourists)
                
                self.idle_timer = random.uniform(3, 6)

        self.react_to_animals(animals)

    def move_towards_target(self, dt):
        direction = self.target_pos - self.position
        if direction.length() < 2:
            self.position = self.target_pos
            self.grid_pos = self.target_tile
            self.path.pop(0)
            if self.path:
                self.set_next_target(self.path[0])
        else:
            # Calculate the potential new position
            potential_pos = self.position + direction.normalize() * self.speed * dt
            potential_grid_x = int(potential_pos.x / TILE_SIZE)
            potential_grid_y = int((potential_pos.y - HEADER_HEIGHT) / TILE_SIZE)
            
            # Check for animals at the potential position
            would_collide_with_animal = False
            if hasattr(self, 'map_manager') and hasattr(self.map_manager, 'animal_manager'):
                for animal in self.map_manager.animal_manager.animals:
                    if not animal.dead and int(animal.grid_pos.x) == potential_grid_x and int(animal.grid_pos.y) == potential_grid_y:
                        would_collide_with_animal = True
                        break
            
            if would_collide_with_animal:
                # If we would collide with an animal, recalculate path or stop
                self.comment = "There's an animal in the way!"
                self.comment_timer = 2.0
                self.comment_initial_timer = 2.0
                self.path = []  # Clear path, we'll find a new one next update
                return
                
            # If no collision, move as normal
            self.position += direction.normalize() * self.speed * dt

    def set_next_target(self, tile):
        self.target_tile = pygame.Vector2(tile)
        self.target_pos = pygame.Vector2(tile[0] * TILE_SIZE, tile[1] * TILE_SIZE + HEADER_HEIGHT)

    def pick_random_path(self, map_manager, tourists):
        options = []
        for x in range(map_manager.is_big_map and 40 or 13):
            for y in range(map_manager.is_big_map and 25 or 7):
                if (x, y) not in map_manager.road_path and not any(d["pos"] == (x, y) for d in map_manager.decorations):
                    options.append((x, y))
                    
        # Remove tiles that are already occupied by other tourists
        for t in tourists:
            if t != self and hasattr(t, 'grid_pos'):
                if (int(t.grid_pos.x), int(t.grid_pos.y)) in options:
                    options.remove((int(t.grid_pos.x), int(t.grid_pos.y)))
                    
        if options:
            target = random.choice(options)
            self.path = self.find_path((int(self.grid_pos.x), int(self.grid_pos.y)), target, map_manager, tourists)

    def seek_jeep(self, map_manager, tourists, jeep_manager):
        # Find available jeeps that aren't full or moving
        available_jeeps = [j for j in jeep_manager.jeeps if not j.is_full() and not j.is_moving]
        
        if available_jeeps:
            # Choose closest jeep
            closest_jeep = min(available_jeeps, key=lambda j: 
                ((j.grid_pos.x - self.grid_pos.x) ** 2 + 
                 (j.grid_pos.y - self.grid_pos.y) ** 2))
            
            target = (int(closest_jeep.grid_pos.x), int(closest_jeep.grid_pos.y))
            path = self.find_path((int(self.grid_pos.x), int(self.grid_pos.y)), target, map_manager, tourists)
            
            if path:
                self.path = path
                self.seeking_jeep = True
                self.comment = "I'll try to catch a jeep!"
                self.comment_timer = 2.0
                self.comment_initial_timer = 2.0

    def seek_exit(self, map_manager, tourists):
        """Find path to an exit to leave the safari"""
        exits = [d["pos"] for d in map_manager.decorations if d["type"] == "exit"]
        if not exits:  # If no dedicated exit, use entrance as exit
            exits = [d["pos"] for d in map_manager.decorations if d["type"] == "entrance"]
            
        if exits:
            # Choose closest exit
            closest_exit = min(exits, key=lambda e: 
                ((e[0] - self.grid_pos.x) ** 2 + 
                 (e[1] - self.grid_pos.y) ** 2))
            
            path = self.find_path((int(self.grid_pos.x), int(self.grid_pos.y)), closest_exit, map_manager, tourists)
            
            if path:
                self.path = path
                self.comment = "Time to head to the exit!"
                self.comment_timer = 2.0
                self.comment_initial_timer = 2.0

    def react_to_animals(self, animals):
        for a in animals:
            if a.dead:
                continue
            dist = ((a.grid_pos.x - self.grid_pos.x) ** 2 + (a.grid_pos.y - self.grid_pos.y) ** 2) ** 0.5
            if dist < 2:  # Within 2 tiles
                reactions = {
                    "elephant": [
                        "Wow, an elephant!",
                        "Look at those tusks!",
                        "So majestic!",
                        "What a giant!"
                    ],
                    "lion": [
                        "A lion! So scary!",
                        "King of the jungle!",
                        "Amazing predator!",
                        "Keep your distance!"
                    ],
                    "hippo": [
                        "Hippo spotted!",
                        "So chunky!",
                        "Dangerous but cute!",
                        "Wow, it's huge!"
                    ],
                    "cheetah": [
                        "A cheetah! So fast!",
                        "Look at those spots!",
                        "What a hunter!",
                        "Beautiful cat!"
                    ]
                }
                
                if self.comment_timer <= 0 and random.random() < 0.2:  # 20% chance to comment
                    if a.name in reactions:
                        self.comment = random.choice(reactions[a.name])
                        self.comment_timer = 2.5
                        self.comment_initial_timer = 2.5
                        self.rise_offset = 0  # Reset rise offset for new comment
                        
    def find_path(self, start, goal, map_manager, tourists):
        # Simple A* pathfinding
        open_set = [start]
        came_from = {}
        g_score = {start: 0}
        f_score = {start: self.heuristic(start, goal)}
        closed_set = set()
        
        # Helper function to get neighbors
        def get_neighbors(pos):
            x, y = pos
            neighbors = []
            for nx, ny in [(x+1, y), (x-1, y), (x, y+1), (x, y-1)]:
                # Check bounds
                if map_manager.is_big_map:
                    if not (0 <= nx < 40 and 0 <= ny < 25):
                        continue
                else:
                    if not (0 <= nx < 13 and 0 <= ny < 7):
                        continue
                
                # Avoid obstacles:
                # 1. Avoid other tourists
                if any(t != self and hasattr(t, 'grid_pos') and int(t.grid_pos.x) == nx and int(t.grid_pos.y) == ny for t in tourists):
                    continue
                
                # 2. Avoid animals - NEW: Treat animals as obstacles
                animal_positions = []
                for animal in map_manager.animal_manager.animals if hasattr(map_manager, 'animal_manager') else []:
                    if not hasattr(animal, 'dead') or not animal.dead:
                        animal_positions.append((int(animal.grid_pos.x), int(animal.grid_pos.y)))
                
                if (nx, ny) in animal_positions:
                    continue
                    
                neighbors.append((nx, ny))
            return neighbors
        
        while open_set:
            current = min(open_set, key=lambda node: f_score.get(node, float('inf')))
            
            if current == goal:
                # Reconstruct path
                path = []
                while current in came_from:
                    path.append(current)
                    current = came_from[current]
                path.reverse()
                return path
                
            open_set.remove(current)
            closed_set.add(current)
            
            for neighbor in get_neighbors(current):
                if neighbor in closed_set:
                    continue
                    
                tentative_g = g_score[current] + 1
                
                if neighbor not in open_set or tentative_g < g_score.get(neighbor, float('inf')):
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative_g
                    f_score[neighbor] = tentative_g + self.heuristic(neighbor, goal)
                    if neighbor not in open_set:
                        open_set.append(neighbor)
                        
        return []  # No path found
        
    def heuristic(self, a, b):
        return abs(a[0] - b[0]) + abs(a[1] - b[1])  # Manhattan distance

    def draw(self, screen):
        # Handle entrance animation fading in
        if self.entrance_animation:
            # Create a copy with proper alpha
            img_copy = self.image.copy()
            img_copy.set_alpha(self.alpha)
            screen.blit(img_copy, (self.position.x, self.position.y))
            
            # Add "New Visitor!" text
            if self.alpha > 50:  # Only show text when somewhat visible
                font = pygame.font.SysFont("arial", 18, bold=True)
                label = font.render("New Visitor!", True, (0, 100, 0))
                
                # Create background
                padding = 4
                bg_rect = pygame.Rect(
                    self.position.x - padding,
                    self.position.y - 30 - padding,
                    label.get_width() + padding * 2,
                    label.get_height() + padding * 2
                )
                
                # Semi-transparent background
                bg_surface = pygame.Surface((bg_rect.width, bg_rect.height), pygame.SRCALPHA)
                bg_color = (255, 255, 255, min(200, self.alpha))
                pygame.draw.rect(bg_surface, bg_color, bg_surface.get_rect(), border_radius=8)
                screen.blit(bg_surface, bg_rect)
                
                # Text with alpha
                text_surface = pygame.Surface(label.get_size(), pygame.SRCALPHA)
                text_surface.fill((255, 255, 255, 0))
                text_surface.blit(label, (0, 0))
                text_surface.set_alpha(self.alpha)
                screen.blit(text_surface, (self.position.x, self.position.y - 30))
            
            return
        
        # Handle leaving animation fading out
        if self.is_leaving:
            img_copy = self.image.copy()
            img_copy.set_alpha(self.fade_out_alpha)
            screen.blit(img_copy, (self.position.x, self.position.y))
            
            # Add "Goodbye!" text
            if self.fade_out_alpha > 50:
                font = pygame.font.SysFont("arial", 18, bold=True)
                label = font.render("Goodbye!", True, (0, 0, 150))
                
                # Create background with fading alpha
                padding = 4
                bg_rect = pygame.Rect(
                    self.position.x - padding,
                    self.position.y - 30 - padding,
                    label.get_width() + padding * 2,
                    label.get_height() + padding * 2
                )
                
                # Semi-transparent background
                bg_surface = pygame.Surface((bg_rect.width, bg_rect.height), pygame.SRCALPHA)
                bg_color = (255, 255, 255, min(200, self.fade_out_alpha))
                pygame.draw.rect(bg_surface, bg_color, bg_surface.get_rect(), border_radius=8)
                screen.blit(bg_surface, bg_rect)
                
                # Text with alpha
                text_surface = pygame.Surface(label.get_size(), pygame.SRCALPHA)
                text_surface.fill((255, 255, 255, 0))
                text_surface.blit(label, (0, 0))
                text_surface.set_alpha(self.fade_out_alpha)
                screen.blit(text_surface, (self.position.x, self.position.y - 30))
            
            return
            
        # Regular drawing (not entrance/leaving animation)
        # Draw a shadow beneath the tourist for better visual separation
        shadow = self.image.copy()
        shadow.fill((0, 0, 0, 100), None, pygame.BLEND_RGBA_MULT)
        shadow_offset = 3
        screen.blit(shadow, (self.position.x + shadow_offset, self.position.y + shadow_offset))
        
        # Draw the tourist with a very slight Y-offset for depth perception 
        # This helps with visual layering but actual z-order is handled by BigMapView
        adjusted_position = (self.position.x, self.position.y)
        screen.blit(self.image, adjusted_position)
        
        # Draw comment if active
        if self.comment and self.comment_timer > 0:
            font = pygame.font.SysFont("arial", 16)
            comment_text = font.render(self.comment, True, (0, 0, 0))
            
            # Calculate opacity based on remaining time
            opacity = int(min(255, 255 * (self.comment_timer / self.comment_initial_timer)))
            
            # Create a speech bubble
            padding = 8
            bubble_width = comment_text.get_width() + padding * 2
            bubble_height = comment_text.get_height() + padding * 2
            
            bubble_rect = pygame.Rect(
                self.position.x + TILE_SIZE//2 - bubble_width//2,
                self.position.y - 40 - self.rise_offset,  # Apply rise offset for floating effect
                bubble_width,
                bubble_height
            )
            
            # Draw semi-transparent background
            bubble_surf = pygame.Surface((bubble_width, bubble_height), pygame.SRCALPHA)
            bubble_color = (255, 255, 255, opacity)
            pygame.draw.rect(bubble_surf, bubble_color, bubble_surf.get_rect(), border_radius=10)
            pygame.draw.rect(bubble_surf, (0, 0, 0, opacity//2), bubble_surf.get_rect(), width=1, border_radius=10)
            screen.blit(bubble_surf, bubble_rect)
            
            # Draw text with proper opacity
            text_surf = pygame.Surface(comment_text.get_size(), pygame.SRCALPHA)
            text_surf.fill((0, 0, 0, 0))  # Transparent
            text_surf.blit(comment_text, (0, 0))
            text_surf.set_alpha(opacity)
            screen.blit(text_surf, 
                       (self.position.x + TILE_SIZE//2 - comment_text.get_width()//2, 
                        self.position.y - 35 - self.rise_offset + padding//2))  # Apply rise offset


class TouristManager:
    def __init__(self, map_manager, visitor_manager):
        self.map_manager = map_manager
        self.visitor_manager = visitor_manager
        self.tourists = []
        self.max_tourists = 20  # Increased max to 20
        self.spawn_timer = 0
        self.spawn_delay_range = (4, 7)
        self.revenue = 0
        self.total_revenue = 0
        
        # Will be set by BigMapView
        self.jeep_manager = None

        self.images = []
        for i in range(1, 6):
            path = os.path.join("assets", f"tourist{i}.png")
            if os.path.exists(path):
                img = pygame.image.load(path).convert_alpha()
                img = pygame.transform.scale(img, (TILE_SIZE, TILE_SIZE))
                self.images.append(img)
        if not self.images:
            print("⚠️ No tourist images found!")

    def update(self, dt, map_manager, animals, popup_manager, time_manager=None):
        # Only spawn new tourists if visitor count is below max
        current_visitor_count = self.visitor_manager.get_count()
        
        self.spawn_timer -= dt
        if self.spawn_timer <= 0 and len(self.tourists) < self.max_tourists and current_visitor_count < 20:
            self.spawn_tourist()
            self.spawn_timer = random.uniform(*self.spawn_delay_range)

        # Update each tourist
        for t in self.tourists:
            t.update(dt, map_manager, animals, self.tourists, self.jeep_manager)
            
        # Remove dead tourists (those who have left the safari)
        self.tourists = [t for t in self.tourists if not hasattr(t, 'dead') or not t.dead]
            
        # Also update jeeps if available
        if self.jeep_manager:
            self.jeep_manager.update(dt, popup_manager, self.visitor_manager)

    def spawn_tourist(self):
        if not self.images:
            return
        entrance = next((d["pos"] for d in self.map_manager.decorations if d["type"] == "entrance"), (0, 0))
        img = random.choice(self.images)
        tourist = Tourist(img, entrance, self.map_manager)
        self.tourists.append(tourist)
        self.revenue += 5  # add temporary revenue
        self.total_revenue += 5  # keep track of all-time total
        self.visitor_manager.add_visitor()

    def collect_revenue(self):
        """Return newly earned revenue and reset the counter."""
        earned = self.revenue
        self.revenue = 0
        return earned

    def get_revenue(self):
        return self.total_revenue

    def set_jeep_manager(self, jeep_manager):
        """Set the jeep manager for tourist interactions."""
        self.jeep_manager = jeep_manager

    def draw(self, screen):
        # In the new system, BigMapView handles all drawing with proper y-sorting
        # This method is only kept for backwards compatibility
        # Now draw tourists (some might be in jeeps)
        for t in self.tourists:
            # Only draw tourists that aren't in jeeps (jeep draws its passengers)
            if not t.is_in_jeep or not t.jeep:
                t.draw(screen)




