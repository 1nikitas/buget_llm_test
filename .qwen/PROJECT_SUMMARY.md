# Project Summary

## Overall Goal
Implement and enhance a multi-agent sales assistant system with a router and two specialized agents (smalltalk and budget) that processes user requests in Russian, with additional functionality for calculating repair timelines and improved prompts.

## Key Knowledge
- Python 3.11+ project with FastAPI, OpenAI Agents SDK concepts (using OpenRouter API)
- Architecture: Router agent → Smalltalk/Budget agents with in-memory session management
- Russian language interface with "Ева" persona (female, friendly, natural tone)
- Current components: app/, prompts/, tests/, Docker support, Langfuse integration
- API: POST /chat (user_id, text) → (route, reply, extracted?)
- Response format includes route (smalltalk/budget), reply, and optional extracted data
- Configuration via environment variables (.env)
- Uses XML for data extraction, JSON for routing responses

## Recent Actions
- Comprehensive codebase review completed covering all major components:
  - Main FastAPI application (app/main.py, app/routes.py)
  - Agent implementations (router_agent.py, smalltalk_agent.py, budget_agent.py)
  - Tools (tools.py) with budget calculation function
  - In-memory session management (memory.py)
  - Prompts in Russian (prompts/router.md, smalltalk.md, budget.md)
  - Configuration and tests
- Identified opportunity to add timeline calculation feature and improve prompts
- Analyzed original requirements and current implementation to identify enhancement opportunities

## Current Plan
- [TODO] Add new `calculate_timeline` tool to estimate repair duration based on area and work types
- [TODO] Integrate timeline calculation into budget agent workflow
- [TODO] Enhance budget agent prompt to include timeline information in responses
- [TODO] Update API response structure to include timeline information
- [TODO] Maintain compatibility with existing tests while adding new functionality
- [TODO] Update documentation to reflect new features

---

## Summary Metadata
**Update time**: 2025-10-16T14:18:19.059Z 
