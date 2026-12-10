# Architecture advice for AI-assisted development

Written 2026-12-10, right after adding OpenTelemetry instrumentation to counter-os. The
advice is drawn from what actually helped and what actually got in the way during that
work, plus general guidance for building software with coding agents such as Claude Code
and Codex.

---

## 1. Did the architecture make instrumentation easy?

Mostly, yes. The whole change was one new module (`infrastructure/telemetry/telemetry.py`)
and small edits to four existing files. Nearly all of the effort went into understanding
the code rather than changing it, and the structure made understanding it quick.

### What helped

| Property of the codebase | Why it mattered for instrumentation |
| --- | --- |
| **One composition root** (`bootstrap/entrypoints.py` → `application_container_factory.py`) | Telemetry has strict ordering rules: it must start after `.env` loads and before any SQLAlchemy engine exists. One `main()` that does config → container → frontend made the correct spot obvious, and it took one line. |
| **One controller shared by both frontends** (`CounterController`) | Four custom spans (`counter.increment`, `counter.decrement`, `counter.get`, `counter.set`) cover the Flask web app *and* the Click CLI. Without that shared layer, every span would have been written twice. This was the single biggest benefit of Clean Architecture here. |
| **Errors as values with a typed `ErrorCode` enum** (`Result = Success \| Error`) | Recording `app.counter.outcome` and `app.error.code` was a simple `isinstance` check. The enum guarantees few distinct values, which is exactly what you want to group by in Honeycomb. It also made the design decision plain: a rule rejection (count > 100) is an expected outcome, not a span error. |
| **A framework-free core** | Verified with import-linter: `domain` and `application` import none of Flask, SQLAlchemy, Click, OpenTelemetry or psycopg. I could add tracing without opening the domain at all. |
| **Engines created only in `repository_factory.py`, after config loads** | The SQLAlchemy instrumentor patches `create_engine` globally, so it has to run before the engines are built. Your structure already guaranteed that order. |
| **A fast verification loop** (192 unit tests in about 0.5 s, plus `pyrefly check`) | I could prove the change broke nothing within seconds of making it. That speed is what lets an agent work in small, safe steps. |
| **Small files named for what they do** | One `find src -name "*.py"` mapped the whole app. Predictable names are a map for an agent. |

### What got in the way

1. **The one real snag had nothing to do with architecture.** It was dependency
   versions. You run Python 3.15 and SQLAlchemy 2.1.9, but the newest SQLAlchemy
   instrumentor (0.66b2) only supports SQLAlchemy below 2.1, and on 2.1 it also needs
   `greenlet`. My first workaround crashed in a local test before it ever reached your
   app. Running at the bleeding edge means the ecosystem, and an AI's training data, lag
   behind you. See section 3.12.
2. **Duplication hid a latent bug.** The controller has four near-identical `handle_*`
   methods, and the CLI and Flask routes repeat the same success/error branching. I had
   to wrap each copy separately. The copies have also already drifted apart:
   `flask_routes.py` lines 63, 80 and 104 call `url_for("display_home_page")` without the
   `counter.` blueprint prefix, which would raise a `BuildError` (an HTTP 500) if that
   branch ever ran. Today it can't run, because `OperationResult` has only two variants.
   Add a third and it becomes a live bug. Bugs survive more easily in copied code, and AI
   agents copy what they see.
3. **A dependency cycle between `bootstrap` and `infrastructure`.** `bootstrap` imports
   `infrastructure`, which is correct, but `infrastructure` also imports `bootstrap`
   (`ApplicationContainer`, `ApplicationConfiguration`, `ApplicationEnvironmentType`).
   import-linter reports 8 violations. **I added one of them**: `telemetry.py` imports
   `ApplicationConfiguration` because the existing adapters already did. That shows
   section 3.1 in action: an agent repeats the patterns already in the codebase,
   including the ones you'd rather it didn't. *(Fixed later on 2026-12-10; see
   section 3.5.)*
4. **Seven Python package directories lack `__init__.py`**: `bootstrap`,
   `infrastructure/click_cli`, `infrastructure/flask_web`, `domain/value_objects`,
   `interfaces/controllers`, `interfaces/presenters` and `interfaces/view_models`. Python
   still imports them as namespace packages, but tools like import-linter skip them, so
   your architecture rules can't be enforced on them until the markers exist.
