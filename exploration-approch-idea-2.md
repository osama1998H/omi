I think this is a very strong idea for an agent harness, and I’d implement it. However, I’d make one important distinction: what you’re describing is closer to memoization, content-addressed caching, and incremental computation than traditional dynamic programming.

The underlying principle is sound: an agent should not repeatedly pay the computational cost of discovering something that has already been established.

There are some important details I’d tighten before implementing it.

1. Evaluation of the five applications

Application	Value	My assessment
Exploration cache	Very high	Implement first.
File summaries	High	Useful, provided summaries never replace source code.
Test result cache	Very high	Powerful, but requires rigorous dependency tracking.
Plan reuse	Medium–high	Reuse plans as templates, not authoritative solutions.
Unit decomposition	Very high	Potentially the biggest long-term improvement.

Exploration cache

This is the best starting point.

Imagine an agent investigates:

* Where authentication is implemented.
* How database migrations work.
* Where API endpoints are registered.
* What architectural conventions the project follows.

The findings are saved. A subsequent agent can retrieve them instead of performing the same investigation.

One modification: don’t key the cache only by the question and repository hash.

I’d store something like:

{
  "question": "Where is authentication implemented?",
  "answer": "...",
  "dependencies": [
    {
      "path": "app/auth/",
      "hash": "..."
    },
    {
      "path": "app/hooks.py",
      "hash": "..."
    }
  ],
  "repository": "project-id",
  "agent_version": "1",
  "prompt_version": "1"
}

The critical detail is the dependency list. If an unrelated file changes, the cached answer should remain valid.

If a relevant file changes, invalidate the entry.

There is one implementation challenge: the scout doesn’t necessarily know which files matter until after exploration. Therefore, record the files it inspected and validate those dependencies when retrieving the answer.

File summaries

Good idea, but summaries should be treated as an optimization for navigation, not a replacement for source code.

I would implement:

File content
    |
    v
Content hash
    |
    v
Summary cache lookup
    |
    +-- Hit --> Read summary
    |
    +-- Miss --> Generate summary --> Save

The cache key should also include the summarization prompt and model/version. Otherwise, changing your summarization strategy won’t regenerate old summaries.

Most importantly, agents must retain the ability to open the original file whenever implementation details matter.

Test result caching

This is potentially one of the most valuable optimizations, but also the easiest one to get wrong.

Consider:

test_auth.py
    |
    +-- auth.py
    +-- permissions.py
    +-- database.py
    +-- settings.py

If permissions.py changes, the authentication tests might need to run again even though test_auth.py itself hasn’t changed.

Therefore, a test cache needs to understand the test’s actual dependency graph.

Its key should account for:

* Test files.
* Source dependencies.
* Relevant configuration.
* Dependencies and lockfiles.
* Runtime and environment.
* Database fixtures or schemas where applicable.

I’d initially restrict test-result caching to deterministic, isolated tests. Integration tests, network-dependent tests, and tests relying on external state should not be skipped just because their source hashes match.

A cached passing test is not proof that today’s environment is healthy.

Plan reuse

I particularly like this one.

Over time, your harness could develop a historical knowledge base of completed engineering work.

For example:

Feature: Authentication
Historical observations:
- Average implementation time: 45 minutes
- Average units: 4
- Average review iterations: 2
- Common dependencies: permissions, users, sessions

When a similar feature arrives, the planning agent has real historical evidence rather than inventing estimates.

One distinction: reuse the previous plan as a starting point, then adapt it to the current codebase. Similar feature descriptions don’t guarantee similar implementation complexity.

Unit decomposition

This is where I see the greatest architectural potential.

Imagine a feature divided into:

Feature: Customer management
Unit A: Database schema
Unit B: Backend API
Unit C: Permissions
Unit D: Frontend UI
Unit E: Integration

Suppose a subsequent fix only modifies the frontend UI.

Your harness should not need to repeat all work for the database schema and backend API.

However, units must have explicit dependencies. If Unit B depends on Unit A, changing A can invalidate B.

