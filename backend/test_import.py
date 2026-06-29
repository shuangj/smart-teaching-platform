import sys
sys.path.insert(0, '.')
try:
    from main import app
    print("Import OK")
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
