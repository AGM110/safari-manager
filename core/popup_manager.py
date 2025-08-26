import pygame
import os
from core.map_manager import TILE_SIZE, HEADER_HEIGHT

class PopupManager:
    def __init__(self):
        self.popups = []
        self.bones = []  # 💀 bone markers

        # Load bone image once
        path = os.path.join("assets", "bones.png")
        if os.path.exists(path):
            self.bone_image = pygame.image.load(path).convert_alpha()
            self.bone_image = pygame.transform.scale(self.bone_image, (TILE_SIZE, TILE_SIZE))
        else:
            print("Warning: bones.png not found in assets.")
            self.bone_image = None

    def add_popup(self, message, position):
        self.popups.append({
            "message": message, 
            "pos": position.copy(), 
            "timer": 3.0,
            "initial_timer": 3.0,  # Store the initial timer value for opacity calculation
            "rise_offset": 0  # For rising effect
        })

    def add_bone(self, grid_pos):
        """Show bones at a specific grid position (like after carnivore eats)."""
        self.bones.append({"pos": grid_pos.copy(), "timer": 2.0})

    def update(self, dt):
        # Update popups
        for p in self.popups:
            p["timer"] -= dt
            # Make popups rise slowly
            p["rise_offset"] += dt * 10  # Rise 10 pixels per second
        
        self.popups = [p for p in self.popups if p["timer"] > 0]

        # Update bones
        for b in self.bones:
            b["timer"] -= dt
        self.bones = [b for b in self.bones if b["timer"] > 0]

    def draw(self, screen, font):
        for p in self.popups:
            # Calculate fade opacity based on timer
            opacity = int(255 * (p["timer"] / p["initial_timer"]))
            opacity = max(0, min(255, opacity))  # Ensure it's in valid range
            
            # Create text with current color
            text = font.render(p["message"], True, (255, 0, 0))
            
            # Create a background for the text
            padding = 8
            bg_rect = pygame.Rect(
                p["pos"].x - padding, 
                p["pos"].y - 40 - padding - p["rise_offset"],
                text.get_width() + padding * 2, 
                text.get_height() + padding * 2
            )
            
            # Create a surface with per-pixel alpha for the background
            bg_surface = pygame.Surface((bg_rect.width, bg_rect.height), pygame.SRCALPHA)
            bg_color = (0, 0, 0, int(opacity * 0.7))  # Semi-transparent black
            pygame.draw.rect(bg_surface, bg_color, bg_surface.get_rect(), border_radius=8)
            screen.blit(bg_surface, bg_rect)
            
            # Create a copy of the text surface with the new alpha value
            text_surface = pygame.Surface(text.get_size(), pygame.SRCALPHA)
            text_surface.fill((255, 255, 255, 0))  # Transparent background
            text_surface.blit(text, (0, 0))
            text_surface.set_alpha(opacity)
            
            # Draw the text on screen
            screen.blit(text_surface, (p["pos"].x, p["pos"].y - 40 - p["rise_offset"]))

        if self.bone_image:
            for b in self.bones:
                screen.blit(self.bone_image, (
                    b["pos"].x * TILE_SIZE,
                    b["pos"].y * TILE_SIZE + HEADER_HEIGHT
                ))
