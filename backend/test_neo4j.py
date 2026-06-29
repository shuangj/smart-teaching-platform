from neo4j import GraphDatabase

try:
    driver = GraphDatabase.driver('bolt://localhost:7687', auth=('neo4j', '12345678'))
    driver.verify_connectivity()
    print('Neo4j连接成功!')
except Exception as e:
    print(f'Neo4j连接失败: {e}')
