import pygame
from core.map_manager import TILE_SIZE, HEADER_HEIGHT
from core.tourist_manager import TouristManager
from core.jeep_manager import JeepManager  # Import the new module
from core.hunter_manager import HunterManager  # Import the new hunter manager
from core.animal_manager import AnimalManager  # Import animal manager

class BigMapView:
    def __init__(self, map_manager, screen, animal_manager, popup_manager, time_manager, visitor_manager):
        self.map_manager = map_manager
        self.animal_manager = animal_manager
        self.popup_manager = popup_manager
        self.time_manager = time_manager
        self.visitor_manager = visitor_manager

        self.screen = screen
        self.offset_x = 0
        self.offset_y = 0
        self.scroll_speed = 20

        self.font = pygame.font.SysFont("georgia", 22, bold=True)
        self.small_font = pygame.font.SysFont("arial", 16)

        self.big_map_width = TILE_SIZE * 40
        self.big_map_height = TILE_SIZE * 25
        self.screen_width, self.screen_height = screen.get_size()
        self.header_height = 120

        self.running = True
        self.paused = False
        self.show_animal_status = False
        self.speed = "hour"
        self.dropdown_open = False
        self.difficulty_dropdown_open = False
        self.show_instructions = False
        
        # Game over state
        self.game_over = False
        self.show_game_over = False
        self.game_over_reason = None
        # Game win state
        self.game_won = False
        self.show_game_won = False

        self.scrollbar_thickness = 15
        self.dragging_h = False
        self.dragging_v = False

        self.pause_rect = pygame.Rect(800, 15, 90, 35)
        self.resume_rect = pygame.Rect(900, 15, 100, 35)
        self.exit_rect = pygame.Rect(1010, 15, 90, 35)
        self.dropdown_rect = pygame.Rect(450, 70, 150, 30)
        self.difficulty_rect = pygame.Rect(610, 70, 150, 30)
        self.shop_rect = pygame.Rect(1120, 70, 100, 30)
        self.instructions_rect = pygame.Rect(1000, 70, 100, 30)

        self.capital = 500
        self.selected_item = None
        self.show_shop_panel = False
        self.placing_after_shop = False
        self.item_just_purchased = False

        # Initialize jeep manager
        self.jeep_manager = JeepManager(self.map_manager)
        
        # Initialize hunter manager
        self.hunter_manager = HunterManager(self.map_manager)

        # Update shop items to include ranger
        self.shop_items = [
            {"label": "Tree ($20)", "type": "tree", "cost": 20, "category": "plant"},
            {"label": "Bush ($15)", "type": "bush", "cost": 15, "category": "plant"},
            {"label": "Grass ($10)", "type": "grass", "cost": 10, "category": "plant"},
            {"label": "Pond ($30)", "type": "water", "cost": 30, "category": "plant"},
            {"label": "Elephant ($50)", "type": "elephant", "cost": 50, "category": "animal"},
            {"label": "Lion ($60)", "type": "lion", "cost": 60, "category": "animal"},
            {"label": "Safari Jeep ($100)", "type": "jeep", "cost": 100, "category": "vehicle"},
            {"label": "Ranger ($120)", "type": "ranger", "cost": 120, "category": "staff"}
        ]
        
        # Important: Pass animal_manager to the tourist_manager
        self.tourist_manager = TouristManager(self.map_manager, self.visitor_manager)
        # Set animal_manager reference so tourists can avoid animals
        self.map_manager.animal_manager = self.animal_manager
        # Connect the jeep_manager to the tourist_manager
        self.tourist_manager.set_jeep_manager(self.jeep_manager)
        
        self.notification_queue = []
        self.notification_display_time = 5
        self.notification_timer = 0
        
        # Game winning parameters
        self.difficulty = "Easy"
        self.win_condition = {
            "Easy": {"months": 1, "herbivores": 1, "carnivores": 2},
            "Medium": {"months": 1, "herbivores": 1, "carnivores": 3},
            "Hard": {"months": 1, "herbivores": 1, "carnivores": 4}
        }
        self.consecutive_success_months = 0
        self.previous_check_month = 0

    def update(self, dt):
        if not self.paused and not self.game_over and not self.game_won:
            self.notification_timer += dt
            if self.notification_queue and self.notification_timer >= self.notification_display_time:
                self.notification_queue.pop(0)
                self.notification_timer = 0

            self.animal_manager.update(dt, self.popup_manager, self.time_manager)
            self.time_manager.update(dt)
            self.tourist_manager.update(dt, self.map_manager, self.animal_manager.animals, self.popup_manager)
            
            # Update hunter manager
            self.hunter_manager.update(dt, self.animal_manager, self.popup_manager)
            
            new_revenue = self.tourist_manager.collect_revenue()
            self.capital += new_revenue
            
            # Check win/lose conditions
            current_month = self.time_manager.months
            
            # Only check once per month
            if current_month != self.previous_check_month:
                self.check_win_condition(current_month)
                self.previous_check_month = current_month
            
            # Check for bankruptcy (game over condition)
            if self.capital <= 0:
                self.capital = 0  # Ensure it doesn't go negative for display
                self.game_over = True
                self.show_game_over = True
                self.game_over_reason = "bankruptcy"
                self.popup_manager.add_popup("GAME OVER: You've gone bankrupt!", pygame.Vector2(self.screen_width // 2, self.screen_height // 2))
                
            # Check if all animals are dead (game over condition)
            if self.animal_manager.get_count() == 0:
                self.game_over = True
                self.show_game_over = True
                self.game_over_reason = "animals"
                self.popup_manager.add_popup("GAME OVER: All animals are dead!", pygame.Vector2(self.screen_width // 2, self.screen_height // 2))

    def check_win_condition(self, current_month):
        # Get current game state
        herbivores = self.animal_manager.get_herbivore_count()
        carnivores = self.animal_manager.get_carnivore_count()
        
        # Get thresholds for current difficulty
        thresholds = self.win_condition[self.difficulty]
        
        # Debug print to console
        print(f"Checking win condition: Have {herbivores} herbivores, {carnivores} carnivores")
        print(f"Need: {thresholds['herbivores']} herbivores, {thresholds['carnivores']} carnivores")
        
        # Check if current state meets or exceeds the requirements
        if (herbivores >= thresholds["herbivores"] and 
            carnivores >= thresholds["carnivores"]):
            # Success in this month
            self.consecutive_success_months += 1
            
            # Debug print
            print(f"WIN CONDITIONS MET! Month progress: {self.consecutive_success_months}/{thresholds['months']}")
            
            # Add notification
            self.notification_queue.append(f"Safari thriving! ({self.consecutive_success_months}/{thresholds['months']} months)")
            
            # Check if won (always 1 month for all difficulties)
            if self.consecutive_success_months >= 1:
                print("WIN ACHIEVED! Showing win screen")
                self.game_won = True
                self.show_game_won = True
                self.popup_manager.add_popup("CONGRATULATIONS! YOU WON!", pygame.Vector2(self.screen_width // 2, self.screen_height // 2))
        else:
            # Reset consecutive months if conditions not met
            if self.consecutive_success_months > 0:
                self.notification_queue.append(f"Safari conditions not met! Progress reset.")
            self.consecutive_success_months = 0
            
            # Debug print
            print(f"Win conditions not met: {herbivores}/{thresholds['herbivores']} herb, {carnivores}/{thresholds['carnivores']} carn")
    
    def draw(self):
        map_surface = pygame.Surface((self.big_map_width, self.big_map_height))
        map_surface.fill((245, 222, 179))
        
        # 1. Draw the map background and decorations first
        self.map_manager.draw(map_surface)
        
        # NEW APPROACH: Collect all entities and sort them by Y-position for proper layering
        entities_to_draw = []
        
        # Collect all animals
        for animal in self.animal_manager.animals:
            if not animal.dead:
                entities_to_draw.append({
                    'type': 'animal',
                    'object': animal,
                    'y_pos': animal.position.y,  # Use actual y-position for sorting
                    'draw_func': lambda screen, animal=animal: animal.draw(screen, TILE_SIZE, self.small_font)
                })
        
        # Collect all tourists that aren't in jeeps
        for tourist in self.tourist_manager.tourists:
            if not tourist.is_in_jeep or not tourist.jeep:
                entities_to_draw.append({
                    'type': 'tourist',
                    'object': tourist,
                    'y_pos': tourist.position.y, 
                    'draw_func': lambda screen, tourist=tourist: tourist.draw(screen)
                })
        
        # Collect all jeeps (and their passengers are drawn by the jeep)
        if self.jeep_manager:
            for jeep in self.jeep_manager.jeeps:
                entities_to_draw.append({
                    'type': 'jeep',
                    'object': jeep,
                    'y_pos': jeep.position.y,
                    'draw_func': lambda screen, jeep=jeep: jeep.draw(screen)
                })
                
        # Collect all hunters
        for hunter in self.hunter_manager.hunters:
            entities_to_draw.append({
                'type': 'hunter',
                'object': hunter,
                'y_pos': hunter.position.y,
                'draw_func': lambda screen, hunter=hunter: hunter.draw(screen)
            })
            
        # Collect all rangers
        for ranger in self.hunter_manager.rangers:
            entities_to_draw.append({
                'type': 'ranger',
                'object': ranger,
                'y_pos': ranger.position.y,
                'draw_func': lambda screen, ranger=ranger: ranger.draw(screen)
            })
        
        # Sort all entities by y-position (furthest to closest)
        entities_to_draw.sort(key=lambda e: e['y_pos'])
        
        # Draw all entities in sorted order
        for entity in entities_to_draw:
            entity['draw_func'](map_surface)
            
        # 5. Draw popups on top of everything
        self.popup_manager.draw(map_surface, self.font)
        
        # Apply day/night lighting effect
        lighting_color = self.time_manager.get_lighting_overlay()
        if lighting_color[3] > 0:  # Only if there's any alpha
            lighting_surface = pygame.Surface((self.big_map_width, self.big_map_height), pygame.SRCALPHA)
            lighting_surface.fill(lighting_color)
            map_surface.blit(lighting_surface, (0, 0))
        
        # Blit the entire surface to the screen
        self.screen.blit(map_surface, (-self.offset_x, self.header_height - self.offset_y))

        self.draw_fixed_header()

        pygame.draw.rect(self.screen, (200, 200, 200), self.get_h_scroll_track())
        pygame.draw.rect(self.screen, (160, 160, 160), self.get_h_scroll_rect())
        pygame.draw.rect(self.screen, (200, 200, 200), self.get_v_scroll_track())
        pygame.draw.rect(self.screen, (160, 160, 160), self.get_v_scroll_rect())

        if self.show_shop_panel:
            self.draw_shop_panel()
        elif self.show_instructions:
            self.draw_instructions_panel()
        elif self.placing_after_shop and self.selected_item:
            msg = f"Click to place your {self.selected_item['type']}..."
            tip = self.font.render(msg, True, (0, 0, 0))
            self.screen.blit(tip, (self.screen_width // 2 - tip.get_width() // 2, self.screen_height - 50))

        if self.show_animal_status:
            self.draw_animal_status()

        if self.notification_queue:
            notification_text = self.small_font.render(self.notification_queue[0], True, (255, 255, 255))
            notification_bg = pygame.Rect(15, self.screen_height - 35, notification_text.get_width() + 10, 25)
            pygame.draw.rect(self.screen, (50, 50, 50, 180), notification_bg, border_radius=5)
            self.screen.blit(notification_text, (20, self.screen_height - 30))
            
        # Draw game over screen if game is over
        if self.show_game_over:
            self.draw_game_over()
            
        # Draw game win screen if game is won
        if self.show_game_won:
            self.draw_game_won()

        pygame.display.flip()

    def draw_fixed_header(self):
        pygame.draw.rect(self.screen, (199, 165, 109), (0, 0, self.screen_width, self.header_height))
        pygame.draw.line(self.screen, (120, 100, 80), (0, self.header_height), (self.screen_width, self.header_height), 2)

        self.screen.blit(self.font.render(f"Animals: {self.animal_manager.get_count()}", True, (0, 0, 0)), (20, 10))
        self.screen.blit(self.font.render(f"Visitors: {self.visitor_manager.get_count()}", True, (0, 0, 0)), (20, 40))
        self.screen.blit(self.font.render(f"Capital: ${self.capital}", True, (0, 0, 0)), (20, 70))
        self.screen.blit(self.font.render(f"Tourism: ${self.tourist_manager.get_revenue()}", True, (0, 0, 0)), (220, 70))
        
        time_text = self.font.render(self.time_manager.get_formatted_time(), True, (0, 0, 0))
        time_x = (self.screen_width - time_text.get_width()) // 2
        self.screen.blit(time_text, (time_x, 25))

        # Draw speed dropdown button
        speed_label = f"Speed: {self.speed.capitalize()} ▼"
        pygame.draw.rect(self.screen, (240, 240, 240), self.dropdown_rect, border_radius=6)
        label = self.small_font.render(speed_label, True, (0, 0, 0))
        self.screen.blit(label, (self.dropdown_rect.x + 10, self.dropdown_rect.y + 5))

        # Draw difficulty dropdown button
        difficulty_label = f"Difficulty: {self.difficulty} ▼"
        pygame.draw.rect(self.screen, (240, 240, 240), self.difficulty_rect, border_radius=6)
        label = self.small_font.render(difficulty_label, True, (0, 0, 0))
        self.screen.blit(label, (self.difficulty_rect.x + 10, self.difficulty_rect.y + 5))

        # Draw the dropdown options if open
        if self.dropdown_open:
            options = ["Hour", "Day", "Week"]
            for i, option in enumerate(options):
                opt_rect = pygame.Rect(self.dropdown_rect.x, self.dropdown_rect.y + (i + 1) * 30, self.dropdown_rect.width, 30)
                highlight = (200, 200, 200) if self.speed.lower() == option.lower() else (255, 255, 255)
                pygame.draw.rect(self.screen, highlight, opt_rect)
                pygame.draw.rect(self.screen, (0, 0, 0), opt_rect, 1)
                text = self.small_font.render(option, True, (0, 0, 0))
                self.screen.blit(text, (opt_rect.x + 10, opt_rect.y + 5))
                
        # Draw the difficulty dropdown options if open
        if self.difficulty_dropdown_open:
            options = ["Easy", "Medium", "Hard"]
            for i, option in enumerate(["Easy", "Medium", "Hard"]):
                opt_rect = pygame.Rect(self.difficulty_rect.x, self.difficulty_rect.y + (i + 1) * 30, self.difficulty_rect.width, 30)
                highlight = (200, 200, 200) if self.difficulty == option else (255, 255, 255)
                pygame.draw.rect(self.screen, highlight, opt_rect)
                pygame.draw.rect(self.screen, (0, 0, 0), opt_rect, 1)
                text = self.small_font.render(option, True, (0, 0, 0))
                self.screen.blit(text, (opt_rect.x + 10, opt_rect.y + 5))

        # Draw button background first, then text
        pygame.draw.rect(self.screen, (200, 200, 255), self.instructions_rect, border_radius=6)
        pygame.draw.rect(self.screen, (255, 220, 200), self.shop_rect, border_radius=6)

        # Draw button texts
        instruction_label = self.small_font.render("Instructions", True, (0, 0, 0))
        shop_label = self.small_font.render("Shop", True, (0, 0, 0))
        self.screen.blit(instruction_label, (self.instructions_rect.x + 10, self.instructions_rect.y + 5))
        self.screen.blit(shop_label, (self.shop_rect.x + 30, self.shop_rect.y + 5))

        # Draw game state buttons
        pygame.draw.rect(self.screen, (34, 139, 34), self.pause_rect, border_radius=8)
        pygame.draw.rect(self.screen, (255, 165, 0), self.resume_rect, border_radius=8)
        pygame.draw.rect(self.screen, (178, 34, 34), self.exit_rect, border_radius=8)

        self.screen.blit(self.font.render("Pause", True, (255, 255, 255)), (self.pause_rect.x + 15, self.pause_rect.y + 5))
        self.screen.blit(self.font.render("Resume", True, (255, 255, 255)), (self.resume_rect.x + 8, self.resume_rect.y + 5))
        self.screen.blit(self.font.render("Exit", True, (255, 255, 255)), (self.exit_rect.x + 20, self.exit_rect.y + 5))

    def draw_instructions_panel(self):
        panel = pygame.Rect(300, 150, 400, 500)  # Reduced height
        pygame.draw.rect(self.screen, (240, 248, 255), panel, border_radius=12)
        pygame.draw.rect(self.screen, (70, 130, 180), panel, 3, border_radius=12)
        
        title = self.font.render("📋 SAFARI GUIDE", True, (25, 25, 112))
        self.screen.blit(title, (panel.x + 120, panel.y + 20))
        
        pygame.draw.line(self.screen, (70, 130, 180), (panel.x + 30, panel.y + 60), (panel.x + panel.width - 30, panel.y + 60), 2)
        
        y_offset = 80
        instructions = [
            ("WIN CONDITIONS:", self.small_font, (0, 100, 0)),
            ("Maintain for 1 month:", self.small_font, (25, 25, 112)),
            ("", None, None),
            ("Easy:", self.small_font, (0, 0, 150)),
            ("1+ herbivore, 2+ carnivores", self.small_font, (25, 25, 112)),
            ("", None, None),
            ("Medium:", self.small_font, (0, 0, 150)),
            ("1+ herbivore, 3+ carnivores", self.small_font, (25, 25, 112)),
            ("", None, None),
            ("Hard:", self.small_font, (0, 0, 150)),
            ("1+ herbivore, 4+ carnivores", self.small_font, (25, 25, 112)),
            ("", None, None),
            ("LOSE CONDITIONS:", self.small_font, (150, 0, 0)),
            ("- Bankrupt ($0)", self.small_font, (25, 25, 112)),
            ("- All animals die", self.small_font, (25, 25, 112)),
            ("", None, None),
            ("HUNTERS & RANGERS:", self.small_font, (0, 0, 0)),
            ("- Hunters kill animals", self.small_font, (150, 0, 0)),
            ("- Rangers catch hunters", self.small_font, (0, 100, 0)),
            ("", None, None),
            ("TIPS:", self.small_font, (0, 0, 150)),
            ("- Buy rangers to protect animals", self.small_font, (25, 25, 112)),
            ("- Balance your ecosystem", self.small_font, (25, 25, 112)),
        ]
        
        for text, font, color in instructions:
            if text:
                rendered = font.render(text, True, color)
                self.screen.blit(rendered, (panel.x + 30, panel.y + y_offset))
            y_offset += 20 if text else 10  # Reduced spacing
        
        close_rect = pygame.Rect(panel.x + 150, panel.y + panel.height - 60, 100, 40)
        pygame.draw.rect(self.screen, (220, 20, 60), close_rect, border_radius=8)
        pygame.draw.rect(self.screen, (0, 0, 0), close_rect, 2, border_radius=8)
        close_text = self.font.render("Close", True, (255, 255, 255))
        self.screen.blit(close_text, (close_rect.x + 20, close_rect.y + 8))

    def draw_animal_status(self):
        panel_rect = pygame.Rect(30, self.header_height + 20, 500, 500)  # Increased height for more info
        pygame.draw.rect(self.screen, (250, 250, 255), panel_rect)
        pygame.draw.rect(self.screen, (0, 0, 0), panel_rect, 2)
        title = self.font.render("Safari Status Panel", True, (0, 0, 0))
        self.screen.blit(title, (panel_rect.x + 10, panel_rect.y + 10))

        # Draw animal status
        animal_title = self.small_font.render("Animal Status", True, (0, 100, 0))
        self.screen.blit(animal_title, (panel_rect.x + 10, panel_rect.y + 40))
        
        data = self.animal_manager.get_animal_data()
        y_offset = 70
        headers = ["Name", "Age", "Hunger", "Thirst", "Nutrition %", "Pos"]
        spacing = [60, 40, 60, 60, 100, 80]

        x = panel_rect.x + 10
        for i, head in enumerate(headers):
            self.screen.blit(self.small_font.render(head, True, (0, 0, 0)), (x, panel_rect.y + y_offset))
            x += spacing[i]
        y_offset += 20

        for row in data[:8]:  # Display fewer animals to make room for hunters/rangers
            x = panel_rect.x + 10
            for i, key in enumerate(headers):
                if key == "Nutrition %":
                    # Calculate nutrition percentage from hunger
                    nutrition_percent = int((row["Hunger"] / 50) * 100)
                    # Define color based on nutrition level
                    if nutrition_percent > 70:
                        color = (0, 150, 0)  # Green
                    elif nutrition_percent > 30:
                        color = (255, 165, 0)  # Orange
                    else:
                        color = (200, 0, 0)  # Red
                    self.screen.blit(self.small_font.render(f"{nutrition_percent}%", True, color), (x, panel_rect.y + y_offset))
                else:
                    self.screen.blit(self.small_font.render(str(row[key]), True, (50, 50, 50)), (x, panel_rect.y + y_offset))
                x += spacing[i]
            y_offset += 20
        
        # Draw hunter status
        y_offset += 20
        hunter_title = self.small_font.render("Hunter Status", True, (200, 0, 0))
        self.screen.blit(hunter_title, (panel_rect.x + 10, panel_rect.y + y_offset))
        y_offset += 30
        
        hunter_headers = ["Hunter #", "Position", "State"]
        hunter_spacing = [80, 100, 100]
        
        x = panel_rect.x + 10
        for i, head in enumerate(hunter_headers):
            self.screen.blit(self.small_font.render(head, True, (0, 0, 0)), (x, panel_rect.y + y_offset))
            x += hunter_spacing[i]
        y_offset += 20
        
        for i, hunter in enumerate(self.hunter_manager.hunters):
            x = panel_rect.x + 10
            hunter_data = [
                f"Hunter {i+1}",
                f"({int(hunter.grid_pos.x)}, {int(hunter.grid_pos.y)})",
                hunter.state
            ]
            
            for j, value in enumerate(hunter_data):
                self.screen.blit(self.small_font.render(value, True, (200, 0, 0)), (x, panel_rect.y + y_offset))
                x += hunter_spacing[j]
            y_offset += 20
        
        if not self.hunter_manager.hunters:
            self.screen.blit(self.small_font.render("No hunters present", True, (0, 100, 0)), 
                            (panel_rect.x + 10, panel_rect.y + y_offset))
            y_offset += 20
        
        # Draw ranger status
        y_offset += 20
        ranger_title = self.small_font.render("Ranger Status", True, (0, 100, 0))
        self.screen.blit(ranger_title, (panel_rect.x + 10, panel_rect.y + y_offset))
        y_offset += 30
        
        ranger_headers = ["Ranger #", "Position", "State"]
        ranger_spacing = [80, 100, 100]
        
        x = panel_rect.x + 10
        for i, head in enumerate(ranger_headers):
            self.screen.blit(self.small_font.render(head, True, (0, 0, 0)), (x, panel_rect.y + y_offset))
            x += ranger_spacing[i]
        y_offset += 20
        
        for i, ranger in enumerate(self.hunter_manager.rangers):
            x = panel_rect.x + 10
            ranger_data = [
                f"Ranger {i+1}",
                f"({int(ranger.grid_pos.x)}, {int(ranger.grid_pos.y)})",
                ranger.state
            ]
            
            for j, value in enumerate(ranger_data):
                self.screen.blit(self.small_font.render(value, True, (0, 100, 0)), (x, panel_rect.y + y_offset))
                x += ranger_spacing[j]
            y_offset += 20
        
        if not self.hunter_manager.rangers:
            self.screen.blit(self.small_font.render("No rangers deployed - buy them in the shop", True, (200, 0, 0)), 
                            (panel_rect.x + 10, panel_rect.y + y_offset))

    def get_h_scroll_track(self):
        return pygame.Rect(0, self.screen_height - self.scrollbar_thickness, self.screen_width, self.scrollbar_thickness)

    def get_h_scroll_rect(self):
        width = self.screen_width * (self.screen_width / self.big_map_width)
        left = (self.offset_x / self.big_map_width) * self.screen_width
        return pygame.Rect(left, self.screen_height - self.scrollbar_thickness, width, self.scrollbar_thickness)

    def get_v_scroll_track(self):
        return pygame.Rect(self.screen_width - self.scrollbar_thickness, 0, self.scrollbar_thickness, self.screen_height)

    def get_v_scroll_rect(self):
        height = self.screen_height * (self.screen_height / self.big_map_height)
        top = (self.offset_y / self.big_map_height) * self.screen_height
        return pygame.Rect(self.screen_width - self.scrollbar_thickness, top, self.scrollbar_thickness, height)

    def draw_shop_panel(self):
        panel = pygame.Rect(300, 150, 400, 550)
        pygame.draw.rect(self.screen, (250, 240, 230), panel, border_radius=12)
        pygame.draw.rect(self.screen, (0, 0, 0), panel, 2)

        title = self.font.render("🛒 Safari Shop", True, (0, 0, 0))
        self.screen.blit(title, (panel.x + 100, panel.y + 20))

        for i, item in enumerate(self.shop_items):
            item_rect = pygame.Rect(320, 200 + i * 50, 300, 40)
            pygame.draw.rect(self.screen, (255, 255, 255), item_rect, border_radius=6)
            pygame.draw.rect(self.screen, (0, 0, 0), item_rect, 1)
            label = self.small_font.render(item["label"], True, (0, 0, 0))
            self.screen.blit(label, (item_rect.x + 10, item_rect.y + 10))

        if self.item_just_purchased:
            confirm = self.small_font.render("✔️ Purchased! Click Back to place it", True, (0, 128, 0))
            self.screen.blit(confirm, (panel.x + 60, panel.y + 400))

        back_rect = pygame.Rect(370, 600, 200, 50)
        pygame.draw.rect(self.screen, (180, 180, 255), back_rect, border_radius=10)
        pygame.draw.rect(self.screen, (0, 0, 0), back_rect, 2)
        back_label = self.font.render("Back to Map", True, (0, 0, 0))
        self.screen.blit(back_label, (back_rect.x + 20, back_rect.y + 10))

    def handle_events(self, events):
        for event in events:
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                elif event.key == pygame.K_TAB:
                    self.show_animal_status = not self.show_animal_status
                # For debugging: press 'w' to trigger win condition
                elif event.key == pygame.K_w:
                    print("Debug win triggered by 'w' key")
                    self.game_won = True
                    self.show_game_won = True
            elif event.type == pygame.MOUSEBUTTONDOWN:
                mx, my = event.pos
                
                # Handle game over screen interactions
                if self.show_game_over:
                    if hasattr(self, 'restart_button') and self.restart_button.collidepoint(mx, my):
                        self.restart_game()
                        return
                    elif hasattr(self, 'exit_game_button') and self.exit_game_button.collidepoint(mx, my):
                        self.running = False
                        return
                
                # Handle game win screen interactions
                if self.show_game_won:
                    if hasattr(self, 'continue_button') and self.continue_button.collidepoint(mx, my):
                        self.show_game_won = False
                        self.restart_game()
                        return
                    elif hasattr(self, 'exit_win_button') and self.exit_win_button.collidepoint(mx, my):
                        self.running = False
                        return
                
                if self.pause_rect.collidepoint(mx, my):
                    self.paused = True
                elif self.resume_rect.collidepoint(mx, my):
                    self.paused = False
                elif self.exit_rect.collidepoint(mx, my):
                    self.running = False
                elif self.dropdown_rect.collidepoint(mx, my):
                    self.dropdown_open = not self.dropdown_open
                    self.difficulty_dropdown_open = False
                elif self.difficulty_rect.collidepoint(mx, my):
                    self.difficulty_dropdown_open = not self.difficulty_dropdown_open
                    self.dropdown_open = False
                elif self.shop_rect.collidepoint(mx, my):
                    self.show_shop_panel = True
                    self.show_instructions = False
                    self.selected_item = None
                    self.item_just_purchased = False
                    self.placing_after_shop = False
                elif self.instructions_rect.collidepoint(mx, my):
                    self.show_instructions = True
                    self.show_shop_panel = False
                elif self.dropdown_open:
                    for i, option in enumerate(["Hour", "Day", "Week"]):
                        opt_rect = pygame.Rect(self.dropdown_rect.x, self.dropdown_rect.y + (i + 1) * 30, self.dropdown_rect.width, 30)
                        if opt_rect.collidepoint(mx, my):
                            # Update both the view's speed property and the time_manager's speed
                            self.speed = option
                            self.time_manager.speed = option.lower()
                            # Print confirmation for debugging
                            print(f"Speed changed to: {option}")
                            self.dropdown_open = False
                elif self.difficulty_dropdown_open:
                    for i, option in enumerate(["Easy", "Medium", "Hard"]):
                        opt_rect = pygame.Rect(self.difficulty_rect.x, self.difficulty_rect.y + (i + 1) * 30, self.difficulty_rect.width, 30)
                        if opt_rect.collidepoint(mx, my):
                            # Update the difficulty
                            self.difficulty = option
                            self.consecutive_success_months = 0  # Reset progress when difficulty changes
                            self.notification_queue.append(f"Difficulty changed to {option}. Win progress reset.")
                            self.difficulty_dropdown_open = False

                if self.show_shop_panel:
                    for i, item in enumerate(self.shop_items):
                        item_rect = pygame.Rect(320, 200 + i * 50, 300, 40)
                        if item_rect.collidepoint(mx, my) and self.capital >= item["cost"]:
                            self.selected_item = item
                            self.item_just_purchased = True
                            return

                    back_rect = pygame.Rect(370, 600, 200, 50)
                    if back_rect.collidepoint(mx, my):
                        if self.item_just_purchased:
                            self.item_just_purchased = False
                        elif self.selected_item:
                            self.show_shop_panel = False
                            self.placing_after_shop = True
                        return

                elif self.placing_after_shop and self.selected_item:
                    tile_x = (mx + self.offset_x) // TILE_SIZE
                    tile_y = ((my + self.offset_y - self.header_height) // TILE_SIZE)
                    tile = (tile_x, tile_y)
                    blocked = [d["pos"] for d in self.map_manager.decorations] + self.map_manager.road_path
                    if tile not in blocked:
                        if self.selected_item["category"] == "plant":
                            self.map_manager.decorations.append({"type": self.selected_item["type"], "pos": tile})
                        elif self.selected_item["category"] == "animal":
                            from core.animal_manager import Animal
                            image = self.animal_manager.loaded_images.get(self.selected_item["type"])
                            species = "herbivore" if self.selected_item["type"] == "elephant" else "carnivore"
                            animal = Animal(tile[0], tile[1], image, self.selected_item["type"], species)
                            self.animal_manager.animals.append(animal)
                        elif self.selected_item["category"] == "vehicle" and self.selected_item["type"] == "jeep":
                            # Place a jeep
                            self.jeep_manager.add_jeep(tile)
                            self.notification_queue.append("Jeep added! Tourists will use it for safari tours.")
                        elif self.selected_item["category"] == "staff" and self.selected_item["type"] == "ranger":
                            # Place a ranger
                            self.hunter_manager.add_ranger(tile)
                            self.notification_queue.append("Ranger added! They will patrol and catch hunters.")
                            
                        self.capital -= self.selected_item["cost"]
                        self.selected_item = None
                        self.placing_after_shop = False

                if self.show_instructions:
                    panel = pygame.Rect(300, 150, 400, 550)
                    close_rect = pygame.Rect(panel.x + 150, panel.y + panel.height - 60, 100, 40)
                    if close_rect.collidepoint(mx, my):
                        self.show_instructions = False

                if self.get_h_scroll_rect().collidepoint(mx, my):
                    self.dragging_h = True
                if self.get_v_scroll_rect().collidepoint(mx, my):
                    self.dragging_v = True

            elif event.type == pygame.MOUSEBUTTONUP:
                self.dragging_h = False
                self.dragging_v = False
            elif event.type == pygame.MOUSEMOTION:
                if self.dragging_h:
                    self.offset_x = int((event.pos[0] / self.screen_width) * self.big_map_width)
                    self.offset_x = max(0, min(self.offset_x, self.big_map_width - self.screen_width))
                if self.dragging_v:
                    self.offset_y = int((event.pos[1] / self.screen_height) * self.big_map_height)
                    self.offset_y = max(0, min(self.offset_y, self.big_map_height - self.screen_height))

        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT]:
            self.offset_x = max(self.offset_x - self.scroll_speed, 0)
        if keys[pygame.K_RIGHT]:
            self.offset_x = min(self.offset_x + self.scroll_speed, self.big_map_width - self.screen_width)
        if keys[pygame.K_UP]:
            self.offset_y = max(self.offset_y - self.scroll_speed, 0)
        if keys[pygame.K_DOWN]:
            self.offset_y = min(self.offset_y + self.scroll_speed, self.big_map_height - self.screen_height)
            
    def restart_game(self):
        """Reset the game state to start a new game"""
        # Reset game state variables
        self.game_over = False
        self.show_game_over = False
        self.game_over_reason = None
        self.game_won = False
        self.show_game_won = False
        self.capital = 500  # Reset starting capital
        
        # Reset time
        self.time_manager.time = 10  # 10 AM
        self.time_manager.months = 0
        
        # Clear animals and create new ones
        self.animal_manager = AnimalManager(self.map_manager)
        
        # Reset tourist manager
        self.tourist_manager = TouristManager(self.map_manager, self.visitor_manager)
        self.tourist_manager.set_jeep_manager(self.jeep_manager)
        
        # Reset visitor count
        self.visitor_manager.reset()
        
        # Reset jeep manager
        self.jeep_manager = JeepManager(self.map_manager)
        
        # Reset hunter manager
        self.hunter_manager = HunterManager(self.map_manager)
        
        # Clear notifications
        self.notification_queue = []
        
        # Add a startup notification
        self.notification_queue.append("Game restarted! Starting with $500 capital.")
        
        # Connect the managers back together
        self.map_manager.animal_manager = self.animal_manager

    def draw_game_over(self):
        # Semi-transparent overlay
        overlay = pygame.Surface((self.screen_width, self.screen_height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))  # Dark semi-transparent overlay
        self.screen.blit(overlay, (0, 0))
        
        # Game over panel
        panel_width = 500
        panel_height = 300
        panel_x = (self.screen_width - panel_width) // 2
        panel_y = (self.screen_height - panel_height) // 2
        
        panel = pygame.Rect(panel_x, panel_y, panel_width, panel_height)
        pygame.draw.rect(self.screen, (220, 220, 220), panel, border_radius=15)
        pygame.draw.rect(self.screen, (100, 100, 100), panel, 3, border_radius=15)
        
        # Title
        title_font = pygame.font.SysFont("georgia", 36, bold=True)
        title = title_font.render("GAME OVER", True, (200, 0, 0))
        self.screen.blit(title, (panel_x + (panel_width - title.get_width()) // 2, panel_y + 30))
        
        # Message
        message_font = pygame.font.SysFont("georgia", 24)
        
        # Show different message based on game over reason
        if hasattr(self, 'game_over_reason') and self.game_over_reason == "animals":
            message = message_font.render("All your animals have died!", True, (0, 0, 0))
        else:
            message = message_font.render("You've gone bankrupt!", True, (0, 0, 0))
            
        self.screen.blit(message, (panel_x + (panel_width - message.get_width()) // 2, panel_y + 100))
        
        # Stats
        stats_text = [
            f"Total Visitors: {self.visitor_manager.get_count()}",
            f"Total Animals: {self.animal_manager.get_count()}",
            f"Months Survived: {self.time_manager.months}"
        ]
        
        for i, text in enumerate(stats_text):
            stat = self.small_font.render(text, True, (50, 50, 50))
            self.screen.blit(stat, (panel_x + (panel_width - stat.get_width()) // 2, panel_y + 140 + i * 25))
        
        # Restart button
        self.restart_button = pygame.Rect(panel_x + 100, panel_y + 230, 140, 40)
        pygame.draw.rect(self.screen, (0, 150, 0), self.restart_button, border_radius=8)
        restart_text = self.font.render("Restart", True, (255, 255, 255))
        self.screen.blit(restart_text, (self.restart_button.x + (self.restart_button.width - restart_text.get_width()) // 2, 
                                         self.restart_button.y + (self.restart_button.height - restart_text.get_height()) // 2))
                                         
        # Exit button
        self.exit_game_button = pygame.Rect(panel_x + 260, panel_y + 230, 140, 40)
        pygame.draw.rect(self.screen, (150, 0, 0), self.exit_game_button, border_radius=8)
        exit_text = self.font.render("Exit", True, (255, 255, 255))
        self.screen.blit(exit_text, (self.exit_game_button.x + (self.exit_game_button.width - exit_text.get_width()) // 2, 
                                     self.exit_game_button.y + (self.exit_game_button.height - exit_text.get_height()) // 2))

    def draw_game_won(self):
        # Semi-transparent overlay
        overlay = pygame.Surface((self.screen_width, self.screen_height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))  # Dark semi-transparent overlay
        self.screen.blit(overlay, (0, 0))
        
        # Game win panel
        panel_width = 500
        panel_height = 350
        panel_x = (self.screen_width - panel_width) // 2
        panel_y = (self.screen_height - panel_height) // 2
        
        panel = pygame.Rect(panel_x, panel_y, panel_width, panel_height)
        pygame.draw.rect(self.screen, (220, 240, 220), panel, border_radius=15)
        pygame.draw.rect(self.screen, (50, 150, 50), panel, 3, border_radius=15)
        
        # Title
        title_font = pygame.font.SysFont("georgia", 36, bold=True)
        title = title_font.render("CONGRATULATIONS!", True, (0, 120, 0))
        self.screen.blit(title, (panel_x + (panel_width - title.get_width()) // 2, panel_y + 30))
        
        # Message
        message_font = pygame.font.SysFont("georgia", 24)
        messages = [
            f"You've successfully managed your safari for 1 month",
            f"on {self.difficulty} difficulty!",
            "",
            f"Your safari has {self.animal_manager.get_herbivore_count()} herbivores and", 
            f"{self.animal_manager.get_carnivore_count()} carnivores thriving in harmony!"
        ]
        
        for i, msg in enumerate(messages):
            line = message_font.render(msg, True, (0, 0, 0))
            self.screen.blit(line, (panel_x + (panel_width - line.get_width()) // 2, panel_y + 90 + i * 30))
        
        # Buttons
        button_width = 150
        button_height = 40
        
        self.continue_button = pygame.Rect(panel_x + 80, panel_y + panel_height - 60, button_width, button_height)
        self.exit_win_button = pygame.Rect(panel_x + panel_width - 80 - button_width, panel_y + panel_height - 60, button_width, button_height)
        
        pygame.draw.rect(self.screen, (50, 150, 50), self.continue_button, border_radius=8)
        pygame.draw.rect(self.screen, (150, 50, 50), self.exit_win_button, border_radius=8)
        
        continue_text = self.font.render("New Game", True, (255, 255, 255))
        exit_text = self.font.render("Exit Game", True, (255, 255, 255))
        
        self.screen.blit(continue_text, (
            self.continue_button.x + (button_width - continue_text.get_width()) // 2,
            self.continue_button.y + (button_height - continue_text.get_height()) // 2
        ))
        
        self.screen.blit(exit_text, (
            self.exit_win_button.x + (button_width - exit_text.get_width()) // 2,
            self.exit_win_button.y + (button_height - exit_text.get_height()) // 2
        ))