# core/event_handler.py
import pygame

class EventHandler:
    def __init__(self, time_manager):
        self.time_manager = time_manager

    def handle_events(self, event_list):
        for event in event_list:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    self.time_manager.toggle_speed()
