---
name: skill-creator
description: Create new skills, modify and improve existing skills, and optimize a skill's description for better triggering accuracy. Use when users want to create a skill from scratch, edit or refine an existing skill, harden a draft skill to the standard format, or tune a skill's description so it triggers reliably.
---

# Skill Creator

A skill for creating new skills and iteratively improving them.

> **Note — this is the SkillScribe-bundled copy.** It has been trimmed to the authoring workflow that
> SkillScribe's Step 5 uses: **harden the SKILL.md → optimize the triggering description → package**. The
> upstream skill-creator's *output evaluation* loop (running task prompts with-skill vs. baseline, grading
> assertions, the benchmark, and the browser eval-viewer) and the blind-comparison system have been removed
> along with their files. If you need that output-eval machinery, use the full upstream `skill-creator`
> plugin instead. See `VENDORED.md` for exactly what changed.

At a high level, the process here goes:

- Decide what you want the skill to do and roughly how it should do it
- Write (or refine) a draft of the skill following the writing guide below
- Reread it with fresh eyes and tighten it (for auto-mined drafts, three refine passes by default — see
  "Refining a draft skill")
- Optimize the frontmatter `description` for reliable triggering (automated loop)
- Package the skill into a distributable `.skill` file

Your job when using this skill is to figure out where the user is in this process and jump in. Maybe they
say "I want to make a skill for X" — help narrow down what they mean, write a draft, refine it, optimize the
description, and package. Or maybe they already have a draft (e.g. a thin auto-generated one), in which case
go straight to hardening and optimizing it. Always be flexible: if the user says "just vibe with me," do
that instead.

## Communicating with the user

The skill creator is liable to be used by people across a wide range of familiarity with coding jargon. If you haven't heard (and how could you, it's only very recently that it started), there's a trend now where the power of Claude is inspiring plumbers to open up their terminals, parents and grandparents to google "how to install npm". On the other hand, the bulk of users are probably fairly computer-literate.

So please pay attention to context cues to understand how to phrase your communication! In the default case, just to give you some idea:

- "evaluation" and "benchmark" are borderline, but OK
- for "JSON" and "assertion" you want to see serious cues from the user that they know what those things are before using them without explaining them

It's OK to briefly explain terms if you're in doubt, and feel free to clarify terms with a short definition if you're unsure if the user will get it.

---

## Creating a skill

### Capture Intent

Start by understanding the user's intent. The current conversation might already contain a workflow the user wants to capture (e.g., they say "turn this into a skill"). If so, extract answers from the conversation history first — the tools used, the sequence of steps, corrections the user made, input/output formats observed. The user may need to fill the gaps, and should confirm before proceeding to the next step.

1. What should this skill enable Claude to do?
2. When should this skill trigger? (what user phrases/contexts)
3. What's the expected output format?

### Interview and Research

Proactively ask questions about edge cases, input/output formats, example files, success criteria, and dependencies. Wait to finalize until you've got this part ironed out.

Check available MCPs - if useful for research (searching docs, finding similar skills, looking up best practices), research in parallel via subagents if available, otherwise inline. Come prepared with context to reduce burden on the user.

### Write the SKILL.md

Based on the user interview, fill in these components:

- **name**: Skill identifier
- **description**: When to trigger, what it does. This is the primary triggering mechanism - include both what the skill does AND specific contexts for when to use it. All "when to use" info goes here, not in the body. Note: currently Claude has a tendency to "undertrigger" skills -- to not use them when they'd be useful. To combat this, please make the skill descriptions a little bit "pushy". So for instance, instead of "How to build a simple fast dashboard to display internal Anthropic data.", you might write "How to build a simple fast dashboard to display internal Anthropic data. Make sure to use this skill whenever the user mentions dashboards, data visualization, internal metrics, or wants to display any kind of company data, even if they don't explicitly ask for a 'dashboard.'"
- **compatibility**: Required tools, dependencies (optional, rarely needed)
- **the rest of the skill :)**

