# TicketFactory

A ticket tracking platform that works like a software factory: tickets go in, tested code changes come out, and any new work found on the way goes back in as tickets.

## Status

Nothing is built yet. The language, framework, database, LLM provider and hosting have not been chosen. Do not assume any of them. When a task needs one, settle it with the owner through the `grilling` skill, then record the choice under "Decisions" below.

## How a ticket moves through the system

1. **Enter:** someone creates a ticket for a bug, task or to-do.
2. **Analyse:** an LLM reads the ticket, finds related files and tickets, links them, and adds feedback.
3. **Fix:** one or more subagents receive the ticket with that context and change the code.
4. **Check:** the change is validated, tested and debugged. If a check fails, it goes back to step 3.
5. **Commit:** only a change that passed every check is committed.
6. **Feed back:** new bugs, tasks and to-dos found along the way become tickets and start at step 1.

## Which skill to use when

| When | Skill | How |
|---|---|---|
| The owner wants to design a new feature | `grilling` | Run it before writing any code. `/grill-me` is the version the owner types, and Claude cannot start that one itself. |
| Writing, fixing or refactoring code | `ponytail` | Load it before the first edit, at the default `full` level. Tell subagents that write code to load it too. |
| A task is complete | `rederive` | Run it on what was just built. See below. |

A new feature uses all three in that order: agree the design, build it, then learn how it works.

`ponytail-review`, `ponytail-audit` and `ponytail-debt` are there for reviewing a change, reviewing the whole repo, and listing the shortcuts taken.

### Running rederive after a task

- First say in a sentence or two what was finished and how it was checked, without giving away the design. Then start `rederive`.
- `rederive` teaches by asking questions and does not explain. When the session ends, or if the owner skips it or asks to be told, explain the code in full as described below.
- Cover the task just finished. `rederive` reuses `.rederive/map.md` once it exists, so add the new task's decisions to that file first, in the same format.
- Keep the session on this computer: draw sketches as plain text instead of publishing them, and leave out the "Post on X" link and post text at the end.
- Skip it for changes with no design in them, such as a typo or a renamed label.

## Adding skills

Before adding or updating a third-party skill, plugin or hook, read its files for anything that sends data to another computer, runs by itself, or opens a security hole, and tell the owner what was found. Copy skills in from a reviewed commit and record it in `.claude/skills/THIRD-PARTY.md`.

## Explaining things to the owner

- Write for someone new to Python who wants to learn from the code as it is built.
- Explain what new code does, step by step, and why it was done that way. Define a technical term the first time it appears.
- Put the teaching in the reply. Code comments stay short, as `ponytail` asks.

## Decisions

None yet. Add one line per decision: the date, what was chosen, and why.
