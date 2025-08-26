import pygame
import random
import os
from core.map_manager import TILE_SIZE, HEADER_HEIGHT
class Animal:
    def __init__(self, grid_x, grid_y, image, name, species_type, is_baby=False):
        self.grid_pos = pygame.Vector2(grid_x, grid_y)
        self.position = pygame.Vector2(grid_x * TILE_SIZE, grid_y * TILE_SIZE + HEADER_HEIGHT)
        self.target_grid = self.grid_pos.copy()
        self.target_pos = self.position.copy()
        self.original_image = image
        self.image = image
        self.name = name
        self.species_type = species_type

        self.speed = 40
        self.age = 0
        self.max_age = random.randint(30, 60)
        self.hunger = 50
        self.thirst = 50
        self.state = "IDLE"
        self.dead = False
        self.wait_timer = random.uniform(2, 4)
        self.rest_timer = 0
        self.status_message = ""
        self.path = []
        self.direction = "left"
        self.waiting_time = 0.0
        self.path_retry_interval = 1.5
        self.retry_timer = 0
        
        hunger_rates = {'elephant': 2, 'hippo': 3, 'lion': 4, 'cheetah': 5}
        thirst_rates = {'elephant': 3, 'hippo': 4, 'lion': 5, 'cheetah': 6}
        self.hunger_rate = hunger_rates.get(name, 3)
        self.thirst_rate = thirst_rates.get(name, 4)

        # --- Reproduction & Growth ---
        self.is_baby = is_baby
        self.growth_timer = 0.0
        self.baby_duration = 1.0  # moderate growth
        self.last_reproduction_month = -1
        self.reproduction_cooldown = 1.0  # moderate reproduction
        self.has_reproduced_this_month = False
        self.size_scale = 0.6 if is_baby else 1.0

    def grow(self, month_progress):
        if self.is_baby:
            self.growth_timer += month_progress
            if self.growth_timer >= self.baby_duration:
                self.is_baby = False
                self.size_scale = 1.0
            else:
                # Gradually grow in size
                self.size_scale = 0.6 + 0.4 * (self.growth_timer / self.baby_duration)

    def update(self, dt, map_manager, animals, month_progress, popup_manager, current_month=None, is_night=False):
        if self.dead:
            return

        self.age += month_progress
        
        # Apply day/night modifiers to hunger and thirst rates
        hunger_modifier = 0.8 if is_night else 1.0  # Animals consume less energy at night
        thirst_modifier = 1.2 if is_night else 1.0  # But get thirstier due to nocturnal activity
        
        self.hunger -= self.hunger_rate * month_progress * hunger_modifier
        self.thirst -= self.thirst_rate * month_progress * thirst_modifier
        self.grow(month_progress)

        if self.hunger <= 0:
            self.die("died of hunger", popup_manager, animals)
            return
        if self.thirst <= 0:
            self.die("died of thirst", popup_manager, animals)
            return
        if self.age >= self.max_age:
            self.die("died of old age", popup_manager, animals)
            return

        if self.rest_timer > 0:
            self.rest_timer -= dt
            self.state = "RESTING"
            self.status_message = "Resting"
            return

        # Adjust behavior based on day/night
        if self.species_type == "carnivore":
            # Carnivores are more active at night
            if is_night:
                self.speed = 55  # Faster at night
                if random.random() < 0.02 and self.state != "HUNTING" and self.state != "SEEKING":
                    self.state = "HUNTING"
                    self.status_message = "Night hunting"
                    self.seek_prey(animals, map_manager)
                    return
            else:
                self.speed = 40  # Normal speed during day
                
        elif self.species_type == "herbivore":
            # Herbivores prefer to rest at night
            if is_night:
                self.speed = 30  # Slower at night
                if random.random() < 0.03 and self.state != "RESTING":
                    self.rest_timer = random.uniform(4, 8)  # Rest longer at night
                    self.state = "RESTING"
                    self.status_message = "Sleeping (night)"
                    return
            else:
                self.speed = 40  # Normal speed during day

        current_tile = (int(self.grid_pos.x), int(self.grid_pos.y))
        self.retry_timer -= dt

        # 💧 THIRST behavior
        on_water = any(d["type"] == "water" and d["pos"] == current_tile for d in map_manager.decorations)
        if on_water:
            self.state = "DRINKING"
            self.status_message = "Drinking water"
            if self.thirst < 50:
                self.thirst = min(50, self.thirst + 10)
                self.rest_timer = 2
                return
        elif self.thirst <= 25:
            self.state = "SEEKING"
            self.status_message = "Seeking water..."
            if not self.path and self.retry_timer <= 0:
                self.seek(map_manager, "water", animals)
                self.retry_timer = 3
                return

        # 🍃 HUNGER behavior - modified for day/night
        on_food = any(d["type"] in ["tree", "bush", "grass"] and d["pos"] == current_tile for d in map_manager.decorations)
        if self.species_type == "herbivore" and on_food:
            self.state = "EATING"
            self.status_message = "Eating food"
            if self.hunger < 50:
                # Eat more during day, less at night
                eating_amount = 12 if not is_night else 8
                self.hunger = min(50, self.hunger + eating_amount)
                
                # Check which plant is being eaten and possibly remove it
                for d in map_manager.decorations[:]:  # Use a copy of the list for iteration
                    if d["pos"] == current_tile and d["type"] in ["tree", "bush", "grass"]:
                        # Check plant type and determine if it should be removed
                        if d["type"] == "grass":  # Grass gets completely consumed
                            map_manager.decorations.remove(d)
                            popup_manager.add_popup("Grass eaten!", self.position)
                        elif d["type"] == "bush" and random.random() < 0.3:  # Bush has 30% chance to disappear
                            map_manager.decorations.remove(d)
                            popup_manager.add_popup("Bush consumed!", self.position)
                        elif d["type"] == "tree" and random.random() < 0.1:  # Tree has 10% chance to disappear
                            map_manager.decorations.remove(d)
                            popup_manager.add_popup("Tree depleted!", self.position)
                        break  # Only eat one plant at a time
                
                self.rest_timer = 2
                return
        elif self.species_type == "herbivore" and self.hunger <= 25:
            self.state = "SEEKING"
            self.status_message = "Seeking food..."
            if not self.path and self.retry_timer <= 0:
                self.seek(map_manager, ["tree", "bush", "grass"], animals)
                self.retry_timer = 3
                return
        elif self.species_type == "carnivore":
            # Carnivores eat prey if on same tile
            prey_here = [a for a in animals if a != self and a.grid_pos == self.grid_pos and a.species_type == "herbivore" and not a.dead]
            if prey_here:
                for prey in prey_here:
                    prey.dead = True
                    animals.remove(prey)
                    # Carnivores get more nutrition at night (better hunters)
                    hunting_bonus = 12 if is_night else 10
                    self.hunger = min(50, self.hunger + hunting_bonus)
                    self.state = "EATING"
                    self.status_message = "Eating prey"
                    popup_manager.add_popup(f"{prey.name} was eaten!", self.position)
                    popup_manager.add_bone(prey.grid_pos)
                self.rest_timer = 2
                return
            elif self.hunger <= 25:
                self.status_message = "Hunting..."
                if not self.path and self.retry_timer <= 0:
                    self.seek_prey(animals, map_manager)
                    self.retry_timer = 3
                    return

        # 🚶 Follow path or idle
        if self.path:
            self.follow_path(dt, animals, map_manager, popup_manager)
        else:
            self.wait_timer -= dt
            if self.wait_timer <= 0:
                # Reduce movement probability at night for herbivores
                if is_night and self.species_type == "herbivore" and random.random() < 0.7:
                    self.state = "RESTING"
                    self.status_message = "Resting at night"
                    self.wait_timer = random.uniform(5, 10)
                    return
                
                self.random_walk(map_manager, animals)
                self.wait_timer = random.uniform(3, 6)

        # --- Reproduction ---
        if current_month is not None and not self.is_baby and not self.dead:
            if self.last_reproduction_month != current_month:
                self.has_reproduced_this_month = False
            if not self.has_reproduced_this_month and self.hunger > 35 and self.thirst > 35:
                # Only allow reproduction during appropriate time:
                # - Carnivores prefer night
                # - Herbivores prefer day
                reproduction_chance = 1.0
                if (self.species_type == "carnivore" and not is_night) or (self.species_type == "herbivore" and is_night):
                    reproduction_chance = 0.4  # Reduced chance during non-preferred time
                
                if random.random() < reproduction_chance:
                    # Look for mate
                    for mate in animals:
                        if mate is self or mate.dead or mate.is_baby:
                            continue
                        if mate.name == self.name and mate.hunger > 35 and mate.thirst > 35:
                            if (abs(mate.grid_pos.x - self.grid_pos.x) <= 1 and abs(mate.grid_pos.y - self.grid_pos.y) <= 1):
                                if not mate.has_reproduced_this_month and mate.last_reproduction_month != current_month:
                                    # Spawn baby nearby
                                    empty_tiles = [tile for tile in map_manager.get_empty_tiles() if abs(tile[0] - self.grid_pos.x) <= 1 and abs(tile[1] - self.grid_pos.y) <= 1]
                                    if empty_tiles:
                                        bx, by = random.choice(empty_tiles)
                                        baby = Animal(bx, by, self.original_image, self.name, self.species_type, is_baby=True)
                                        animals.append(baby)
                                        popup_manager.add_popup(f"A baby {self.name} is born!", self.position)
                                        self.has_reproduced_this_month = True
                                        mate.has_reproduced_this_month = True
                                        self.last_reproduction_month = current_month
                                        mate.last_reproduction_month = current_month
                                    break

    def seek(self, map_manager, targets, animals):
        if isinstance(targets, str):
            targets = [targets]
        options = [d["pos"] for d in map_manager.decorations if d["type"] in targets]
        if options:
            target = random.choice(options)
            self.path = self.a_star((int(self.grid_pos.x), int(self.grid_pos.y)), target, map_manager, animals)

    def seek_prey(self, animals, map_manager):
        prey = [a.grid_pos for a in animals if a.species_type == "herbivore" and a != self and not a.dead]
        if prey:
            target = random.choice(prey)
            self.path = self.a_star((int(self.grid_pos.x), int(self.grid_pos.y)), (int(target.x), int(target.y)), map_manager, animals)

    def random_walk(self, map_manager, animals):
        options = map_manager.get_empty_tiles()
        random.shuffle(options)
        for tile in options:
            if not any(a.grid_pos == pygame.Vector2(tile) for a in animals if a != self):
                self.path = self.a_star((int(self.grid_pos.x), int(self.grid_pos.y)), tile, map_manager, animals)
                break

    def a_star(self, start, goal, map_manager, animals):
        open_set = [start]
        came_from = {}
        g_score = {start: 0}
        f_score = {start: self._heuristic(start, goal)}
        closed_set = set()

        def neighbors(pos):
            dirs = [(1, 0), (-1, 0), (0, 1), (0, -1)]
            result = []
            for dx, dy in dirs:
                nx, ny = pos[0] + dx, pos[1] + dy
                if not (0 <= nx < 60 and 0 <= ny < 35):
                    continue
                if (nx, ny) in [(int(a.grid_pos.x), int(a.grid_pos.y)) for a in animals if a != self]:
                    continue
                if (nx, ny) in map_manager.road_path:
                    continue
                if any(d["pos"] == (nx, ny) for d in map_manager.decorations):
                    continue
                result.append((nx, ny))
            return result

        while open_set:
            current = min(open_set, key=lambda x: f_score.get(x, float('inf')))
            if current == goal:
                path = []
                while current in came_from:
                    path.insert(0, current)
                    current = came_from[current]
                return path

            open_set.remove(current)
            closed_set.add(current)

            for neighbor in neighbors(current):
                if neighbor in closed_set:
                    continue
                tentative_g = g_score[current] + 1
                if tentative_g < g_score.get(neighbor, float('inf')):
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative_g
                    f_score[neighbor] = tentative_g + self._heuristic(neighbor, goal)
                    if neighbor not in open_set:
                        open_set.append(neighbor)

        return []

    def _heuristic(self, a, b):
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

    def follow_path(self, dt, animals, map_manager, popup_manager):
        if not self.path:
            return
        next_tile = self.path[0]
        next_pixel_pos = pygame.Vector2(next_tile[0] * TILE_SIZE, next_tile[1] * TILE_SIZE + HEADER_HEIGHT)

        for a in animals:
            if a != self and not a.dead:
                dist = (a.position - next_pixel_pos).length()
                if dist < TILE_SIZE * 0.8:
                    self.waiting_time += dt
                    self.state = "WAITING"
                    self.status_message = "Waiting for clear path"
                    if self.waiting_time >= self.path_retry_interval:
                        self.waiting_time = 0
                        self.path = []
                    return

        self.waiting_time = 0
        dx = next_tile[0] - self.grid_pos.x
        if dx > 0 and self.direction != "right":
            self.direction = "right"
            self.image = pygame.transform.flip(self.original_image, True, False)
        elif dx < 0 and self.direction != "left":
            self.direction = "left"
            self.image = self.original_image
        self.move_to(next_tile)
        self.move(dt, animals, map_manager, popup_manager)

    def move_to(self, tile):
        self.target_grid = pygame.Vector2(tile)
        self.target_pos = pygame.Vector2(tile[0] * TILE_SIZE, tile[1] * TILE_SIZE + HEADER_HEIGHT)

    def move(self, dt, animals, map_manager, popup_manager):
        direction = self.target_pos - self.position
        if direction.length() < 2:
            self.position = self.target_pos.copy()
            self.grid_pos = self.target_grid.copy()
            self.handle_arrival(map_manager, animals, popup_manager)
            if self.path:
                self.path.pop(0)
        else:
            direction = direction.normalize()
            self.position += direction * self.speed * dt
            self.state = "MOVING"
            self.status_message = f"Moving {self.direction}"

    def handle_arrival(self, map_manager, animals, popup_manager):
        tile = (int(self.grid_pos.x), int(self.grid_pos.y))
        for i, d in enumerate(map_manager.decorations[:]):  # Use a copy of the list for iteration
            if d["pos"] == tile:
                if d["type"] in ["tree", "bush", "grass"] and self.species_type == "herbivore":
                    self.hunger = min(50, self.hunger + 10)
                    self.state = "EATING"
                    self.status_message = f"Eating at {d['type']}"
                    self.rest_timer = 2
                    
                    # Remove the plant being eaten
                    if d["type"] == "grass":  # Grass gets completely consumed
                        map_manager.decorations.remove(d)
                        popup_manager.add_popup("Grass eaten!", self.position)
                    elif d["type"] == "bush" and random.random() < 0.5:  # Bush has 50% chance to disappear
                        map_manager.decorations.remove(d)
                        popup_manager.add_popup("Bush consumed!", self.position)
                    elif d["type"] == "tree" and random.random() < 0.2:  # Tree has 20% chance to disappear
                        map_manager.decorations.remove(d)
                        popup_manager.add_popup("Tree depleted!", self.position)
                    
                    return
                elif d["type"] == "water":
                    self.thirst = min(50, self.thirst + 10)
                    self.state = "DRINKING"
                    self.status_message = "Drinking water"
                    self.rest_timer = 2
                    return

        if self.species_type == "carnivore":
            for a in animals[:]:
                if a != self and a.grid_pos == self.grid_pos and a.species_type == "herbivore" and not a.dead:
                    a.dead = True
                    animals.remove(a)
                    self.hunger = min(50, self.hunger + 10)
                    self.state = "EATING"
                    self.status_message = "eating its prey!"
                    popup_manager.add_popup(f"{a.name} was eaten!", self.position)
                    popup_manager.add_bone(a.grid_pos)
                    return

        self.state = "IDLE"
        self.status_message = "Idle"

    def die(self, reason, popup_manager, animals):
        self.dead = True
        self.status_message = reason
        if animals is not None and self in animals:
            animals.remove(self)
        popup_manager.add_popup(f"{self.name} {reason}", self.position)

    def draw(self, screen, tile_size, font):
        # Draw smaller if baby
        scale = self.size_scale if hasattr(self, 'size_scale') else 1.0
        if scale != 1.0:
            img = pygame.transform.smoothscale(self.image, (int(tile_size * scale), int(tile_size * scale)))
            # Add subtle shadow for better visual separation
            shadow_position = (self.position.x + (tile_size - tile_size * scale) // 2 + 2, 
                              self.position.y + (tile_size - tile_size * scale) // 2 + 2)
            shadow = img.copy()
            shadow.fill((0, 0, 0, 100), None, pygame.BLEND_RGBA_MULT)
            screen.blit(shadow, shadow_position)
            # Draw the actual animal image
            screen.blit(img, (self.position.x + (tile_size - tile_size * scale) // 2, 
                             self.position.y + (tile_size - tile_size * scale) // 2))
        else:
            # Draw animal at its exact position with a subtle shadow underneath
            # Add shadow first (slightly offset)
            shadow_surface = self.image.copy()
            shadow_surface.fill((0, 0, 0, 100), None, pygame.BLEND_RGBA_MULT)
            screen.blit(shadow_surface, (self.position.x + 2, self.position.y + 2))
            
            # Then draw the animal
            screen.blit(self.image, (self.position.x, self.position.y))
            
        # Display nutrition percentage instead of status message
        nutrition_percent = int((self.hunger / 50) * 100)
        
        # Define color based on nutrition level
        if nutrition_percent > 70:
            color = (0, 150, 0)  # Green
        elif nutrition_percent > 30:
            color = (255, 165, 0)  # Orange
        else:
            color = (200, 0, 0)  # Red
            
        nutrition_text = font.render(f"{nutrition_percent}%", True, color)
        screen.blit(nutrition_text, (self.position.x + tile_size//2 - nutrition_text.get_width()//2, self.position.y - 20))
        
        # Draw nutrition bar for a clearer visual indicator
        bar_width = 40
        bar_height = 5
        
        # Create a background for the bar
        bar_bg_rect = pygame.Rect(
            self.position.x + tile_size//2 - bar_width//2,
            self.position.y - 10,
            bar_width,
            bar_height
        )
        
        # Draw bar background
        pygame.draw.rect(screen, (100, 100, 100), bar_bg_rect)
        
        # Draw filled portion of bar based on nutrition percentage
        fill_width = int(bar_width * (nutrition_percent / 100))
        bar_fill_rect = pygame.Rect(
            self.position.x + tile_size//2 - bar_width//2,
            self.position.y - 10,
            fill_width,
            bar_height
        )
        
        # Fill with appropriate color
        pygame.draw.rect(screen, color, bar_fill_rect)


class AnimalManager:
    def __init__(self, map_manager):
        self.animals = []
        self.map_manager = map_manager
        self.animal_types = {
            'elephant': ('elephant.png', 'herbivore'),
            'hippo': ('hippo.png', 'herbivore'),
            'lion': ('lion.png', 'carnivore'),
            'cheetah': ('cheetah.png', 'carnivore')
        }

        self.loaded_images = {}
        for name, (filename, _) in self.animal_types.items():
            path = os.path.join("assets", filename)
            if os.path.exists(path):
                image = pygame.image.load(path).convert_alpha()
                image = pygame.transform.scale(image, (TILE_SIZE, TILE_SIZE))
                self.loaded_images[name] = image
            else:
                print(f"Warning: Image for {name} not found at {path}")
                # Create a placeholder image for testing
                placeholder = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)
                placeholder.fill((255, 0, 255))  # Magenta placeholder
                self.loaded_images[name] = placeholder

        if map_manager.is_big_map:
            spawn_positions = {
                'lion': [(10, 10), (15, 12)],
                'cheetah': [(20, 8), (25, 14)],
                'elephant': [(30, 10), (35, 13)],
                'hippo': [(40, 11), (45, 15)]
            }

            for name, positions in spawn_positions.items():
                for pos in positions:
                    x, y = pos
                    image, species = self.animal_types[name]
                    self.animals.append(Animal(x, y, self.loaded_images[name], name, species))
        else:
            spawnable_tiles = map_manager.get_empty_tiles()
            random.shuffle(spawnable_tiles)
            required_animals = ['lion', 'cheetah', 'elephant', 'hippo']
            for name in required_animals:
                if not spawnable_tiles:
                    print("⚠️ Not enough tiles to spawn animals.")
                    break
                x, y = spawnable_tiles.pop()
                image, species = self.animal_types[name]
                self.animals.append(Animal(x, y, self.loaded_images[name], name, species))
        self.current_month = 0

    def update(self, dt, popup_manager, time_manager=None):
        month_progress = dt / 60
        # Track months for reproduction
        self.current_month += month_progress
        month_int = int(self.current_month)
        
        # Get day/night state from time_manager if available
        is_night = False
        if time_manager:
            is_night = time_manager.is_night
            
        for a in self.animals[:]:
            a.update(dt, self.map_manager, self.animals, month_progress, popup_manager, 
                    current_month=month_int, is_night=is_night)

    def draw(self, screen, font):
        for animal in self.animals:
            if not animal.dead:
                animal.draw(screen, 40, font)

    def get_animal_data(self):
        return [{
            "Name": a.name,
            "Age": round(a.age, 1),
            "Hunger": int(a.hunger),
            "Thirst": int(a.thirst),
            "State": a.state,
            "Pos": (int(a.grid_pos.x), int(a.grid_pos.y))
        } for a in self.animals]

    def get_count(self):
        return len(self.animals)
        
    def get_herbivore_count(self):
        """Count the number of living herbivores"""
        return sum(1 for a in self.animals if a.species_type == "herbivore" and not a.dead)
        
    def get_carnivore_count(self):
        """Count the number of living carnivores"""
        return sum(1 for a in self.animals if a.species_type == "carnivore" and not a.dead)


