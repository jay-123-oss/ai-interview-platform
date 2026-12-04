-- Migration: 20261203_003_create_skills_assessments_table.sql
-- Purpose: Create skills_assessments table for skills intelligence
-- Related to: skills-intelligence service, candidate-profiles table

-- Create skills_assessments table
CREATE TABLE skills_assessments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    candidate_id UUID NOT NULL REFERENCES candidate_profiles(id) ON DELETE CASCADE,
    candidate_version INTEGER NOT NULL DEFAULT 1,
    assessment_date TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),

    -- Three-level skill assessment model
    claimed_skills JSONB NOT NULL DEFAULT '[]',
    demonstrated_skills JSONB NOT NULL DEFAULT '[]',
    verified_skills JSONB NOT NULL DEFAULT '[]',

    -- Skill coverage and gaps
    skill_coverage_score DECIMAL(5,2) DEFAULT 0.0,
    gap_analysis JSONB DEFAULT '{}',

    -- Metadata
    assessed_by UUID REFERENCES users(id),
    assessment_type VARCHAR(50) DEFAULT 'manual',
    notes TEXT,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',

    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

-- Create indexes
CREATE INDEX idx_skills_assessments_candidate_id ON skills_assessments(candidate_id);
CREATE INDEX idx_skills_assessments_candidate_version ON skills_assessments(candidate_id, candidate_version);
CREATE INDEX idx_skills_assessments_status ON skills_assessments(status);
CREATE INDEX idx_skills_assessments_assessment_date ON skills_assessments(assessment_date);

-- Trigger function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_skills_assessments_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger to call the function on update
CREATE TRIGGER update_skills_assessments_timestamp_trigger
BEFORE UPDATE ON skills_assessments
FOR EACH ROW
EXECUTE FUNCTION update_skills_assessments_timestamp();

-- Comment: This table stores the three-level skill assessment model (claimed,
-- demonstrated, verified) for each candidate. It is the primary output of the
-- skills-intelligence service and is referenced by other services for candidate
-- intelligence and interview preparation.