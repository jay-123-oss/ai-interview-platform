-- Migration: 20261203_005_create_resume_documents_table.sql
-- Purpose: Create resume_documents table for resume document management
-- Related to: resume-document service, candidate-profiles table

-- Create resume_documents table
CREATE TABLE resume_documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    candidate_id UUID NOT NULL REFERENCES candidate_profiles(id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(id),

    -- Resume file metadata
    original_filename VARCHAR(255) NOT NULL,
    storage_path VARCHAR(500) NOT NULL,
    file_type VARCHAR(100) NOT NULL,
    file_size INTEGER NOT NULL,
    mime_type VARCHAR(100),
    sha256_hash VARCHAR(64),

    -- Processing status
    processing_status VARCHAR(50) NOT NULL DEFAULT 'pending',
    parsed_data JSONB,
    parse_error TEXT,
    parsed_at TIMESTAMP WITH TIME ZONE,

    -- Metadata
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

-- Create indexes
CREATE INDEX idx_resume_documents_candidate_id ON resume_documents(candidate_id);
CREATE INDEX idx_resume_documents_storage_path ON resume_documents(storage_path);
CREATE INDEX idx_resume_documents_status ON resume_documents(processing_status);

-- Trigger function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_resume_documents_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger to call the function on update
CREATE TRIGGER update_resume_documents_timestamp_trigger
BEFORE UPDATE ON resume_documents
FOR EACH ROW
EXECUTE FUNCTION update_resume_documents_timestamp();

-- Comment: This table stores resume document metadata and processing status for
-- the resume-document service. It links resumes to candidates and provides
-- the raw data source for the skills-intelligence service's assessment pipeline.