import time

class BudgetExceeded(Exception):
    pass

class Budget:
    def __init__(self, max_steps, max_seconds):
        self.max_steps, self.max_seconds, self.steps = max_steps, max_seconds, 0
        self.start = time.monotonic()

    @property
    def elapsed(self):
        return time.monotonic() - self.start

    def step(self):
        if self.steps >= self.max_steps:
            raise BudgetExceeded(f"step cap {self.max_steps} reached")
        if self.elapsed >= self.max_seconds:
            raise BudgetExceeded(f"time cap {self.max_seconds}s reached")
        self.steps += 1
