import sys
print(sys.path)
try:
    import fastapi
    print(f"FastAPI found at: {fastapi.__file__}")
except ImportError as e:
    print(f"ImportError: {e}")
