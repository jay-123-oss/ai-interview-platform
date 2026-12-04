-- Migration: 20261203_010_create_rag_and_research_tables.sql
-- Purpose: Knowledge RAG documents/chunks and Research jobs

CREATE TABLE IF NOT EXISTS knowledge_documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    tenant_id VARCHAR(100) NOT NULL DEFAULT 'default',
    source_type VARCHAR(64) NOT NULL,
    source_url TEXT,
    source_title VARCHAR(500) NOT NULL,
    author VARCHAR(255),
    publication_date VARCHAR(64),
    document_version INTEGER NOT NULL DEFAULT 1,
    language VARCHAR(16) NOT NULL DEFAULT 'en',
    company_id VARCHAR(128),
    job_role_id VARCHAR(128),
    skill_tags JSONB NOT NULL DEFAULT '[]',
    content_hash VARCHAR(64) NOT NULL,
    access_policy VARCHAR(64) NOT NULL DEFAULT 'global',
    trust_level VARCHAR(64) NOT NULL DEFAULT 'reputable_secondary',
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_knowledge_docs_hash ON knowledge_documents(content_hash);
CREATE INDEX IF NOT EXISTS idx_knowledge_docs_policy ON knowledge_documents(access_policy, user_id);

CREATE TABLE IF NOT EXISTS knowledge_chunks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL REFERENCES knowledge_documents(id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    section VARCHAR(255),
    chunk_type VARCHAR(32) NOT NULL DEFAULT 'prose',
    content TEXT NOT NULL,
    parent_chunk_id UUID,
    metadata JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_knowledge_chunks_doc ON knowledge_chunks(document_id);

CREATE TABLE IF NOT EXISTS research_jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    company_name VARCHAR(255) NOT NULL,
    job_role VARCHAR(255) NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'completed',
    findings JSONB NOT NULL DEFAULT '{}',
    sources JSONB NOT NULL DEFAULT '[]',
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);
