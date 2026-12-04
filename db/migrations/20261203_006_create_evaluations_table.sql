-- Migration: 20261203_006_create_evaluations_table.sql
-- Purpose: Create evaluations table for answer evaluation persistence
-- Related to: evaluation service, interview-sessions table, candidate-profiles table

-- Create evaluations table
CREATE TABLE evaluations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    interview_session_id UUID REFERENCES interview_sessions(id) ON DELETE SET NULL,
    candidate_id UUID NOT NULL REFERENCES candidate_profiles(id) ON DELETE CASCADE,

    -- Answer evaluation data
    question_id VARCHAR(255) NOT NULL,
    question_type VARCHAR(100) NOT NULL,
    candidate_answer TEXT NOT NULL,
    question_context JSONB DEFAULT '{}',
    expected_concepts JSONB DEFAULT '[]',

    -- Evaluation scores (0-100)
    technical_correctness DECIMAL(5,2) DEFAULT 0.0,
    conceptual_depth DECIMAL(5,2) DEFAULT 0.0,
    logical_reasoning DECIMAL(5,2) DEFAULT 0.0,
    communication_quality DECIMAL(5,2) DEFAULT 0.0,
    overall_score DECIMAL(5,2) DEFAULT 0.0,

    -- Evaluation results
    strengths JSONB DEFAULT '[]',
    weaknesses JSONB DEFAULT '[]',
    missing_concepts JSONB DEFAULT '[]',
    confidence DECIMAL(5,2) DEFAULT 0.0,
    followup_potential BOOLEAN DEFAULT FALSE,

    -- Metadata
    evaluated_by UUID REFERENCES users(id),
    evaluation_date TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    status VARCHAR(20) NOT NULL DEFAULT 'completed'
);

-- Create indexes
CREATE INDEX idx_evaluations_candidate_id ON evaluations(candidate_id);
CREATE INDEX idx_evaluations_interview_session_id ON evaluations(interview_session_id);
CREATE INDEX idx_evaluations_question_id ON evaluations(question_id);
CREATE INDEX idx_evaluations_status ON evaluations(status);
CREATE INDEX idx_evaluations_evaluation_date ON evaluations(evaluation_date);

-- Comment: This table persists evaluation results from the evaluation service.
-- It stores the rubric-based evaluation of candidate answers including scores,
-- strengths, weaknesses, and follow-up potential. Linked to interview sessions
-- for tracking candidate performance over time.