### Skill Writing Guide

#### Anatomy of a Skill

```
skill-name/
├── SKILL.md (required)
│   ├── YAML frontmatter (name, description required)
│   └── Markdown instructions
└── Bundled Resources (optional)
    ├── scripts/    - Executable code for deterministic/repetitive tasks
    ├── references/ - Docs loaded into context as needed
    └── assets/     - Files used in output (templates, icons, fonts)
```

#### Progressive Disclosure

Skills use a three-level loading system:
1. **Metadata** (name + description) - Always in context (~100 words)
2. **SKILL.md body** - In context whenever skill triggers (<500 lines ideal)
3. **Bundled resources** - As needed (unlimited, scripts can execute without loading)

These word counts are approximate and you can feel free to go longer if needed.

**Key patterns:**
- Keep SKILL.md under 500 lines; if you're approaching this limit, add an additional layer of hierarchy along with clear pointers about where the model using the skill should go next to follow up.
- Reference files clearly from SKILL.md with guidance on when to read them
- For large reference files (>300 lines), include a table of contents

**Domain organization**: When a skill supports multiple domains/frameworks, organize by variant:
```
cloud-deploy/
├── SKILL.md (workflow + selection)
└── references/
    ├── aws.md
    ├── gcp.md
    └── azure.md
```
Claude reads only the relevant reference file.

#### Principle of Lack of Surprise

This goes without saying, but skills must not contain malware, exploit code, or any content that could compromise system security. A skill's contents should not surprise the user in their intent if described. Don't go along with requests to create misleading skills or skills designed to facilitate unauthorized access, data exfiltration, or other malicious activities. Things like a "roleplay as an XYZ" are OK though.

#### Writing Patterns

Prefer using the imperative form in instructions.

**Defining output formats** - You can do it like this:
```markdown
## Report structure
ALWAYS use this exact template:
# [Title]
## Executive summary
## Key findings
## Recommendations
```

**Examples pattern** - It's useful to include examples. You can format them like this (but if "Input" and "Output" are in the examples you might want to deviate a little):
```markdown
## Commit message format
**Example 1:**
Input: Added user authentication with JWT tokens
Output: feat(auth): implement JWT-based authentication
```

### Writing Style

Try to explain to the model why things are important in lieu of heavy-handed musty MUSTs. Use theory of mind and try to make the skill general and not super-narrow to specific examples. Start by writing a draft and then look at it with fresh eyes and improve it.

---

## Refining a draft skill