5. **Generated and personal files are tracked in git**: `htmlcov/` (60 files),
   `.coverage`, `session.vim` and `session_keymaps.lua`. Every `git status` and diff
   carries that noise, and an agent reads those diffs as part of its context. Your
   `.gitignore` already has `# .coverage`, just commented out.
6. **Dev tools are listed as runtime dependencies.** `pytest`, `pytest-cov`, `pyrefly`
   and `testcontainers` ship in your production Docker image. `fastapi` is listed but
   never imported.

---

## 2. Should you use Clean Architecture + DDD in every project?

**No. Keep the principles, and choose how much structure to use based on the problem.**

counter-os has 54 source files and 37 test files for a counter with four operations and
one invariant (0 ≤ count ≤ 100). Adding a fifth operation such as "reset" would touch
roughly half a dozen files across four layers plus bootstrap. For a learning project
whose whole point is swappable frontends and repositories, that's a reasonable trade:
you really do have 2 frontends and 3 storage backends, which is when the layers pay off.
As a default for every project, though, it costs too much.

The costs change with AI, too. Boilerplate is now cheap to **write** but still expensive
to **read and review**. Every file is something the agent has to load into its context
and something you have to check. Layers that don't protect anything are now pure review
cost.

### Keep these in every project. They're cheap and they pay off

- **Value objects that enforce rules when they're created.** `Count` rejects negative
  numbers and anything over 100 the moment it's built. That makes an invalid count
  impossible to create, and it catches an agent's mistakes at the boundary instead of in
  production.
- **Errors as values**, with typed error codes for failures the business expects.
- **A core free of framework imports**, plus one composition root that wires everything
  together.
- **The dependency rule**: dependencies point inward, and a tool checks it (section 3.6).

### Add these only when the problem calls for them

- **Strategic DDD** (bounded contexts, aggregates, domain events, a shared language with
  domain experts) pays off for complex domains and multiple teams. It's overhead for a
  CRUD app.
- **Separate DTO, presenter and view-model types** at every layer boundary are worth it
  only when the shapes actually differ. When they're identical, you're paying for the
  same data three times.
- **Repository interfaces** are worth it when you really have more than one
  implementation or a test double needs one. Otherwise use the ORM directly inside an
  adapter.

### A rough guide

| Kind of project | Suggested shape |
| --- | --- |
| Script, spike or prototype | One module, plain functions and a few tests. No layers. |
| Small service: one UI, one database, few rules | Vertical slices (organized by feature) inside the framework's normal conventions; the domain logic stays pure functions |
| Product with real business rules or several adapters | Ports and adapters (hexagonal), with a pure core and side effects at the edges |
| Large system or several teams | A modular monolith with bounded contexts and enforced module boundaries. Split into services only when deployment or scaling truly requires it. |

---

## 3. Architecture suggestions for AI-assisted development

Five properties make a codebase easy for an agent to work in. They're the same ones that
make it easy for a new teammate:

- **Discoverable**: predictable structure and names.
- **Local**: a change touches few files.
- **Explicit**: the wiring is visible in the code.
- **Verifiable**: fast, deterministic checks.
- **Enforced**: rules are checked by machines, not by memory.

Clean Architecture scores well on discoverable, explicit and verifiable, and poorly on
local. Most of the advice below improves locality and enforcement.

### 3.1 Your codebase is the prompt

Agents learn your conventions from the code around the change far more than from
instructions. Consistency matters more than cleverness: have **one** way to handle
errors, one way to wire dependencies and one way to name things. Fix bad patterns
quickly, because they spread with every change an agent makes.

### 3.2 Organize by feature, not only by layer

Grouping code by feature puts everything a change needs in one place:

```text
counter_os/
  counter/                  # one feature = one folder
    domain.py               # Count, Counter, domain errors (pure)
    use_cases.py            # increment/decrement/get/set (pure orchestration)
    ports.py                # CounterRepository protocol
    adapters/
      sqlalchemy_repo.py
      flask_routes.py
      click_commands.py
  platform/                 # cross-cutting: config, telemetry, composition root
```

The dependency rule still holds inside each feature folder. The difference is that
everything needed for a change sits together, so an agent reads 5 files instead of 15.

