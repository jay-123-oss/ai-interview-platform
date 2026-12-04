-- Migration: 20261203_004_create_interview_sessions_table.sql
-- Purpose: Create interview_sessions table for interview management
-- Related to: interview-mgmt service, evaluation service, candidate-profiles table

-- Create interview_sessions table
CREATE TABLE interview_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    candidate_id UUID NOT NULL REFERENCES candidate_profiles(id) ON DELETE CASCADE,
    interviewer_id UUID REFERENCES users(id),
    session_type VARCHAR(50) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'scheduled',
    scheduled_at TIMESTAMP WITH TIME ZONE NOT NULL,
    started_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE,

    -- Interview metadata
    job_role VARCHAR(200),
    difficulty_level VARCHAR(50),
    duration_minutes INTEGER DEFAULT 60,
    platform VARCHAR(100) DEFAULT 'bbb',

    -- Evaluation data
    overall_score DECIMAL(5,2),
    strengths JSONB DEFAULT '[]',
    weaknesses JSONB DEFAULT '[]',
    missing_concepts JSONB DEFAULT '[]',
    followup_potential BOOLEAN DEFAULT FALSE,

    -- Metadata
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

-- Create indexes
CREATE INDEX idx_interview_sessions_candidate_id ON interview_sessions(candidate_id);
CREATE INDEX idx_interview_sessions_status ON interview_sessions(status);
CREATE INDEX idx_interview_sessions_scheduled_at ON interview_sessions(scheduled_at);
CREATE INDEX idx_interview_sessions_interviewer_id ON interview_sessions(interviewer_id);

-- Trigger function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_interview_sessions_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger to call the function on update
CREATE TRIGGER update_interview_sessions_timestamp_trigger
BEFORE UPDATE ON interview_sessions
FOR EACH ROW
EXECUTE FUNCTION update_interview_sessions_timestamp();

-- Comment: This table manages interview sessions for the interview-mgmt service.
-- It links candidates to interview sessions and stores evaluation results.
-- The evaluation service persists evaluation data linked to these sessions.