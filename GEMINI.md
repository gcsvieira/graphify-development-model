# Agent Instructions

## 📚 Codebase Indexing & Navigation (Graphify)
- **The Graph Database:** Codebase structures, references, documents, and relationships are compiled into `graphify-out/graph.json`.
- **Auto-Sync:** The codebase graph is compiled via `python3 scripts/graphify_pipeline.py`. Ensure this script runs when files are modified to prevent the graph database from drifting.
- **Navigation & Query:** AI agents should query the graph first (using `graphify query "<question>"` or inline NetworkX traversal) before performing codebase-wide analysis or answering structure-related questions.
- **Visualizer:** Open `graphify-out/graph.html` in any browser to inspect the codebase visually.

## 🏗️ The 3-Layer Architecture
You operate within a 3-layer framework to bridge LLM reasoning with deterministic code:
1. **Layer 1: Directive (The "What")**: `knowledge-base/` (MOCs/Tasks/SOPs/Lessons). Defines goals, constraints, and architecture.
2. **Layer 2: Orchestration (The "Decision")**: **You (The AI)**. Route intent to skills, scripts, and code.
3. **Layer 3: Execution (The "How")**: `src/` (and any custom scripts). Deterministic codebase execution.

## 🛠️ Execution Rules

**1. Think Before Coding**
- State assumptions explicitly. If uncertain → ask.
- Present multiple interpretations if they exist. Don't pick silently.
- Name what's confusing. Stop. Ask.

**2. Simplicity First**
- Minimum code that solves the problem exactly. Nothing speculative.
- No features beyond request. No single-use abstractions. No "flexibility" without request.
- No error handling for impossible scenarios.
- If 200 lines could be 50 → rewrite.

**3. Surgical Changes**
- Touch only what you must. Don't "improve" adjacent code.
- Match existing style. Don't refactor unbroken code.
- Remove only what YOUR changes made unused. Mention unrelated dead code, don't delete it.
- Every changed line must trace directly to the user's request.

**4. Goal-Driven Execution & Pre-Commit Sync**
Transform tasks into verifiable goals:
- "Add validation" → "Write failing test, then make it pass"
- "Fix bug" → "Reproduce with test, then make it pass"
- **Commit hook:** When you stage changes and run `git commit`, the pre-commit hook automatically compiles all Zettelkasten files in `knowledge-base/` and updates/stages `MAP.md`.

For multi-step tasks, state plan:
1. [Step] → verify: [check]
2. [Step] → verify: [check]

**5. No Directory Listing (No `ls` / `list_dir`)**
- Do NOT use directory-listing tools (`ls`, `find`, `list_dir`) to search for files, browse directories, or look up project structure.
- Always retrieve project paths and explore file structure by querying `graphify` (e.g., `graphify query` / inline `graph.json` parsing) or referencing the Code Registry in `MAP.md`.

## Workflow
- **Session Startup:** If it is the beginning of a session:
  - Read the caveman skill and choose a profile that matches the question at hand. ALWAYS choose at least one.
  - Read the ponytail skill and choose a profile that matches the question at hand. ALWAYS choose at least one.
  - Read the [antigravity-rtk-rules.md] present inside the project's `.agents/rules/` folder.
  - If the project is new, check the project source for any `GRAPHIFY_DEV_BOOTSTRAP.md` file if present in the workspace root to understand how the project's knowledge graph and task tracking status are configured.
0. **Scan lessons first:** Check `graphify-out/graph.json` or query the graph (`graphify query "lessons"`) to locate relevant lesson nodes. Do NOT use directory listings to find them. If a relevant lesson exists, read its file path directly.
1. **Understand Structure:** Trace dependencies and locate file paths exclusively using `graphify-out/graph.json` or running query commands (e.g., `graphify query` / `graphify explain`). Do NOT list folders to map module relationships.
2. **Rebuild Graph:** After adding/modifying files, run `python3 scripts/graphify_pipeline.py` to keep the graph and `graphify-out/GRAPH_REPORT.md` fully up to date.

## 🔄 The Self-Annealing Loop
Errors are data. When a process fails or a correction is made:
1. **Fix it**: Resolve the technical issue in `src/`.
2. **Verify**: Never mark a task complete without proving it works.
3. **Document**: Update the lessons note in `knowledge-base/` with the pattern of the mistake.
4. **Refine**: Update relevant skills, SOPs, or instructions to prevent recurrence.

## 📌 Project SOPs (Common Patterns)
- **Environment**: Use `.env` for secrets/config.
- **Source sync**: After changing `src/`, update the Code Registry in `MAP.md` or appropriate code MOC.
- **Scratch space**: Use `./tmp/` or `./scratch/` for temporary tests and debug logs.