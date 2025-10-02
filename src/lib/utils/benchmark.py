import time


class LogTime:
     def __init__(self, name: str):
          self.name = name

     def __enter__(self):
          self.start = time.time()
          return self
     def __exit__(self, exc_type, exc_value, traceback):
          self.end = time.time()
          print(f"{self.name} took {self.end - self.start} seconds")
