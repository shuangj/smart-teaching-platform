import sys
sys.path.insert(0, '.')

# 测试各个模块
print("1. Testing database import...")
try:
    from database import init_db, get_db
    print("   database.py OK")
except Exception as e:
    print(f"   database.py ERROR: {e}")

print("2. Testing gnn_model import...")
try:
    from gnn_model import simple_gnn_predict, GNNPredictor
    print("   gnn_model.py OK")
except Exception as e:
    print(f"   gnn_model.py ERROR: {e}")

print("3. Testing Neo4j connection...")
try:
    from neo4j import GraphDatabase
    driver = GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "12345678"))
    with driver.session() as session:
        result = session.run("RETURN 1 as n")
        print(f"   Neo4j OK: {result.single()}")
    driver.close()
except Exception as e:
    print(f"   Neo4j ERROR: {e}")

print("4. Testing main import...")
try:
    from main import app, db
    print("   main.py OK")
except Exception as e:
    print(f"   main.py ERROR: {e}")
    import traceback
    traceback.print_exc()

print("\nAll tests completed.")
