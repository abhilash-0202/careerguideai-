-- CareerGuide / CTS NPN MySQL setup
-- Database used by this project: cts_careerguide
-- Create the database once, then start the FastAPI backend.

CREATE DATABASE IF NOT EXISTS cts_careerguide
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE cts_careerguide;

-- SQLAlchemy creates users, user_profiles, chat_sessions,
-- chat_messages and careers automatically when the backend starts.
