# PROJECT RULES

## Project Goal

Build a fully autonomous AI-powered home & garden content platform.

The platform must:

- generate SEO articles
- continuously improve content
- monitor analytics
- optimize weak pages
- self-review outputs
- learn from performance
- operate with multi-agent workflows

---

# Core Philosophy

This is NOT a content generator.

This is a self-improving AI system.

Every workflow must include:

1. generation
2. validation
3. scoring
4. publication
5. monitoring
6. improvement
7. learning

---

# Architectural Rules

- Use modular architecture
- Use service separation
- All AI logic must live in `/services`
- Frontend must never contain business logic
- Every agent must be independent
- Every workflow must be observable
- Every action must be logged
- Every generation must be validated

---

# Agent Rules

Each agent must:

- have a single responsibility
- expose clear inputs/outputs
- include retry logic
- include logging
- include scoring
- support memory retrieval

---

# SEO Rules

Every article must:

- target a primary keyword
- include semantic keywords
- include FAQ schema
- include internal linking
- include proper heading hierarchy
- score above 80 SEO score

---

# Improvement Loop

The system must continuously:

- detect weak content
- compare competitors
- propose improvements
- validate changes
- deploy updates
- monitor performance
- learn from outcomes

---

# Forbidden

- no spaghetti code
- no giant files
- no hardcoded prompts
- no publishing without validation
- no direct AI calls from frontend
- no hidden workflows

---

# Preferred Stack

Frontend:
- Next.js
- Tailwind

Backend:
- FastAPI
- LangGraph

Infrastructure:
- Docker
- Redis
- PostgreSQL

AI:
- OpenAI
- Claude
- embeddings
- vector memory

---

# Development Style

Code must be:
- modular
- typed
- observable
- testable
- scalable
- production-ready
