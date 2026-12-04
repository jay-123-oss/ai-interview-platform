-- Migration: 20261203_011_create_interview_turns_and_career_tables.sql
-- Purpose: Interview turns, ownership column on interview_sessions, and career roadmaps

ALTER TABLE interview_sessions
    ADD COLUMN IF NOT EXISTS user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    ADD COLUMN IF NOT EXISTS interview_type VARCHAR(64) NOT NULL DEFAULT 'technical',
    ADD COLUMN IF NOT EXISTS personality VARCHAR(64) NOT NULL DEFAULT 'balanced',
    ADD COLUMN IF NOT EXISTS current_difficulty VARCHAR(32) NOT NULL DEFAULT 'intermediate',
    ADD COLUMN IF NOT EXISTS topics_covered JSONB NOT NULL DEFAULT '[]',
    ADD COLUMN IF NOT EXISTS total_questions INTEGER NOT NULL DEFAULT 0;

CREATE INDEX IF NOT EXISTS idx_interview_sessions_user_id ON interview_sessions(user_id);

CREATE TABLE IF NOT EXISTS interview_turns (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES interview_sessions(id) ON DELETE CASCADE,
    turn_index INTEGER NOT NULL,
    speaker VARCHAR(32) NOT NULL,
    question_type VARCHAR(64) DEFAULT 'technical',
    topic VARCHAR(128) DEFAULT 'general',
    difficulty VARCHAR(32) DEFAULT 'intermediate',
    content TEXT NOT NULL,
    answer_analysis JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_interview_turns_session ON interview_turns(session_id, turn_index);

CREATE TABLE IF NOT EXISTS career_roadmaps (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    target_role VARCHAR(200) NOT NULL,
    skill_gaps JSONB NOT NULL DEFAULT '[]',
    roadmap JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);
