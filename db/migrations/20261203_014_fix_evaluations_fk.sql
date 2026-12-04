-- Migration: 20261203_014_fix_evaluations_fk.sql
-- Purpose: Allow user account deletion even when evaluations.evaluated_by references the user

ALTER TABLE evaluations
    DROP CONSTRAINT IF EXISTS evaluations_evaluated_by_fkey,
    ADD CONSTRAINT evaluations_evaluated_by_fkey
        FOREIGN KEY (evaluated_by) REFERENCES users(id) ON DELETE SET NULL;
