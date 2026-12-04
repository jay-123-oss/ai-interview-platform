-- Migration: 20261203_008_fix_fk_cascades.sql
-- Purpose: Ensure user deletion cascades cleanly to resume_documents

ALTER TABLE resume_documents
    DROP CONSTRAINT IF EXISTS resume_documents_user_id_fkey,
    ADD CONSTRAINT resume_documents_user_id_fkey
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE;
