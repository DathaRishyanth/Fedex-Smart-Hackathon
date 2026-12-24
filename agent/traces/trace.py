from agent.masking import mask_data
import json

class Trace:
    def __init__(self):
        self.events = []

    def add(self, action, **detail):
        self.events.append({"step": len(self.events) + 1, "action": action, **mask_data(detail)})
