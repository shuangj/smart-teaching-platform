import sys
sys.path.insert(0, '.')

from neo4j import GraphDatabase
import traceback

NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "12345678"

try:
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    with driver.session() as session:
        # 测试连接
        result = session.run("RETURN 1 as test")
        print("连接成功:", result.single())
        
        # 清空数据
        session.run("MATCH (n) DETACH DELETE n")
        print("清空成功")
        
except Exception as e:
    print("错误:", e)
    traceback.print_exc()
