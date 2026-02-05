# Shadow Operator - Agentic Workflow System

A self-improving agentic workflow system for the Shadow Operator business. Built on a 3-layer architecture that separates concerns to maximize reliability.

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│  Layer 1: DIRECTIVES (What to do)                       │
│  └── directives/*.md - SOPs defining goals & processes  │
├─────────────────────────────────────────────────────────┤
│  Layer 2: ORCHESTRATION (Decision making)               │
│  └── AI Agent - intelligent routing & error handling    │
├─────────────────────────────────────────────────────────┤
│  Layer 3: EXECUTION (Doing the work)                    │
│  └── execution/*.py - deterministic Python scripts      │
└─────────────────────────────────────────────────────────┘
```

## Directory Structure

```
Shadow Operator/
├── AGENTS.md           # Agent instructions (mirrored)
├── CLAUDE.md           # Agent instructions (mirrored)
├── COPY MS.md          # Copywriting mastersheet
├── README.md           # This file
├── .env                # Environment variables (git-ignored)
├── .env.example        # Environment template
├── credentials.json    # Google OAuth (git-ignored)
├── token.json          # Google OAuth token (git-ignored)
├── directives/         # SOP markdown files
│   └── _template.md    # Template for new directives
├── execution/          # Python execution scripts
│   └── _template.py    # Template for new scripts
└── .tmp/               # Intermediate files (git-ignored)
```

## Core Principles

1. **Directives are living documents** - Update them as you learn
2. **Check for tools first** - Use existing scripts before creating new ones
3. **Self-anneal when things break** - Fix, update tool, test, update directive
4. **Deliverables go to cloud** - Google Sheets/Slides for outputs
5. **Local files are temporary** - Everything in `.tmp/` can be regenerated

## Getting Started

1. Copy `.env.example` to `.env` and add your API keys
2. Add Google OAuth credentials (`credentials.json`)
3. Browse existing directives in `directives/`
4. Ask the agent to run a workflow

## Copywriting Guidelines

All text-heavy tasks must follow the **COPY MS.md** mastersheet which covers:
- High-status writing posture
- Emotionally charged headlines
- Sales letter components
- Research principles for authority-building copy

---

*Be pragmatic. Be reliable. Self-anneal.*