I’d represent the work as a dependency DAG:

flowchart TD
    A[Database Schema] --> B[Backend API]
    B --> C[Permissions]
    B --> D[Frontend UI]
    C --> E[Integration Tests]
    D --> E
    E --> F[Feature Complete]
    style A fill:#334155,color:#fff
    style B fill:#334155,color:#fff
    style C fill:#334155,color:#fff
    style D fill:#334155,color:#fff
    style E fill:#475569,color:#fff
    style F fill:#166534,color:#fff

When a unit changes, invalidate that unit and its downstream dependents, not the entire feature.

You should still perform appropriate integration checks before declaring the feature complete.

2. The architectural improvement I’d make

I wouldn’t implement five independent caching mechanisms.

I’d build one shared Memoization Engine that all five systems use.

Agent Memoization Engine

Memoization Engine

Shared cache management and validation

Exploration Cache

File Summary Cache

Test Result Cache

Plan Cache

Unit Result Cache

Content hashing

Identify exact inputs.

Dependency tracking

Know what invalidates results.

Cache validation

Validate before reuse.

Cache observability

Track hits, misses and savings.

I’d make each cache entry follow a shared structure:

{
  "id": "content-addressed-id",
  "type": "exploration",
  "inputs_hash": "...",
  "dependencies": [],
  "result": {},
  "agent_version": "...",
  "prompt_version": "...",
  "schema_version": 1
}

Store the actual result separately from its metadata if entries become large.

I’d also include:

* Atomic writes to avoid corrupted entries when multiple agents work concurrently.
* Cache versioning and migration.
* A maximum storage size and eviction policy.
* Explicit cache hit/miss logging.
* A bypass option for agents that need fresh investigation.

3. What I would implement first

Your proposed cheapest test is sensible. I’d make the experiment slightly more rigorous.

Phase 1: Exploration cache only

* Run an M-sized feature without caching.
* Record scout token consumption, wall time, inspected files, and findings.
* Run the same feature again with caching enabled.
* Measure cache hits, tokens saved, and elapsed time.
* Change one file that was part of the scout’s investigation.
* Repeat the investigation and verify that the cached answer is invalidated.
* Change an unrelated file and verify that the cache remains valid.

The two invalidation tests are important. A cache that saves tokens but returns stale architectural information is merely a faster way to make mistakes.

Metrics I’d track:

Metric	Purpose
Cache hit rate	How frequently previous work is reused
Tokens saved	Actual reduction in agent consumption
Wall time saved	Actual execution improvement
Invalidation accuracy	Whether relevant changes invalidate results
Incorrect reuse rate	Whether stale information reaches agents

4. One additional idea: cache knowledge, not just answers

There is an opportunity beyond what you’ve described.

Imagine the harness has spent 20 sessions working on the same project.

It has repeatedly discovered:

* Certain directories contain generated code.
* Certain modules must never be modified directly.
* The project has specific architectural conventions.
* Certain test commands are unreliable.
* Certain implementation patterns are preferred.

Instead of making every scout rediscover these facts, the harness gradually develops a validated project knowledge base.

I’d separate this into two categories:

Project knowledge: Persistent architectural facts and conventions.

Task knowledge: Results from specific investigations, implementations, tests, and plans.

Project knowledge changes relatively infrequently. Task knowledge is more granular and should have precise dependencies.

This distinction will make cache management significantly easier as the system grows.

My verdict

Worth implementing

I would prioritize it as follows:

* Exploration cache.
* Shared content-addressed memoization engine.
* File summaries.
* Dependency-aware unit reuse.
* Test-result caching.
* Historical plan reuse and estimation.

The important architectural decision is to make this a core capability of the harness, rather than a collection of unrelated optimizations.

One final point: don’t measure success purely by reduced token consumption. Measure whether the harness produces the same or better engineering results with less repeated work.

That’s the actual objective: agents should spend their intelligence solving new problems, not repeatedly rediscovering old answers.