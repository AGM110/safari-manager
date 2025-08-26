# # core/visitor_manager.py
class VisitorManager:
    def __init__(self):
        self.count = 0

    def add_visitor(self):
        self.count += 1

    def remove_visitors(self, count=1):
        """Remove a specified number of visitors (when they leave the safari)."""
        self.count = max(0, self.count - count)

    def get_count(self):
        return self.count
        
    def reset(self):
        """Reset visitor count to zero"""
        self.count = 0
