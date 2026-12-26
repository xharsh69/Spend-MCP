# Spend MCP V2

Personal Expense Management System

## Architecture
- FastAPI REST API
- FastMCP Server
- SQLite Database
- Shared Business Logic

## Installation

python -m venv .venv

.venv\Scripts\Activate.ps1

pip install -r requirements.txt

## Initialize Database

python -m backend.database

## Start FastAPI

uvicorn backend.api:app --reload

## Start MCP Server

python -m backend.mcp_server
