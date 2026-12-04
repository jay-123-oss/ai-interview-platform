-- Migration: 20261203_002_create_candidate_profiles_table.sql
-- Purpose: Create candidate_profiles table for candidate profile CRUD
-- Related to: user-profile service, skills-intelligence service

-- Create candidate_profiles table
CREATE TABLE candidate_profiles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    candidate_id VARCHAR(100) NOT NULL UNIQUE,
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    email VARCHAR(255),
    phone VARCHAR(50),
    "current_role" VARCHAR(200),
    target_role VARCHAR(200),
    expected_salary_range JSONB,
    target_companies JSONB DEFAULT '[]',
    target_job_roles JSONB DEFAULT '[]',
    location VARCHAR(200),
    timezone VARCHAR(50),
    linkedin_url VARCHAR(500),
    github_url VARCHAR(500),
    portfolio_url VARCHAR(500),
    resume_reference VARCHAR(500),
    education_level VARCHAR(100),
    fields_of_study JSONB DEFAULT '[]',
    skills JSONB DEFAULT '{}',
    projects JSONB DEFAULT '[]',
    certifications JSONB DEFAULT '[]',
    language_proficiency JSONB DEFAULT '{}',
    experience_years INTEGER,
    summary_text TEXT,
    status VARCHAR(20) NOT NULL DEFAULT 'active',
    is_public BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

-- Create indexes
CREATE INDEX idx_candidate_profiles_user_id ON candidate_profiles(user_id);
CREATE INDEX idx_candidate_profiles_candidate_id ON candidate_profiles(candidate_id);
CREATE INDEX idx_candidate_profiles_status ON candidate_profiles(status);
CREATE INDEX idx_candidate_profiles_is_public ON candidate_profiles(is_public);

-- Trigger function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_candidate_profiles_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger to call the function on update
CREATE TRIGGER update_candidate_profiles_timestamp_trigger
BEFORE UPDATE ON candidate_profiles
FOR EACH ROW
EXECUTE FUNCTION update_candidate_profiles_timestamp();

-- Comment: This table is the core of the user-profile service, providing
-- complete candidate profile CRUD operations. It is linked to the users
-- table via user_id, enabling ownership checks and authentication integration.
-- Skills Intelligence service references this table via candidate_id for
-- skills assessment and consolidation.