import json

def extract_entities(text):
    # Dummy implementation of entity extraction
    return [{"subject": "Macklemore", "predicate": "built", "object": "GraphRAG Prototype"}]

def build_schema():
    return """
    CREATE TABLE memu_nodes (
        id SERIAL PRIMARY KEY,
        name TEXT UNIQUE,
        description TEXT,
        embedding vector(1536)
    );
    CREATE TABLE memu_edges (
        source_id INT REFERENCES memu_nodes(id),
        target_id INT REFERENCES memu_nodes(id),
        relation TEXT
    );
    """

def run_prototype():
    schema = build_schema()
    entities = extract_entities("Macklemore built a GraphRAG Prototype")
    print("Schema created:", schema.strip().split('\n')[0])
    print("Entities extracted:", entities)

if __name__ == '__main__':
    run_prototype()
