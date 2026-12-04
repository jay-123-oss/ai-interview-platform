#!/bin/bash
set -e

# Database migration script for AI Interview Platform
# Applies all foundation migrations to interview_db

DB_HOST="localhost"
DB_PORT="5433"
DB_USER="interview_user"
DB_NAME="interview_db"
DB_PASSWORD="interview_pass"

export PGPASSWORD=$DB_PASSWORD

echo "=== Applying Database Migrations for AI Interview Platform ==="
echo ""

# Migration 1: Create users table
echo "--- Applying Migration 1: Create users table ---"
if [ $(/usr/bin/psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -t -A -c "SELECT count(*) FROM information_schema.tables WHERE table_schema='public' AND table_name='users'") -eq 0 ]; then
    /usr/bin/psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -f /home/jaydeep/Desktop/interview/db/migrations/20261203_001_create_users_table.sql
fi
echo "✓ Migration 1 complete: users table"
echo ""

# Migration 2: Create candidate_profiles table
echo "--- Applying Migration 2: Create candidate_profiles table ---"
if [ $(/usr/bin/psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -t -A -c "SELECT count(*) FROM information_schema.tables WHERE table_schema='public' AND table_name='candidate_profiles'") -eq 0 ]; then
    /usr/bin/psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -f /home/jaydeep/Desktop/interview/db/migrations/20261203_002_create_candidate_profiles_table.sql
fi
echo "✓ Migration 2 complete: candidate_profiles table"
echo ""

# Migration 3: Create skills_assessments table
echo "--- Applying Migration 3: Create skills_assessments table ---"
if [ $(/usr/bin/psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -t -A -c "SELECT count(*) FROM information_schema.tables WHERE table_schema='public' AND table_name='skills_assessments'") -eq 0 ]; then
    /usr/bin/psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -f /home/jaydeep/Desktop/interview/db/migrations/20261203_003_create_skills_assessments_table.sql
fi
echo "✓ Migration 3 complete: skills_assessments table"
echo ""

# Migration 4: Create interview_sessions table
echo "--- Applying Migration 4: Create interview_sessions table ---"
if [ $(/usr/bin/psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -t -A -c "SELECT count(*) FROM information_schema.tables WHERE table_schema='public' AND table_name='interview_sessions'") -eq 0 ]; then
    /usr/bin/psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -f /home/jaydeep/Desktop/interview/db/migrations/20261203_004_create_interview_sessions_table.sql
fi
echo "✓ Migration 4 complete: interview_sessions table"
echo ""

# Migration 5: Create resume_documents table
echo "--- Applying Migration 5: Create resume_documents table ---"
if [ $(/usr/bin/psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -t -A -c "SELECT count(*) FROM information_schema.tables WHERE table_schema='public' AND table_name='resume_documents'") -eq 0 ]; then
    /usr/bin/psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -f /home/jaydeep/Desktop/interview/db/migrations/20261203_005_create_resume_documents_table.sql
fi
echo "✓ Migration 5 complete: resume_documents table"
echo ""

# Migration 6: Create evaluations table
echo "--- Applying Migration 6: Create evaluations table ---"
if [ $(/usr/bin/psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -t -A -c "SELECT count(*) FROM information_schema.tables WHERE table_schema='public' AND table_name='evaluations'") -eq 0 ]; then
    /usr/bin/psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -f /home/jaydeep/Desktop/interview/db/migrations/20261203_006_create_evaluations_table.sql
fi
echo "✓ Migration 6 complete: evaluations table"
echo ""

# Verify all tables created
echo "=== Verifying Created Tables ==="
TABLES=$(/usr/bin/psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -t -A -c "SELECT table_name FROM information_schema.tables WHERE table_schema='public' ORDER BY table_name;")

echo "Tables created:"
echo "$TABLES"
echo ""

# Count tables
TABLE_COUNT=$(echo "$TABLES" | wc -l)
echo "=== Total tables: $TABLE_COUNT ==="

if [ "$TABLE_COUNT" -ge 5 ]; then
    echo "✓ All foundation migrations applied successfully!"
else
    echo "⚠ Some tables may be missing. Check for errors above."
fi

echo ""
echo "=== Migration Script Complete ==="