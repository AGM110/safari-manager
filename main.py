

import pygame
import sys
from core.game import Game
from core.map_manager import TILE_SIZE, MAP_WIDTH, MAP_HEIGHT, HEADER_HEIGHT

def play_background_music():
    pygame.mixer.music.load("assets/background.mp3")  # You can use .mp3 or .wav
    pygame.mixer.music.set_volume(0.5)
    pygame.mixer.music.play(-1)  # Loop forever


def show_welcome_screen(screen):
    font = pygame.font.SysFont("georgia", 36, bold=True)
    big_font = pygame.font.SysFont("georgia", 56, bold=True)
    clock = pygame.time.Clock()

    # Load and scale background image
    bg = pygame.image.load("assets/background.png").convert()
    bg = pygame.transform.scale(bg, (screen.get_width(), screen.get_height()))

    while True:
        screen.blit(bg, (0, 0))  # Draw background image

       # title = big_font.render("Welcome to Safari!", True, (255, 255, 255))
        title = big_font.render("Welcome to Safari!", True, (0, 0, 0))  # black

        # Create button surfaces
        start_button_text = font.render("▶ Start Game", True, (255, 255, 255))
        cancel_button_text = font.render("✖ Cancel", True, (255, 255, 255))

        # Button rects
        start_rect = pygame.Rect(490, 300, 300, 60)
        cancel_rect = pygame.Rect(490, 380, 300, 60)

        # Draw everything
        screen.blit(title, (screen.get_width() // 2 - title.get_width() // 2, 180))

        pygame.draw.rect(screen, (34, 139, 34), start_rect, border_radius=12)
        pygame.draw.rect(screen, (178, 34, 34), cancel_rect, border_radius=12)

        screen.blit(start_button_text, (
            start_rect.x + (start_rect.width - start_button_text.get_width()) // 2,
            start_rect.y + 12
        ))
        screen.blit(cancel_button_text, (
            cancel_rect.x + (cancel_rect.width - cancel_button_text.get_width()) // 2,
            cancel_rect.y + 12
        ))

        pygame.display.flip()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if start_rect.collidepoint(event.pos):
                    return
                elif cancel_rect.collidepoint(event.pos):
                    pygame.quit()
                    sys.exit()

        clock.tick(60)


def main():
    pygame.init()
    pygame.mixer.init()

    screen_width = TILE_SIZE * MAP_WIDTH
    screen_height = TILE_SIZE * MAP_HEIGHT + HEADER_HEIGHT
    screen = pygame.display.set_mode((screen_width, screen_height))
    pygame.display.set_caption("Safari Manager")

    show_welcome_screen(screen)

    # 🔥 Fix: Clear remnants of background.png from the surface
    screen.fill((0, 0, 0))
    pygame.display.flip()

    play_background_music()

    clock = pygame.time.Clock()
    game = Game(screen)

    running = True
    while running:
        dt = clock.tick(60) / 1000
        events = pygame.event.get()
        for event in events:
            if event.type == pygame.QUIT:
                running = False

        game.handle_events(events)
        game.update(dt)
        game.draw()

    pygame.quit()


if __name__ == "__main__":
    main()
