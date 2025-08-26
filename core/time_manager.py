class TimeManager:
    def __init__(self):
        self.speed = "hour"
        self.time = 10      # Start at 10 AM (daytime)
        self.months = 0
        
        # Day/night cycle settings
        self.is_night = False
        self.sunrise_hour = 6  # 6 AM
        self.sunset_hour = 18  # 6 PM
        self.night_color = (20, 30, 50, 180)  # Dark blue with alpha
        self.day_color = (0, 0, 0, 0)  # Transparent for day
        self.transition_duration = 2  # Hours to transition between day/night

    def update(self, dt):
        # How many game hours pass per real second
        # Higher values = faster time passage
        speed_rates = {
            "hour": 1/60,    # 1 game hour per 60 real seconds
            "day": 1/5,      # 1 game hour per 5 real seconds (12x faster)
            "week": 1,       # 1 game hour per 1 real second (60x faster)
        }

        game_hours = dt * speed_rates[self.speed]
        self.time += game_hours

        if self.time >= 720:  # 30 days × 24 hours = 720 hours per month
            self.time -= 720
            self.months += 1
            
        # Update day/night state
        current_hour = self.time % 24
        self.is_night = current_hour < self.sunrise_hour or current_hour >= self.sunset_hour

    def toggle_speed(self):
        if self.speed == "hour":
            self.speed = "day"
        elif self.speed == "day":
            self.speed = "week"
        else:
            self.speed = "hour"

    def get_formatted_time(self):
        days = int(self.time // 24)
        hours = int(self.time % 24)
        day_phase = "🌙 Night" if self.is_night else "☀️ Day"
        return f"Month: {self.months}, Day: {days}, Hour: {hours} ({day_phase})"
        
    def get_lighting_overlay(self):
        """Returns the color and alpha to use for the lighting overlay based on current time"""
        current_hour = self.time % 24
        
        # Full day (daytime is transparent)
        if self.sunrise_hour + self.transition_duration <= current_hour <= self.sunset_hour - self.transition_duration:
            return self.day_color
            
        # Full night
        if current_hour >= self.sunset_hour + self.transition_duration or current_hour <= self.sunrise_hour - self.transition_duration:
            return self.night_color
            
        # Sunrise transition
        if self.sunrise_hour - self.transition_duration < current_hour < self.sunrise_hour + self.transition_duration:
            # Calculate transition progress (0.0 to 1.0)
            if current_hour < self.sunrise_hour:
                # Still night, approaching sunrise
                progress = (self.sunrise_hour - current_hour) / self.transition_duration
                return self.interpolate_color(self.day_color, self.night_color, progress)
            else:
                # Morning, just after sunrise
                progress = (current_hour - self.sunrise_hour) / self.transition_duration
                return self.interpolate_color(self.night_color, self.day_color, progress)
                
        # Sunset transition
        if self.sunset_hour - self.transition_duration < current_hour < self.sunset_hour + self.transition_duration:
            # Calculate transition progress (0.0 to 1.0)
            if current_hour < self.sunset_hour:
                # Still day, approaching sunset
                progress = (self.sunset_hour - current_hour) / self.transition_duration
                return self.interpolate_color(self.night_color, self.day_color, progress)
            else:
                # Evening, just after sunset
                progress = (current_hour - self.sunset_hour) / self.transition_duration
                return self.interpolate_color(self.day_color, self.night_color, progress)
        
        # Default to day if we somehow get here
        return self.day_color
        
    def interpolate_color(self, color1, color2, progress):
        """Blend between two colors based on progress (0.0 to 1.0)"""
        r = int(color1[0] + (color2[0] - color1[0]) * progress)
        g = int(color1[1] + (color2[1] - color1[1]) * progress)
        b = int(color1[2] + (color2[2] - color1[2]) * progress)
        a = int(color1[3] + (color2[3] - color1[3]) * progress)
        return (r, g, b, a)
