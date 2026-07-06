# Codebase Knowledge Graphs — Guide (Graphify Edition)

A method for structuring, indexing, and navigating AI-assisted development projects where codebase files, documentation, and relationships are automatically built into a visual and queryable knowledge graph.

---

## The Core Concept

Traditional folder structures force organizational decisions too early. Relationships between files are multi-dimensional: code imports other code, tasks reference features, and documentation details design decisions.

By building a knowledge graph of the codebase:
- We can query file relationships structurally (via AST parsing) and documentation semantically.
- We get a visual interactive view of all dependencies and boundaries.
- We maintain a queryable database (`graphify-out/graph.json`) that can be traversed by AI agents to answer questions instantly with 0 token overhead.

---

## Folder Structure

```text
project-root/
├── graphify-out/       ← auto-generated graph outputs (gitignored)
│   ├── graph.json          ← the compiled graph database
│   ├── graph.html          ← interactive graph visualizer
│   └── GRAPH_REPORT.md     ← human-readable audit report
├── knowledge-base/     ← Markdown notes, tasks, lessons (flat)
│   ├── task-001.md         ← Individual task details
│   └── lesson-auth.md      ← Lessons learned
├── scripts/            ← project scripts
│   └── graphify_pipeline.py ← unified graph builder
└── src/                ← source code
```

---

## Task Tracking & Metadata

Tasks in `knowledge-base/` are flat files tracked by status in their YAML frontmatter:

```yaml
---
id: task-001-bootstrap
title: "Project Bootstrap"
type: task
status: completed  # backlog | in-progress | completed
tags: [task, setup]
summary: "Description of the task context."
---
```

AI agents and developers directly update the `status` field in the frontmatter of individual task files as they progress through the backlog.

---

## Visualizing the Hierarchy

By running the graphify pipeline, the repository is grouped into **Communities** (clusters of highly-connected files).
- **The Core Abstractions:** "God Nodes" identify the most connected parts of your system.
- **The Clusters:** Communities group related modules (e.g., Authentication, Database layer, reusable UI controls).
- **The Paths:** Show you the shortest route between two concepts (e.g., how the UI reaches the Database).

---

## Workflow & AI Agent Guide

To keep the graph database aligned and maximize token efficiency:

1. **Configure Git Ignore**: Make sure to add `graphify-out/` to your `.gitignore` to prevent graph database and visualizer output commits:
   ```text
   # graphify
   graphify-out/
   ```
2. **Initialize the Pipeline**: Run the pipeline script to build the initial graph:
   ```bash
   python3 scripts/graphify_pipeline.py
   ```
3. **Query the Graph**: Instead of opening files manually to trace code, use graphify query commands:
   ```bash
   graphify query "How is authentication configured?"
   graphify path "AuthModule" "Database"
   graphify explain "SelectDropdown"
   ```
4. **Rebuild Automatically**: Whenever code or markdown documentation is created, modified, or a task status changes, rebuild the graph:
   ```bash
   python3 scripts/graphify_pipeline.py
   ```
5. **Git Auto-Rebuild Hook (Optional)**: To automatically rebuild the graph structurally after every `git commit` or `git checkout`, run the hook installer:
   ```bash
   graphify hook install
   ```
6. **Task & Document Hubs (Optional)**: Create a flat `knowledge-base/` folder with task `.md` files that have `status: backlog | in-progress | completed` in their frontmatter. The pipeline script will automatically index them as part of the codebase graph.