### 3.3 Functional core, imperative shell

Keep decisions in pure functions (value in, value out) and push I/O to the edges. Pure
code is the easiest for an agent to reason about, test and change safely. Your use
cases are close already; the remaining step is to keep `get` and `save` calls out of the
decision logic.

### 3.4 Make invalid states impossible to represent

Use types, enums, value objects and frozen dataclasses, and keep the type checker strict
and running in CI. The type checker is the cheapest reviewer of AI-written code you'll
ever have. You already do this with `Count`, `ErrorCode` and `pyrefly`, so keep it up.

### 3.5 Prefer explicit wiring, and use plain dependency injection

You said you haven't added dependency injection yet, but **you already have it**:
`application_container_factory.py` builds the objects and passes them in through
constructors. That's dependency injection without a framework, and it's the right kind.
Don't move to a DI container that wires things up through decorators or reflection.
Both agents and humans lose track of wiring they can't see in the code. The same applies
to metaprogramming, monkeypatching and global state: contain it at the composition root.
(OpenTelemetry instrumentors *are* monkeypatching, which is exactly why they're called
only from `configure_telemetry`.)

One refinement: **give adapters only what they need**. counter-os now does this.
`ClickCliApp` receives a `CounterController` and a `CounterRepository`. `FlaskWebApp`
receives a `CounterController` and a `FlaskSettings`, and `configure_telemetry`
receives a `TelemetrySettings`. Each adapter defines its own settings dataclass, and
`bootstrap/entrypoints.py` builds it from `ApplicationConfiguration`.
`ApplicationEnvironmentType` moved to `infrastructure/`, next to `FrontendType`. That
removed the `infrastructure → bootstrap` cycle, and each adapter now shows everything
it depends on in its constructor.

### 3.6 Fitness functions: enforce the architecture with tools

