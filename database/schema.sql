-- Reference PostgreSQL DDL for digital_scam_prevention_db
-- Authoritative schema is managed by SQLAlchemy ORM + Alembic (backend/alembic/versions/0001_initial_schema.py).
-- Create database before running migrations:
--   CREATE DATABASE digital_scam_prevention_db;

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Verify Alembic current revision after setup:
--   cd backend && alembic upgrade head