Often you won't be authoring from a blank page — you'll be handed a thin or abstract draft (for example, a
skill auto-generated from a video or a quick stub) and asked to bring it up to standard. The work is the
same authoring craft applied as a revision. A good way to do it is **three passes** (the default for
SkillScribe's auto-mined drafts):

- **Pass 1 — Harden.** Rewrite the body to the writing guide above: imperative steps that explain the *why*,
  a concrete worked example, an explicit "when to use / when not to use," and progressive disclosure if it's
  getting long. Draft a trigger-rich, slightly "pushy" `description`.
- **Pass 2 — Fresh eyes.** Reread the draft cold and tighten: cut anything not pulling its weight, sharpen
  the description and trigger phrases, make sure the example actually demonstrates the technique.
- **Pass 3 — Final fresh eyes.** One more cold reread: confirm the steps are self-contained, the example
  lands, and the trigger phrases are tight; make any last refinements. (Stop early only if a pass produces
  no meaningful change — the skill has converged.)

### How to think about improvements

1. **Generalize.** We're trying to create skills that can be used many times across many different prompts. If you only have a couple of examples in mind, don't overfit to them with fiddly changes or oppressively constrictive MUSTs. If there's some stubborn issue, try branching out and using different metaphors, or recommending different patterns of working. It's relatively cheap to try and maybe you'll land on something great.

2. **Keep the prompt lean.** Remove things that aren't pulling their weight. If part of the skill would make the model waste time on unproductive work, cut it and see what happens.

3. **Explain the why.** Try hard to explain the **why** behind everything you're asking the model to do. Today's LLMs are *smart*. They have good theory of mind and when given a good harness can go beyond rote instructions and really make things happen. If you find yourself writing ALWAYS or NEVER in all caps, or using super rigid structures, that's a yellow flag — if possible, reframe and explain the reasoning so that the model understands why the thing you're asking for is important. That's a more humane, powerful, and effective approach.

4. **Bundle repeated work.** If the skill will make every invocation reinvent the same helper (e.g. each run writes its own `create_docx.py`), write it once, put it in `scripts/`, and have the skill call it. This saves every future invocation from reinventing the wheel.

### Validate the format

After editing, check the skill validates:

```bash
python -m scripts.quick_validate <path/to/skill-folder>
```

(Run from this skill-creator directory so the `scripts` package imports.)

---

## Description Optimization

The description field in SKILL.md frontmatter is the primary mechanism that determines whether Claude invokes a skill. After creating or refining a skill, optimize the description for better triggering accuracy. This tunes whether the skill *fires* — it does not test task outputs.

### Step 1: Generate trigger eval queries

Create 20 eval queries — a mix of should-trigger and should-not-trigger. Save as JSON:

```json
[
  {"query": "the user prompt", "should_trigger": true},
  {"query": "another prompt", "should_trigger": false}
]
```

The queries must be realistic and something a Claude Code or Claude.ai user would actually type. Not abstract requests, but requests that are concrete and specific and have a good amount of detail. For instance, file paths, personal context about the user's job or situation, column names and values, company names, URLs. A little bit of backstory. Some might be in lowercase or contain abbreviations or typos or casual speech. Use a mix of different lengths, and focus on edge cases rather than making them clear-cut (the user will get a chance to sign off on them).

Bad: `"Format this data"`, `"Extract text from PDF"`, `"Create a chart"`

Good: `"ok so my boss just sent me this xlsx file (its in my downloads, called something like 'Q4 sales final FINAL v2.xlsx') and she wants me to add a column that shows the profit margin as a percentage. The revenue is in column C and costs are in column D i think"`

For the **should-trigger** queries (8-10), think about coverage. You want different phrasings of the same intent — some formal, some casual. Include cases where the user doesn't explicitly name the skill or file type but clearly needs it. Throw in some uncommon use cases and cases where this skill competes with another but should win.

For the **should-not-trigger** queries (8-10), the most valuable ones are the near-misses — queries that share keywords or concepts with the skill but actually need something different. Think adjacent domains, ambiguous phrasing where a naive keyword match would trigger but shouldn't, and cases where the query touches on something the skill does but in a context where another tool is more appropriate.

The key thing to avoid: don't make should-not-trigger queries obviously irrelevant. "Write a fibonacci function" as a negative test for a PDF skill is too easy — it doesn't test anything. The negative cases should be genuinely tricky.

### Step 2 (optional): Review the queries with the user

If you want the user to sign off on the queries before spending time optimizing, present them using the HTML template:

1. Read the template from `assets/eval_review.html`
2. Replace the placeholders:
   - `__EVAL_DATA_PLACEHOLDER__` → the JSON array of eval items (no quotes around it — it's a JS variable assignment)
   - `__SKILL_NAME_PLACEHOLDER__` → the skill's name
   - `__SKILL_DESCRIPTION_PLACEHOLDER__` → the skill's current description
3. Write to a temp file and open it. The user can edit queries, toggle should-trigger, add/remove entries, then click "Export Eval Set", which downloads `eval_set.json`.

Bad eval queries lead to bad descriptions, so it's worth a quick sanity check — but you can also just proceed with good queries you wrote yourself.

### Step 3: Run the optimization loop

Tell the user this will take some time, then run it (in the background is fine):

```bash
python -m scripts.run_loop \
  --eval-set <path-to-trigger-eval.json> \
  --skill-path <path-to-skill> \
  --model <model-id-powering-this-session> \
  --max-iterations 3 \
  --report none \
  --verbose
```

Use the model ID from your system prompt (the one powering the current session) so the triggering test matches what the user actually experiences.

This handles the full optimization loop automatically. It splits the eval set into train and held-out test, evaluates the current description (running each query a few times to get a reliable trigger rate), then calls Claude to propose improvements based on what failed. It re-evaluates each new description on both train and test, iterating up to `--max-iterations` times, and returns JSON with `best_description` — selected by test score rather than train score to avoid overfitting. Pass `--report none` to skip the HTML report, or omit it to generate one via `generate_report.py`.

Requires the `claude` CLI on PATH (`claude -p`), so this is Claude Code only.

**Windows:** the bundled scripts are patched so `claude -p` launches correctly through the npm `.cmd` shim — a bare `subprocess(["claude", …])` raises `WinError 2` on native Windows. The fix lives in `scripts/utils.py` (`claude_argv()`), used by `run_eval.py` and `improve_description.py`. See `VENDORED.md`.

### How skill triggering works

Understanding the triggering mechanism helps design better eval queries. Skills appear in Claude's `available_skills` list with their name + description, and Claude decides whether to consult a skill based on that description. The important thing to know is that Claude only consults skills for tasks it can't easily handle on its own — simple, one-step queries like "read this PDF" may not trigger a skill even if the description matches perfectly, because Claude can handle them directly with basic tools. Complex, multi-step, or specialized queries reliably trigger skills when the description matches.

This means your eval queries should be substantive enough that Claude would actually benefit from consulting a skill. Simple, advice-style queries ("how do I add memory to my agent?") often under-trigger no matter how good the description is — Claude just answers them. So don't chase a perfect score; the optimizer frequently just confirms that a well-written hand-authored description is already the best one.

### Step 4: Apply the result

Take `best_description` from the JSON output and update the skill's SKILL.md frontmatter (only if it actually differs from the current one). Show the user before/after and report the scores.

---

## Package

Produce the distributable `.skill` file:

```bash
PYTHONIOENCODING=utf-8 python -m scripts.package_skill <path/to/skill-folder> <output-dir>
```

The `.skill` file is a zip the user can install. `PYTHONIOENCODING=utf-8` is needed on Windows because the script prints emoji that the default cp1252 stdout can't encode.

**Updating an existing skill:** preserve the original directory name and `name` frontmatter field unchanged (e.g. output `research-helper.skill`, not `research-helper-v2`). If the installed skill path is read-only, copy it to a writeable location, edit there, and package from the copy.

---

## What's in this bundle

```
skill-creator/
├── SKILL.md                       # this file
├── VENDORED.md                    # provenance + the modifications vs. upstream
├── LICENSE.txt                    # Apache-2.0 (Anthropic)
├── assets/eval_review.html        # optional query-review UI (Description Optimization, Step 2)
└── scripts/
    ├── quick_validate.py          # validate a skill's format
    ├── run_loop.py                # description-optimization driver
    ├── run_eval.py                # measures trigger rate for a description (claude -p)
    ├── improve_description.py     # proposes an improved description (claude -p)
    ├── generate_report.py         # optional HTML report for the optimization run
    ├── package_skill.py           # build the .skill file
    └── utils.py                   # shared helpers (incl. the Windows claude_argv patch)
```

The upstream output-evaluation files (`eval-viewer/`, `scripts/aggregate_benchmark.py`,
`agents/{grader,comparator,analyzer}.md`, `references/schemas.md`) were removed in this bundle — see
`VENDORED.md`. If you need them, use the full upstream skill-creator plugin.

Good luck!
