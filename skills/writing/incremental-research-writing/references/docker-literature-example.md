# Example: Docker Literature (10 Chapters, 196KB, 5,514 Lines)

This is a worked example of the incremental research & writing pipeline, showing the real decomposition, parallel research batches, and output for each chapter.

## Topic: Docker — Complete Literature Guide

### Decomposition (10 chapters)

| # | Chapter | Research Batch | Output Size |
|---|---------|---------------|-------------|
| 01 | History & Architecture | 5 sub-agents (pre-LXC, Docker history, architecture, kernel primitives, vs-VMs) | 42KB |
| 02 | Docker Images | 5 sub-agents (layers, BuildKit, registries, optimization, security) | 32KB |
| 03 | Containers Deep Dive | 4 sub-agents (lifecycle, resources, storage, introspection) | 27KB |
| 04 | Docker Compose | 3 sub-agents (YAML syntax, real stacks, CI/dev workflows) | 17KB |
| 05 | Docker Networking | 3 sub-agents (bridge, overlay/VXLAN, all drivers) | 16KB |
| 06 | Docker Security | 3 sub-agents (capabilities, seccomp/LSM, escapes) | 12KB |
| 07 | Production Docker | 2 sub-agents (Swarm, CI/CD) — batched with ch8 | 10KB |
| 08 | CI/CD & DevOps | 2 sub-agents (batched with ch7) | 8KB |
| 09 | Performance & Troubleshooting | 2 sub-agents (batched with ch10) | 8KB |
| 10 | Patterns & Best Practices | 2 sub-agents (batched with ch9) | 11KB |

### Research Strategy

Each chapter used parallel `delegate_task` calls with 3-5 sub-agents. Sub-agents were instructed to return structured data with:
- Tables, code snippets, commands
- Real-world examples and patterns
- Anti-patterns / pitfalls alongside best practices
- URLs for primary sources

### Writing Strategy

- Each chapter written to its own file via `write_file`
- Chapters ordered: foundation → concepts → advanced → patterns
- Each chapter is self-standing (can be read independently)
- Each chapter links to the "next chapter" at the bottom
- Chapters include a "Commands Reference" table for quick lookup

### Formatting

- Full markdown: tables, code blocks (with language tags), headings, lists
- Numbered filenames for ordering: `01-history-architecture.md`, `02-docker-images.md`, etc.
- Total output: 10 files, 196KB, 5,514 lines, ~40+ parallel research sub-agents
