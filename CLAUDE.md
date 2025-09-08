# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Python Telegram bot that creates personalized strategy documents through an interactive questionnaire. It uses PostgreSQL for data persistence, OpenAI for answer validation, and generates PDF reports with user strategies.

## Development Commands

### Environment Setup
- Set up virtual environment: `python -m venv venv` then `venv\Scripts\activate` (Windows)
- Install dependencies: `pip install -r requirements.txt`
- Configure environment: Copy `.env` example and fill in required fields (TELEGRAM_BOT_TOKEN, OPENAI_API_KEY, DATABASE_URL)

### Database Operations
- Run migrations: `alembic upgrade head`
- Generate new migration: `alembic revision --autogenerate -m "description"`
- Database connection string format: `postgresql+psycopg2://user:password@host:5432/dbname`

### Running the Bot
- Start bot: `python bot.py`
- The bot supports both polling (default) and webhook modes based on USE_WEBHOOK environment variable

## Architecture

### Core Components
- **bot.py**: Main entry point with Telegram conversation handlers and job scheduling
- **database.py**: SQLAlchemy models (User, Answer) and database operations
- **constants.py**: Environment variable loading and configuration constants
- **messages.py**: Static content including questionnaire questions and image URLs
- **openai_helpers.py**: OpenAI integration for answer validation using GPT-4o-mini
- **pdf_generator.py**: ReportLab-based PDF generation for strategy documents

### Bot Flow
1. User starts with `/start` command
2. Collects intro information (name, age, location)
3. Subscription check for @DusenkoRoman channel
4. 13-question strategy questionnaire with OpenAI validation
5. PDF generation and delivery
6. Post-completion message forwarding to admin group

### Database Schema
- **users**: telegram_id, username, name, age, location, status (new/in_progress/finished), progress
- **answers**: Links to user_id with question_id and answer text
- Uses PostgreSQL with Alembic migrations

### Key Features
- **Answer Validation**: OpenAI reviews answers for completeness, requests clarification if needed
- **Progress Persistence**: Users can resume incomplete questionnaires
- **Reminder System**: PTB JobQueue sends reminders at 24h and 72h intervals
- **Admin Tools**: `/BROADCAST` command for targeted messaging (ALL/WAIT/OK segments)
- **PDF Generation**: Personalized strategy documents with user info and concatenated answers

### Environment Configuration
Essential variables: TELEGRAM_BOT_TOKEN, OPENAI_API_KEY, DATABASE_URL
Optional: webhook settings, reminder intervals, admin user IDs, group chat ID