An agent will break a layering rule to make something work unless a check stops it.
Turn the rules into tests. For Python, start with
[import-linter](https://import-linter.readthedocs.io/). This configuration was run
against a copy of counter-os with the missing `__init__.py` files added. It first
reported **1 kept, 1 broken**, listing the 8 `infrastructure → bootstrap` imports.
Since the fix in section 3.5, it reports **2 kept, 0 broken**:

```toml
# pyproject.toml
[tool.importlinter]
root_package = "counter_os"
include_external_packages = true   # required for the forbidden-modules contract

[[tool.importlinter.contracts]]
name = "Clean Architecture layers"
type = "layers"
layers = [
    "counter_os.bootstrap",
    "counter_os.infrastructure",
    "counter_os.interfaces",
    "counter_os.application",
    "counter_os.domain",
]

[[tool.importlinter.contracts]]
name = "Domain and application stay framework-free"
type = "forbidden"
source_modules = ["counter_os.domain", "counter_os.application"]
forbidden_modules = ["flask", "sqlalchemy", "click", "opentelemetry", "psycopg"]
```

(The run used the equivalent INI file. Add the missing `__init__.py` files first, or
import-linter reports that `counter_os.bootstrap` doesn't exist.)

Other fitness functions worth adding:

- **Complexity and size limits**, such as ruff's `C901` and a maximum function length.
  Agents tend to grow functions rather than split them.
- **No `print` outside entry points** (ruff `T20`), so output goes through logging or
  telemetry.
- **A coverage floor on the domain and application layers**, where rules are cheapest
  to test.
- **A test-suite time budget.** Keep unit tests under a few seconds and fail CI when
  they slow down. Speed is what makes small steps practical.
- **Dependency vulnerability scanning**, for example `pip-audit`.

### 3.7 One command to verify everything

Give the agent and CI the same single command:

```python
# uv_scripts.py
def check() -> None:
    for cmd in (
        ["ruff", "check", "."],
        ["ruff", "format", "--check", "."],
        ["pyrefly", "check", "src"],
        ["lint-imports"],
        ["python", "-m", "pytest", "--random-order", "-m", "not integration"],
    ):
        subprocess.run(cmd, check=True)
```

Then add `check = "uv_scripts:check"` to `[project.scripts]` and tell the agent, in your
agent instructions file, that work isn't done until `uv run check` passes.

### 3.8 CI

- Run `uv run check` on every push and pull request. Merging should require it to pass.
- Run integration tests (`-m integration`, testcontainers and Postgres) as a separate
  job, so the fast checks report back quickly.
- Build the Docker image in CI to catch dependency and packaging drift.
- AI code review is a useful extra reviewer, but it doesn't replace these deterministic
  checks or your own review.

### 3.9 Write an agent instructions file

Add an `AGENTS.md`, which Codex reads, and a `CLAUDE.md` for Claude Code that contains
just `@AGENTS.md`, so both tools share one source of truth. Keep it short and specific:

- The dependency rule and which folder holds what
- The commands: `uv run check`, `uv run unittests`, `uv run dev`
- Conventions: errors as values, value objects for anything with rules, `app.*`
  attribute names for telemetry
- What "done" means
- What not to touch (generated files, lockfiles edited by hand, migrations)

If a rule can be checked by a tool, enforce it with that tool (section 3.6) rather than
in prose. Prose instructions are suggestions; failing checks are not.

### 3.10 Record decisions, not just code

Keep short architecture decision records (ADRs) in `docs/adr/`. Agents read them, and
they stop an agent from "fixing" a choice you made on purpose. Two candidates from
today's work:

- *Domain rule rejections are recorded as `app.counter.outcome=rejected`, not as span
  errors.*
- *`skip_dep_check=True` on the SQLAlchemy instrumentor, plus the `asyncio` extra for
  `greenlet`, until the instrumentor officially supports SQLAlchemy 2.1.*

### 3.11 Build observability in from day one

The more code you ship that you didn't write line by line, the more you depend on
production telemetry to learn what it actually does. Treat telemetry as part of the
architecture:

- Start telemetry in the composition root, and make it do nothing when unconfigured, so
  tests stay quiet.
- Put one span per business operation at a single point every request passes through.
  In counter-os that's the controller.
- Derive span attributes from typed error codes and enums, so each attribute has only a
  handful of distinct values.
- Use a separate Honeycomb environment, and therefore a separate ingest key, for each
  deployment environment. The `deployment.environment.name` attribute is a label, not
  a separation.
- **Don't swallow exceptions.** `entrypoints.py` catches `Exception` and prints only
  `str(e)`, which throws away the stack trace and never marks a span as failed. Log the
  exception with its traceback, or record it on the span, before exiting.

### 3.12 Keep dependencies tidy

- Keep runtime and dev dependencies apart with `[dependency-groups] dev = [...]`, and
  remove unused packages such as `fastapi`.
- Stay a little behind the bleeding edge unless you need a specific new feature. Plugins,
  instrumentation libraries and AI training data all trail new major and minor releases.
  The SQLAlchemy 2.1 issue was a small example of that.
- Keep the lockfile (you have `uv.lock`) and automate updates with Renovate or
  Dependabot, with CI deciding whether an update merges.

### 3.13 Keep the repository tidy

Ignore generated output and editor files in git (`htmlcov/`, `.coverage`, `session.vim`,
`session_keymaps.lua`) and stop tracking the copies already committed. A clean
`git status` and focused diffs mean less noise in the agent's context and in your
reviews.

### 3.14 Keep changes small and reviewable

When an agent writes the code, your review becomes the bottleneck. Ask for one concern
per change, keep diffs small, and have the agent explain what it changed and how it
verified it. You remain responsible for what merges.

### 3.15 Use contract tests for ports

When one port has several adapters (`CounterRepository` has memory, SQLite and
Postgres), run a single shared, parametrized test suite against every implementation.
Any new adapter, whether you or an agent writes it, then has to prove it behaves
exactly like the others.

---

## 4. If the application itself uses AI (LLM features)

- **Put the model behind a port** (for example a `LanguageModel` protocol), so you can
  switch providers or models and use a fake in unit tests.
- **Treat model output as untrusted input.** Validate it against a schema, then convert
  it into value objects at the boundary, before it reaches your domain.
- **Treat evals as tests.** Keep a set of example inputs with known-good outputs, and run
  them in CI whenever a prompt or model changes.
- **Version prompts like code.** Keep them in the repository, review them, and record
  which version produced each output.
- **Instrument with the OpenTelemetry GenAI semantic conventions** to capture model,
  token counts, latency and cost per call. Honeycomb can show whole AI conversations
  from these spans.
- **Set limits on every call**: timeouts, retries with backoff, and token and cost
  budgets. Require a human to approve any irreversible action.

---

## 5. Suggested next steps for counter-os

- [ ] Uncomment `.coverage` in `.gitignore`, add `htmlcov/` and the editor session
      files, then `git rm --cached` the copies already tracked.
- [x] Add `__init__.py` to the seven package directories listed in section 1.
- [x] Fix the `infrastructure → bootstrap` cycle by passing adapters only what they
      need (section 3.5).
- [x] Add import-linter to the project (section 3.6) so the cycle can't come back.
- [ ] Add `uv run check` and a CI workflow that runs it, plus a separate integration-test
      job.
- [ ] Write `AGENTS.md`, and a `CLAUDE.md` that imports it.
- [ ] Fix the `url_for("display_home_page")` fallbacks in `flask_routes.py` (lines 63,
      80, 104), or remove the duplication so there's only one copy to get right.
- [ ] Move dev tools to `[dependency-groups]` and remove `fastapi`.
- [ ] Record exceptions in `entrypoints.py` instead of printing only `str(e)`.
- [ ] Create a `production` environment in Honeycomb and give the EC2 deployment its own
      ingest key before shipping the instrumented build.




# My Follow-Up Conversation
I asked:
❯ In the advice.md file you created for me, you said that this Clean          
  Architecture approach adds a lot of code for a model to read/review.        
  However, doesn't this approach also allow for the ultimate flexibility down 
  the line? Shouldn't "retain optionality" be the ultimate goal with the      
  apps I develop, because you never know when the business will change?       


Its response:

Partly, yes. Retaining optionality is a good goal. But the real goal is keeping the cost
of change low, and adding layers is only one way to get there. It's an expensive way,
and it only protects against the specific changes you predicted.

### Every option has a price

Like a financial option, an abstraction is worth buying only when its upfront and
ongoing cost is less than the chance you'll need it times what it saves you. Layers have
ongoing costs: more files to read, review and keep consistent, and more steps to follow
when debugging. You pay those on every change, whether or not the option is ever used.

### Clean Architecture protects the changes businesses rarely make

Its layers make it cheap to swap the database or the UI. That's real, and counter-os
uses it, with 2 frontends and 3 repositories. But business changes usually look
different: "users can have several counters", "keep a history of changes", "limits
differ per customer". Those change the domain model itself.

Your code shows this. `CounterRepository.get()` takes no ID, and all three repositories
hard-code `id=1`. Supporting several counters would mean changing the entity, the
repository interface, all three implementations, the use cases, the DTOs, the
controller, both presenters, the Flask routes and the CLI. The layers didn't keep that
option open. Because the single-counter assumption is built into the interface, they
spread the change across more files. Abstractions protect you along the lines you
expected, and business changes rarely follow those lines.

### AI changes the math

How much an option is worth depends on how much it costs to add later. With good tests,
strict types and an agent, adding a repository interface once you actually need a
second implementation takes minutes. Deferring is cheaper than it used to be, so buying
abstractions upfront is worth less than it used to be.

### What actually keeps your options open

- **Ease of change.** Small modules, a framework-free core, fast tests, strict types,
  and enforced dependency rules like the import-linter contracts in `pyproject.toml`.
  These help with *any* change, including ones nobody predicted.
- **Protect the one-way doors.** Some decisions are expensive to reverse: your data
  model and schema, public APIs, who owns which data, your security model, and module
  boundaries in a large system. Spend your design effort there.
- **Make two-way doors cheap, not abstract.** Choosing a framework, an ORM or a UI is
  usually reversible. Don't wrap them in interfaces in advance. Keep them at the edges
  and rely on tests to make swapping them safe.
- **Add abstractions when the need arrives.** Introduce an interface when you have a
  second implementation or a test that needs one. Your codebase records the decision,
  and an agent can make the change mechanically.

### What to keep from Clean Architecture

Keep the dependency rule and the pure core. Their main benefit is that changes are easy
to test, verify and reason about, not that pieces are easy to swap. That benefit holds
in every project. Treat layers beyond those, and DDD's large-scale patterns, as options
to buy when a project's complexity or lifespan justifies them.

So in short: retaining optionality should be one of your goals, but you get there by
keeping change cheap, not by layering up front.
