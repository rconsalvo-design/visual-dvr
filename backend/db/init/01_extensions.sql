-- Enable required extensions for Visual DVR
-- PostGIS: Spatial queries and geometry operations
CREATE EXTENSION IF NOT EXISTS postgis;

-- pgvector: AI/ML vector embeddings (for future AI features)
CREATE EXTENSION IF NOT EXISTS vector;

-- Verify extensions are installed
SELECT extname, extversion FROM pg_extension WHERE extname IN ('postgis', 'vector');
