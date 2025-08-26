import pygame
import sys
from core.time_manager import TimeManager
from core.map_manager import MapManager, HEADER_HEIGHT
from core.animal_manager import AnimalManager
from core.event_handler import EventHandler
from core.popup_manager import PopupManager
from core.big_map_view import BigMapView
from core.visitor_manager import VisitorManager
from core.hunter_manager import HunterManager


class Game:
    def __init__(self, screen):
        self.screen = screen
        self.time_manager = TimeManager()

        self.visitor_manager = VisitorManager()
        
        self.map_manager = MapManager()
        self.animal_manager = AnimalManager(self.map_manager)
        self.event_handler = EventHandler(self.time_manager)
        self.popup_manager = PopupManager()
        
        # Initialize hunter manager for the main game
        self.hunter_manager = HunterManager(self.map_manager)

        self.paused = False
        self.show_exit_prompt = False
        self.show_animal_status = False
        self.is_muted = False
        self.dropdown_open = False
        self.dropdown_rect = None
        
        # Game state variables
        self.game_over = False
        self.show_game_over = False
        self.capital = 500  # Start with 500 capital
        
        # Add game win variables
        self.game_won = False
        self.show_game_won = False
        self.difficulty = 'easy'  # Default difficulty
        
        # Win condition parameters
        self.consecutive_months = 0
        self.difficulty_thresholds = {
            'easy': {'months': 1, 'herbivores': 2, 'carnivores': 2, 'capital': 1000},
            'medium': {'months': 2, 'herbivores': 3, 'carnivores': 3, 'capital': 2000},
            'hard': {'months': 3, 'herbivores': 4, 'carnivores': 4, 'capital': 4000}
        }
        self.previous_check_month = 0

        self.font = pygame.font.SysFont("georgia", 22, bold=True)
        self.small_font = pygame.font.SysFont("arial", 16)

        self.mute_icon = pygame.image.load("assets/mute.png").convert_alpha()
        self.unmute_icon = pygame.image.load("assets/unmute.png").convert_alpha()
        self.mute_icon = pygame.transform.scale(self.mute_icon, (30, 30))
        self.unmute_icon = pygame.transform.scale(self.unmute_icon, (30, 30))

        self.big_map_view = None

    def update(self, dt):
        if self.big_map_view:
            self.big_map_view.update(dt)
        elif not self.paused and not self.show_exit_prompt and not self.game_over and not self.game_won:
            self.time_manager.update(dt)
            self.animal_manager.update(dt, self.popup_manager, self.time_manager)
            
            # Update hunter manager
            self.hunter_manager.update(dt, self.animal_manager, self.popup_manager)
            
            self.popup_manager.update(dt)

            # Check win condition
            current_month = self.time_manager.months
            
            # Only check once per month
            if current_month != self.previous_check_month:
                self.check_win_condition(current_month)
                self.previous_check_month = current_month
            
            # Check bankrupt condition
            if self.capital <= 0:
                self.capital = 0  # Ensure it doesn't go negative for display
                self.game_over = True
                self.show_game_over = True
                self.popup_manager.add_popup("GAME OVER: You've gone bankrupt!", 
                                       pygame.Vector2(self.screen.get_width() // 2, self.screen.get_height() // 2))
                                       
    def check_win_condition(self, current_month):
        # Get current game state
        herbivores = self.animal_manager.get_herbivore_count()
        carnivores = self.animal_manager.get_carnivore_count()
        
        # Get thresholds for current difficulty
        thresholds = self.difficulty_thresholds[self.difficulty]
        
        # Check if current state meets or exceeds the requirements
        if (herbivores >= thresholds["herbivores"] and 
            carnivores >= thresholds["carnivores"] and
            self.capital >= thresholds["capital"]):
            # Success in this month
            self.consecutive_months += 1
            self.popup_manager.add_popup(f"Safari thriving! ({self.consecutive_months}/{thresholds['months']} months)", 
                                       pygame.Vector2(self.screen.get_width() // 2, self.screen.get_height() // 2))
        else:
            if self.consecutive_months > 0:
                self.popup_manager.add_popup(f"Safari conditions not met! Progress reset from {self.consecutive_months} months", 
                                       pygame.Vector2(self.screen.get_width() // 2, self.screen.get_height() // 2))
            self.consecutive_months = 0
        
        # Check if won
        if self.consecutive_months >= thresholds["months"]:
            self.game_won = True
            self.show_game_won = True
            self.popup_manager.add_popup("CONGRATULATIONS! You've won the game!", 
                                       pygame.Vector2(self.screen.get_width() // 2, self.screen.get_height() // 2))

    def draw(self):
        if self.big_map_view:
            self.big_map_view.draw()
            return

        pygame.draw.rect(self.screen, (199, 165, 109), pygame.Rect(0, 0, self.screen.get_width(), HEADER_HEIGHT))

        left_x = 20
        self.screen.blit(self.font.render(f"Animals: {self.animal_manager.get_count()}", True, (0, 0, 0)), (left_x, 10))
        tab_text = "[TAB] Show Status" if not self.show_animal_status else "[TAB] Hide Status"
        self.screen.blit(self.font.render(tab_text, True, (0, 0, 0)), (left_x, 40))

        # Show capital and hunters/rangers
        self.screen.blit(self.font.render(f"Capital: ${self.capital}", True, (0, 0, 0)), (left_x, 70))
        
        # Speed dropdown
        speed_btn_width = 150
        speed_btn_height = 30
        speed_label = f"Speed: {self.time_manager.speed.capitalize()} ▼"
        self.dropdown_rect = pygame.Rect(left_x + 200, 70, speed_btn_width, speed_btn_height)
        pygame.draw.rect(self.screen, (240, 240, 240), self.dropdown_rect, border_radius=6)
        pygame.draw.rect(self.screen, (0, 0, 0), self.dropdown_rect, 1)
        label = self.small_font.render(speed_label, True, (0, 0, 0))
        self.screen.blit(label, (self.dropdown_rect.x + 10, self.dropdown_rect.y + 5))

        if self.dropdown_open:
            options = ["hour", "day", "week"]
            for i, option in enumerate(options):
                opt_rect = pygame.Rect(self.dropdown_rect.x, self.dropdown_rect.y + (i + 1) * speed_btn_height, speed_btn_width, speed_btn_height)
                highlight = (200, 200, 200) if self.time_manager.speed == option else (255, 255, 255)
                pygame.draw.rect(self.screen, highlight, opt_rect)
                pygame.draw.rect(self.screen, (0, 0, 0), opt_rect, 1)
                text = self.small_font.render(option.capitalize(), True, (0, 0, 0))
                self.screen.blit(text, (opt_rect.x + 10, opt_rect.y + 5))

        # Time info
        time_text = self.font.render(self.time_manager.get_formatted_time(), True, (0, 0, 0))
        time_x = (self.screen.get_width() - time_text.get_width()) // 2
        self.screen.blit(time_text, (time_x, 25))

        # Buttons
        button_width = 90
        button_height = 35
        spacing = 15
        right_margin = 20

        self.exit_rect = pygame.Rect(self.screen.get_width() - button_width - right_margin, 10, button_width, button_height)
        self.resume_rect = pygame.Rect(self.exit_rect.x - button_width - spacing, 10, button_width, button_height)
        self.pause_rect = pygame.Rect(self.resume_rect.x - button_width - spacing, 10, button_width, button_height)
        self.mute_rect = pygame.Rect(self.pause_rect.x - button_width - spacing, 10, button_width, button_height)

        pygame.draw.rect(self.screen, (34, 139, 34), self.pause_rect, border_radius=8)
        pygame.draw.rect(self.screen, (255, 165, 0), self.resume_rect, border_radius=8)
        pygame.draw.rect(self.screen, (178, 34, 34), self.exit_rect, border_radius=8)

        self.screen.blit(self.font.render("Pause", True, (255, 255, 255)), self.pause_rect.move(15, 5))
        self.screen.blit(self.font.render("Resume", True, (255, 255, 255)), self.resume_rect.move(8, 5))
        self.screen.blit(self.font.render("Exit", True, (255, 255, 255)), self.exit_rect.move(20, 5))

        icon = self.unmute_icon if self.is_muted else self.mute_icon
        self.screen.blit(icon, (
            self.mute_rect.x + (button_width - icon.get_width()) // 2,
            self.mute_rect.y + (button_height - icon.get_height()) // 2
        ))

        # Big Map button
        self.big_map_button_rect = pygame.Rect(self.exit_rect.x, self.exit_rect.bottom + 10, 110, 35)
        pygame.draw.rect(self.screen, (70, 130, 180), self.big_map_button_rect, border_radius=8)
        text = self.font.render("Big Map", True, (255, 255, 255))
        self.screen.blit(text, (
            self.big_map_button_rect.x + (self.big_map_button_rect.width - text.get_width()) // 2,
            self.big_map_button_rect.y + 4
        ))

        pygame.draw.line(self.screen, (120, 100, 80), (0, HEADER_HEIGHT), (self.screen.get_width(), HEADER_HEIGHT), 2)

        # Create a map surface to apply lighting effects
        map_surface = pygame.Surface((self.screen.get_width(), self.screen.get_height() - HEADER_HEIGHT))
        map_surface.fill((245, 222, 179))
        
        self.map_manager.draw(map_surface)
        self.animal_manager.draw(map_surface, self.small_font)
        
        # Apply day/night lighting effect to map
        lighting_color = self.time_manager.get_lighting_overlay()
        if lighting_color[3] > 0:  # Only if there's any alpha
            lighting_surface = pygame.Surface((map_surface.get_width(), map_surface.get_height()), pygame.SRCALPHA)
            lighting_surface.fill(lighting_color)
            map_surface.blit(lighting_surface, (0, 0))
            
        # Draw the map with lighting to the screen
        self.screen.blit(map_surface, (0, HEADER_HEIGHT))
        
        # Draw popups on top of everything
        self.popup_manager.draw(self.screen, self.font)

        if self.show_exit_prompt:
            self.draw_exit_prompt()
        if self.show_animal_status:
            self.draw_animal_status()
            
        # Draw game over screen if applicable
        if self.show_game_over:
            self.draw_game_over()
            
        # Draw game win screen if applicable
        if self.show_game_won:
            self.draw_game_won()

        pygame.display.flip()
        
    def draw_game_over(self):
        # Semi-transparent overlay
        overlay = pygame.Surface((self.screen.get_width(), self.screen.get_height()), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))  # Dark semi-transparent overlay
        self.screen.blit(overlay, (0, 0))
        
        # Game over panel
        panel_width = 500
        panel_height = 300
        panel_x = (self.screen.get_width() - panel_width) // 2
        panel_y = (self.screen.get_height() - panel_height) // 2
        
        panel = pygame.Rect(panel_x, panel_y, panel_width, panel_height)
        pygame.draw.rect(self.screen, (220, 220, 220), panel, border_radius=15)
        pygame.draw.rect(self.screen, (100, 100, 100), panel, 3, border_radius=15)
        
        # Title
        title_font = pygame.font.SysFont("georgia", 36, bold=True)
        title = title_font.render("GAME OVER", True, (200, 0, 0))
        self.screen.blit(title, (panel_x + (panel_width - title.get_width()) // 2, panel_y + 30))
        
        # Message
        message_font = pygame.font.SysFont("georgia", 24)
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
        overlay = pygame.Surface((self.screen.get_width(), self.screen.get_height()), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))  # Dark semi-transparent overlay
        self.screen.blit(overlay, (0, 0))
        
        # Game win panel
        panel_width = 500
        panel_height = 350
        panel_x = (self.screen.get_width() - panel_width) // 2
        panel_y = (self.screen.get_height() - panel_height) // 2
        
        panel = pygame.Rect(panel_x, panel_y, panel_width, panel_height)
        pygame.draw.rect(self.screen, (220, 240, 220), panel, border_radius=15)
        pygame.draw.rect(self.screen, (50, 150, 50), panel, 3, border_radius=15)
        
        # Title
        title_font = pygame.font.SysFont("georgia", 36, bold=True)
        title = title_font.render("CONGRATULATIONS!", True, (0, 120, 0))
        self.screen.blit(title, (panel_x + (panel_width - title.get_width()) // 2, panel_y + 30))
        
        # Message
        message_font = pygame.font.SysFont("georgia", 24)
        
        thresholds = self.difficulty_thresholds[self.difficulty]
        messages = [
            f"You've successfully managed your safari for",
            f"{thresholds['months']} consecutive months on {self.difficulty.capitalize()} difficulty!",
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

    def handle_events(self, events):
        if self.big_map_view:
            self.big_map_view.handle_events(events)
            for event in events:
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    self.big_map_view = None
            return

        self.event_handler.handle_events(events)
        for event in events:
            if event.type == pygame.MOUSEBUTTONDOWN:
                mx, my = event.pos
                
                # Handle game over screen interactions
                if self.show_game_over:
                    if hasattr(self, 'restart_button') and self.restart_button.collidepoint(mx, my):
                        self.restart_game()
                        return
                    elif hasattr(self, 'exit_game_button') and self.exit_game_button.collidepoint(mx, my):
                        pygame.quit()
                        sys.exit()
                        return
                        
                # Handle game win screen interactions
                if self.show_game_won:
                    if hasattr(self, 'continue_button') and self.continue_button.collidepoint(mx, my):
                        self.restart_game()
                        return
                    elif hasattr(self, 'exit_win_button') and self.exit_win_button.collidepoint(mx, my):
                        pygame.quit()
                        sys.exit()
                        return
                
                if not self.show_exit_prompt:
                    if self.pause_rect.collidepoint(mx, my):
                        self.paused = True
                    elif self.resume_rect.collidepoint(mx, my):
                        self.paused = False
                    elif self.exit_rect.collidepoint(mx, my):
                        self.show_exit_prompt = True
                    elif self.mute_rect.collidepoint(mx, my):
                        self.toggle_sound()
                    elif self.big_map_button_rect.collidepoint(mx, my):
                        self.toggle_big_map()
                    elif self.dropdown_rect.collidepoint(mx, my):
                        self.dropdown_open = not self.dropdown_open
                    elif self.dropdown_open:
                        options = ["hour", "day", "week"]
                        for i, option in enumerate(options):
                            opt_rect = pygame.Rect(self.dropdown_rect.x, self.dropdown_rect.y + (i + 1) * 30, self.dropdown_rect.width, 30)
                            if opt_rect.collidepoint(mx, my):
                                self.time_manager.speed = option
                                self.dropdown_open = False
                                break
                    else:
                        self.dropdown_open = False
                else:
                    if self.yes_rect.collidepoint(mx, my):
                        pygame.quit()
                        sys.exit()
                    elif self.no_rect.collidepoint(mx, my):
                        self.show_exit_prompt = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_TAB:
                    self.show_animal_status = not self.show_animal_status
                elif event.key == pygame.K_d:
                    # Debug key to cycle difficulties
                    if self.difficulty == 'easy':
                        self.difficulty = 'medium'
                    elif self.difficulty == 'medium':
                        self.difficulty = 'hard'
                    else:
                        self.difficulty = 'easy'
                    self.consecutive_months = 0
                    self.popup_manager.add_popup(f"Difficulty set to {self.difficulty}", 
                                               pygame.Vector2(self.screen.get_width() // 2, self.screen.get_height() // 2))
                    
    def restart_game(self):
        """Reset the game state to start a new game"""
        # Reset game state variables
        self.game_over = False
        self.show_game_over = False
        self.game_won = False
        self.show_game_won = False
        self.capital = 500  # Reset starting capital
        
        # Reset time
        self.time_manager = TimeManager()
        
        # Clear animals and create new ones
        self.animal_manager = AnimalManager(self.map_manager)
        
        # Reset hunter manager
        self.hunter_manager = HunterManager(self.map_manager)
        
        # Reset popup manager
        self.popup_manager = PopupManager()
        
        # Reset consecutive months counter
        self.consecutive_months = 0
        self.previous_check_month = 0
        
        # Show restart notification
        self.popup_manager.add_popup("Game restarted!", pygame.Vector2(self.screen.get_width() // 2, self.screen.get_height() // 2))

    def draw_exit_prompt(self):
        prompt_bg = pygame.Rect(390, 200, 500, 180)
        pygame.draw.rect(self.screen, (255, 255, 224), prompt_bg)
        pygame.draw.rect(self.screen, (0, 0, 0), prompt_bg, 2)
        self.screen.blit(self.font.render("Are you sure you want to exit the game?", True, (0, 0, 0)), (prompt_bg.x + 50, prompt_bg.y + 40))

        self.yes_rect = pygame.Rect(prompt_bg.x + 100, prompt_bg.y + 100, 100, 40)
        self.no_rect = pygame.Rect(prompt_bg.x + 300, prompt_bg.y + 100, 100, 40)
        pygame.draw.rect(self.screen, (34, 139, 34), self.yes_rect)
        pygame.draw.rect(self.screen, (178, 34, 34), self.no_rect)

        self.screen.blit(self.font.render("Yes", True, (255, 255, 255)), self.yes_rect.move(25, 5))
        self.screen.blit(self.font.render("No", True, (255, 255, 255)), self.no_rect.move(30, 5))

    def draw_animal_status(self):
        panel_rect = pygame.Rect(30, HEADER_HEIGHT + 20, 500, 400)
        pygame.draw.rect(self.screen, (250, 250, 255), panel_rect)
        pygame.draw.rect(self.screen, (0, 0, 0), panel_rect, 2)
        title = self.font.render("Animal Status Panel", True, (0, 0, 0))
        self.screen.blit(title, (panel_rect.x + 10, panel_rect.y + 10))

        data = self.animal_manager.get_animal_data()
        y_offset = 50
        headers = ["Name", "Age", "Hunger", "Thirst", "Nutrition %", "Pos"]
        spacing = [60, 40, 60, 60, 100, 80]

        x = panel_rect.x + 10
        for i, head in enumerate(headers):
            self.screen.blit(self.small_font.render(head, True, (0, 0, 0)), (x, panel_rect.y + y_offset))
            x += spacing[i]
        y_offset += 20

        for row in data[:10]:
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

    def toggle_sound(self):
        self.is_muted = not self.is_muted
        pygame.mixer.music.set_volume(0.0 if self.is_muted else 0.5)

    def toggle_big_map(self):
        if self.big_map_view:
            self.big_map_view = None
        else:
            # Create a new MapManager specifically for the big map view
            big_map = MapManager(is_big_map=True)
            big_animals = AnimalManager(big_map)
            
            self.big_map_view = BigMapView(
                big_map, 
                self.screen, 
                big_animals, 
                self.popup_manager, 
                self.time_manager,
                self.visitor_manager
            )
            # Pass the current difficulty to big map view
            self.big_map_view.difficulty = self.difficulty.capitalize()
            # Convert the consecutive months value if needed
            self.big_map_view.consecutive_success_months = self.consecutive_months
