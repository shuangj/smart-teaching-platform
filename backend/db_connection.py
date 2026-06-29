from neo4j import GraphDatabase

class Neo4jConnection:
    """Neo4j 数据库连接类"""
    
    def __init__(self, uri, user, password):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))
    
    def close(self):
        self.driver.close()
    
    def query(self, query, parameters=None):
        with self.driver.session() as session:
            result = session.run(query, parameters)
            return [record for record in result]
    
    def create_knowledge_node(self, name, type):
        """创建知识点节点"""
        query = """
        CREATE (k:Knowledge {name: $name, type: $type})
        RETURN k
        """
        return self.query(query, {"name": name, "type": type})
    
    def create_relationship(self, from_node, to_node, relation_type):
        """创建知识点关系"""
        query = """
        MATCH (a:Knowledge {name: $from_node})
        MATCH (b:Knowledge {name: $to_node})
        CREATE (a)-[r:RELATION {type: $relation_type}]->(b)
        RETURN r
        """
        return self.query(query, {
            "from_node": from_node,
            "to_node": to_node,
            "relation_type": relation_type
        })

if __name__ == "__main__":
    # 使用示例
    conn = Neo4jConnection("bolt://localhost:7687", "neo4j", "12345678")
    print("Neo4j 连接类创建成功！")
    conn.close()
