-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Tasks table (Living Intelligence)
CREATE TABLE IF NOT EXISTS tasks (
    id SERIAL PRIMARY KEY,
    title TEXT NOT NULL,
    status TEXT DEFAULT 'pending',
    priority TEXT DEFAULT 'medium',
    queen_owner TEXT DEFAULT 'all',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Trajectories table (Execution steps)
CREATE TABLE IF NOT EXISTS trajectories (
    id SERIAL PRIMARY KEY,
    task_id INTEGER REFERENCES tasks(id),
    steps_json JSONB,
    success_score FLOAT,
    model_used TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Memory Vectors table (Semantic Search)
CREATE TABLE IF NOT EXISTS memory_vectors (
    id SERIAL PRIMARY KEY,
    content TEXT,
    metadata JSONB,
    embedding VECTOR(1536), -- OpenAI embedding size
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);
CREATE INDEX IF NOT EXISTS idx_tasks_priority ON tasks(priority);
CREATE INDEX IF NOT EXISTS idx_trajectories_task_id ON trajectories(task_id);

-- Vector index (IVFFlat for approximate nearest neighbor search)
-- Note: Requires some data to be effective, usually created after initial load
-- CREATE INDEX ON memory_vectors USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);
