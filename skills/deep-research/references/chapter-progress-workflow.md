# Chapter Progress Workflow for Incremental Chapter Writing

## The Pattern

When writing a multi-chapter document (guide, literature review, comprehensive report), use the `todo` tool to track per-chapter progress. This creates:

1. **Visible progress for the user** — they see which chapters are done without asking
2. **Structured workflow for the agent** — clear what's next, no confusion about state
3. **Parallel research orchestration** — each chapter gets its own research batch before being written

## Implementation

### Step 1: Define chapters as todos

After decomposing the topic into chapters, create a todo list with one item per chapter:

```python
from hermes_tools import todo

todo(todos=[
    {"id": "ch1", "content": "Chapter 1: History & Architecture — research then write", "status": "in_progress"},
    {"id": "ch2", "content": "Chapter 2: Core Concepts — research then write", "status": "pending"},
    {"id": "ch3", "content": "Chapter 3: Advanced Topics — research then write", "status": "pending"},
])
```

### Step 2: Per-chapter cycle

For each chapter in sequence:

1. **Mark `in_progress`** on the chapter's todo item
2. **Spawn 4-5 parallel research sub-agents** via `delegate_task(tasks=[...])` covering sub-topics of this chapter
3. **Wait for all sub-agents** (delegate_task returns all results together)
4. **Synthesize** all sub-agent summaries into a coherent chapter
5. **Write the chapter** to a file
6. **Mark `completed`** on the chapter's todo item

```python
from hermes_tools import todo, delegate_task

# 1. Mark in_progress
todo(todos=[{"id": "ch3", "content": "Chapter 3: ...", "status": "in_progress"}], merge=True)

# 2. Parallel research
results = delegate_task(tasks=[
    {"goal": "Research topic A for ch3", ...},
    {"goal": "Research topic B for ch3", ...},
    {"goal": "Research topic C for ch3", ...},
])

# 3. Synthesize and write
chapter_content = synthesize(results)
write_file(f"/root/guide/{ch3_filename}.md", chapter_content)

# 4. Mark completed
todo(todos=[{"id": "ch3", "content": "Chapter 3: ...", "status": "completed"}], merge=True)
```

### Why 4-5 sub-agents?

The `delegate_task` parallel fan-out pattern maps well to chapter writing:
- **One sub-agent per major sub-topic** of the chapter (e.g., for a networking chapter: bridge internals, overlay, drivers, DNS, troubleshooting)
- **4-5 agents** hits the sweet spot between coverage and overhead
- Each sub-agent gets a focused goal and returns structured findings

### Step 3: Final pass

After all chapters are written:
- Create the table of contents/index file
- Add cross-references between chapters (forward/backward links)
- Write the introduction and conclusion
- Review narrative flow and eliminate redundancy

## Pitfalls

- **Don't merge research across chapters** — each chapter needs its own 15-30 sources. Reusing old research causes shallow output.
- **Save chapters to files** between cycles — context pressure grows as chapters accumulate. File-based handoff is essential.
- **Sub-agent files don't persist** — sub-agents write to ephemeral workspaces. Rely on their text summaries, not file artifacts.
- **Track with todos, not memory** — chapter progress is temporary task state, not durable knowledge. Use the todo tool, not the memory tool.
- **Keep file names sequential** — `01-intro.md`, `02-core.md`, etc. Chapters are easier to reference with numbered filenames.

## Example Flow

```
todo: Chapter 1 (in_progress)
  → delegate_task: 5 sub-agents researching ch1 topics
  → synthesize → write 01-chapter.md
  → todo: Chapter 1 (completed)

todo: Chapter 2 (in_progress)
  → delegate_task: 4 sub-agents researching ch2 topics
  → synthesize → write 02-chapter.md
  → todo: Chapter 2 (completed)

... repeat for each chapter ...
```
