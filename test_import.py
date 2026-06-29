import sys
sys.path.insert(0, 'e:/smart-teaching-platform')
try:
    import start_server
    print("Import OK")
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
