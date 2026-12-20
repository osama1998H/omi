I think this is a **very strong idea for an agent harness**, and I'd implement it. However, I'd make one important distinction: what you're describing is closer to **memoization, content-addressed caching, and incremental computation** than traditional dynamic programming.

The underlying principle is sound: an agent should not repeatedly pay the computational cost of discovering something that has already been established.

There are some important details I'd tighten before implementing it.

## **1. Evaluation of the five applications**

| Application        | Value       | My assessment                                          |
| ------------------ | ----------- | ------------------------------------------------------ |
| Exploration cache  | Very high   | Implement first.                                       |
| File summaries     | High        | Useful, provided summaries never replace source code.  |
| Test result cache  | Very high   | Powerful, but requires rigorous dependency tracking.   |
| Plan reuse         | Medium–high | Reuse plans as templates, not authoritative solutions. |
| Unit decomposition | Very high   | Potentially the biggest long-term improvement.         |

### **Exploration cache**

This is the best starting point.

Imagine an agent investigates:

- Where authentication is implemented.
- How database migrations work.
- Where API endpoints are registered.
- What architectural conventions the project follows.

The findings are saved. A subsequent agent can retrieve them instead of performing the same investigation.

One modification: don't key the cache only by the question and repository hash.

I'd store something like:

```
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
```

The critical detail is the dependency list. If an unrelated file changes, the cached answer should remain valid.

If a relevant file changes, invalidate the entry.

There is one implementation challenge: the scout doesn't necessarily know which files matter until after exploration. Therefore, record the files it inspected and validate those dependencies when retrieving the answer.

### **File summaries**

Good idea, but summaries should be treated as an optimization for navigation, not a replacement for source code.

I would implement:

```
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
```

The cache key should also include the summarization prompt and model/version. Otherwise, changing your summarization strategy won't regenerate old summaries.

Most importantly, agents must retain the ability to open the original file whenever implementation details matter.

### **Test result caching**

This is potentially one of the most valuable optimizations, but also the easiest one to get wrong.

Consider:

```
test_auth.py
    |
    +-- auth.py
    +-- permissions.py
    +-- database.py
    +-- settings.py
```

If `permissions.py` changes, the authentication tests might need to run again even though `test_auth.py` itself hasn't changed.

Therefore, a test cache needs to understand the test's actual dependency graph.

Its key should account for:

- Test files.
- Source dependencies.
- Relevant configuration.
- Dependencies and lockfiles.
- Runtime and environment.
- Database fixtures or schemas where applicable.

I'd initially restrict test-result caching to deterministic, isolated tests. Integration tests, network-dependent tests, and tests relying on external state should not be skipped just because their source hashes match.

A cached passing test is not proof that today's environment is healthy.

### **Plan reuse**

I particularly like this one.

Over time, your harness could develop a historical knowledge base of completed engineering work.

For example:

```
Feature: Authentication

Historical observations:
- Average implementation time: 45 minutes
- Average units: 4
- Average review iterations: 2
- Common dependencies: permissions, users, sessions
```

When a similar feature arrives, the planning agent has real historical evidence rather than inventing estimates.

One distinction: reuse the previous plan as a starting point, then adapt it to the current codebase. Similar feature descriptions don't guarantee similar implementation complexity.

### **Unit decomposition**

This is where I see the greatest architectural potential.

Imagine a feature divided into:

```
Feature: Customer management

Unit A: Database schema
Unit B: Backend API
Unit C: Permissions
Unit D: Frontend UI
Unit E: Integration
```

Suppose a subsequent fix only modifies the frontend UI.

Your harness should not need to repeat all work for the database schema and backend API.

However, units must have explicit dependencies. If Unit B depends on Unit A, changing A can invalidate B.

I'd represent the work as a dependency DAG:

\#chatgpt-mermaid-\_r_c3\_{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";font-size:16px;fill:rgb(237, 237, 237);}@keyframes edge-animation-frame{from{stroke-dashoffset:0;}}@keyframes dash{to{stroke-dashoffset:0;}}#chatgpt-mermaid-\_r_c3\_ .edge-animation-slow{stroke-dasharray:9,5!important;stroke-dashoffset:900;animation:dash 50s linear infinite;stroke-linecap:round;}#chatgpt-mermaid-\_r_c3\_ .edge-animation-fast{stroke-dasharray:9,5!important;stroke-dashoffset:900;animation:dash 20s linear infinite;stroke-linecap:round;}#chatgpt-mermaid-\_r_c3\_ .error-icon{fill:rgb(48, 48, 48);}#chatgpt-mermaid-\_r_c3\_ .error-text{fill:rgb(237, 237, 237);stroke:rgb(237, 237, 237);}#chatgpt-mermaid-\_r_c3\_ .edge-thickness-normal{stroke-width:1px;}#chatgpt-mermaid-\_r_c3\_ .edge-thickness-thick{stroke-width:3.5px;}#chatgpt-mermaid-\_r_c3\_ .edge-pattern-solid{stroke-dasharray:0;}#chatgpt-mermaid-\_r_c3\_ .edge-thickness-invisible{stroke-width:0;fill:none;}#chatgpt-mermaid-\_r_c3\_ .edge-pattern-dashed{stroke-dasharray:3;}#chatgpt-mermaid-\_r_c3\_ .edge-pattern-dotted{stroke-dasharray:2;}#chatgpt-mermaid-\_r_c3\_ .marker{fill:rgb(175, 175, 175);stroke:rgb(175, 175, 175);}#chatgpt-mermaid-\_r_c3\_ .marker.cross{stroke:rgb(175, 175, 175);}#chatgpt-mermaid-\_r_c3\_ svg{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";font-size:16px;}#chatgpt-mermaid-\_r_c3\_ p{margin:0;}#chatgpt-mermaid-\_r_c3\_ .label{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";color:rgb(237, 237, 237);}#chatgpt-mermaid-\_r_c3\_ .cluster-label text{fill:rgb(237, 237, 237);}#chatgpt-mermaid-\_r_c3\_ .cluster-label span{color:rgb(237, 237, 237);}#chatgpt-mermaid-\_r_c3\_ .cluster-label span p{background-color:transparent;}#chatgpt-mermaid-\_r_c3\_ .label text,#chatgpt-mermaid-\_r_c3\_ span{fill:rgb(237, 237, 237);color:rgb(237, 237, 237);}#chatgpt-mermaid-\_r_c3\_ .node rect,#chatgpt-mermaid-\_r_c3\_ .node circle,#chatgpt-mermaid-\_r_c3\_ .node ellipse,#chatgpt-mermaid-\_r_c3\_ .node polygon,#chatgpt-mermaid-\_r_c3\_ .node path{fill:rgb(9, 23, 44);stroke:rgb(31, 78, 148);stroke-width:1px;}#chatgpt-mermaid-\_r_c3\_ .rough-node .label text,#chatgpt-mermaid-\_r_c3\_ .node .label text,#chatgpt-mermaid-\_r_c3\_ .image-shape .label,#chatgpt-mermaid-\_r_c3\_ .icon-shape .label{text-anchor:middle;}#chatgpt-mermaid-\_r_c3\_ .node .katex path{fill:#000;stroke:#000;stroke-width:1px;}#chatgpt-mermaid-\_r_c3\_ .rough-node .label,#chatgpt-mermaid-\_r_c3\_ .node .label,#chatgpt-mermaid-\_r_c3\_ .image-shape .label,#chatgpt-mermaid-\_r_c3\_ .icon-shape .label{text-align:center;}#chatgpt-mermaid-\_r_c3\_ .node.clickable{cursor:pointer;}#chatgpt-mermaid-\_r_c3\_ .root .anchor path{fill:rgb(175, 175, 175)!important;stroke-width:0;stroke:rgb(175, 175, 175);}#chatgpt-mermaid-\_r_c3\_ .arrowheadPath{fill:rgb(175, 175, 175);}#chatgpt-mermaid-\_r_c3\_ .edgePath .path{stroke:rgb(175, 175, 175);stroke-width:1px;}#chatgpt-mermaid-\_r_c3\_ .flowchart-link{stroke:rgb(175, 175, 175);fill:none;}#chatgpt-mermaid-\_r_c3\_ .edgeLabel{background-color:rgb(0, 0, 0);text-align:center;}#chatgpt-mermaid-\_r_c3\_ .edgeLabel p{background-color:rgb(0, 0, 0);}#chatgpt-mermaid-\_r_c3\_ .edgeLabel rect{opacity:0.5;background-color:rgb(0, 0, 0);fill:rgb(0, 0, 0);}#chatgpt-mermaid-\_r_c3\_ .labelBkg{background-color:rgba(0, 0, 0, 0.5);}#chatgpt-mermaid-\_r_c3\_ .cluster rect{fill:rgb(48, 48, 48);stroke:rgba(255, 255, 255, 0.15);stroke-width:1px;}#chatgpt-mermaid-\_r_c3\_ .cluster text{fill:rgb(237, 237, 237);}#chatgpt-mermaid-\_r_c3\_ .cluster span{color:rgb(237, 237, 237);}#chatgpt-mermaid-\_r_c3\_ div.mermaidTooltip{position:absolute;text-align:center;max-width:200px;padding:2px;font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";font-size:12px;background:rgb(48, 48, 48);border:1px solid rgba(255, 255, 255, 0.15);border-radius:2px;pointer-events:none;z-index:100;}#chatgpt-mermaid-\_r_c3\_ .flowchartTitleText{text-anchor:middle;font-size:18px;fill:rgb(237, 237, 237);}#chatgpt-mermaid-\_r_c3\_ rect.text{fill:none;stroke-width:0;}#chatgpt-mermaid-\_r_c3\_ .icon-shape,#chatgpt-mermaid-\_r_c3\_ .image-shape{background-color:rgb(0, 0, 0);text-align:center;}#chatgpt-mermaid-\_r_c3\_ .icon-shape p,#chatgpt-mermaid-\_r_c3\_ .image-shape p{background-color:rgb(0, 0, 0);padding:2px;}#chatgpt-mermaid-\_r_c3\_ .icon-shape .label rect,#chatgpt-mermaid-\_r_c3\_ .image-shape .label rect{opacity:0.5;background-color:rgb(0, 0, 0);fill:rgb(0, 0, 0);}#chatgpt-mermaid-\_r_c3\_ .label-icon{display:inline-block;height:1em;overflow:visible;vertical-align:-0.125em;}#chatgpt-mermaid-\_r_c3\_ .node .label-icon path{fill:currentColor;stroke:revert;stroke-width:revert;}#chatgpt-mermaid-\_r_c3\_ .node .neo-node{stroke:rgb(31, 78, 148);}#chatgpt-mermaid-\_r_c3\_ [data-look="neo"].node rect,#chatgpt-mermaid-\_r_c3\_ [data-look="neo"].cluster rect,#chatgpt-mermaid-\_r_c3\_ [data-look="neo"].node polygon{stroke:url(#chatgpt-mermaid-\_r_c3\_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-\_r_c3\_ [data-look="neo"].swimlane.cluster rect{filter:none;}#chatgpt-mermaid-\_r_c3\_ [data-look="neo"].node path{stroke:url(#chatgpt-mermaid-\_r_c3\_-gradient);stroke-width:1px;}#chatgpt-mermaid-\_r_c3\_ [data-look="neo"].node .outer-path{filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-\_r_c3\_ [data-look="neo"].node .neo-line path{stroke:rgb(31, 78, 148);filter:none;}#chatgpt-mermaid-\_r_c3\_ [data-look="neo"].node circle{stroke:url(#chatgpt-mermaid-\_r_c3\_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-\_r_c3\_ [data-look="neo"].node circle .state-start{fill:#000000;}#chatgpt-mermaid-\_r_c3\_ [data-look="neo"].icon-shape .icon{fill:url(#chatgpt-mermaid-\_r_c3\_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-\_r_c3\_ [data-look="neo"].icon-shape .icon-neo path{stroke:url(#chatgpt-mermaid-\_r_c3\_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-\_r_c3\_ .node text{font-size:14px;font-weight:600;letter-spacing:normal;fill:rgb(232, 232, 232);}#chatgpt-mermaid-\_r_c3\_ .edgeLabels text{font-size:13px;font-weight:600;letter-spacing:-0.08px;fill:rgb(232, 232, 232);}#chatgpt-mermaid-\_r_c3\_ .node tspan[font-weight="normal"],#chatgpt-mermaid-\_r_c3\_ .edgeLabels tspan[font-weight="normal"]{font-weight:600;}#chatgpt-mermaid-\_r_c3\_ .edgeLabel .label rect{opacity:1;rx:13px;ry:13px;fill:rgb(19, 19, 19);stroke:rgb(47, 47, 47);stroke-width:1px;}#chatgpt-mermaid-\_r_c3\_ .node rect,#chatgpt-mermaid-\_r_c3\_ .node circle,#chatgpt-mermaid-\_r_c3\_ .node ellipse,#chatgpt-mermaid-\_r_c3\_ .node polygon,#chatgpt-mermaid-\_r_c3\_ .node path{fill:rgb(24, 24, 24);stroke:rgba(255, 255, 255, 0.1);stroke-width:1px;}#chatgpt-mermaid-\_r_c3\_ .node rect{rx:16px;ry:16px;}#chatgpt-mermaid-\_r_c3\_ .mermaid-decision .label-container{fill:rgb(19, 19, 19);stroke:rgb(47, 47, 47);stroke-dasharray:2,2;}#chatgpt-mermaid-\_r_c3\_ .edgePaths .flowchart-link{stroke:rgb(175, 175, 175);stroke-width:1px;stroke-linecap:round;stroke-linejoin:round;}#chatgpt-mermaid-\_r_c3\_ .marker{fill:rgb(175, 175, 175);stroke:rgb(175, 175, 175);}#chatgpt-mermaid-\_r_c3\_ :root{--mermaid-font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";}Database SchemaBackend APIPermissionsFrontend UIIntegration TestsFeature Complete

When a unit changes, invalidate that unit and its downstream dependents, not the entire feature.

You should still perform appropriate integration checks before declaring the feature complete.

## **2. The architectural improvement I'd make**

I wouldn't implement five independent caching mechanisms.

I'd build one shared **Memoization Engine** that all five systems use.

## **Agent Memoization Engine**

**Memoization Engine**

Shared cache management and validation

Exploration Cache

File Summary Cache

Test Result Cache

Plan Cache

Unit Result Cache

**Content hashing**

Identify exact inputs.

**Dependency tracking**

Know what invalidates results.

**Cache validation**

Validate before reuse.

**Cache observability**

Track hits, misses and savings.

I'd make each cache entry follow a shared structure:

```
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
```

Store the actual result separately from its metadata if entries become large.

I'd also include:

- Atomic writes to avoid corrupted entries when multiple agents work concurrently.
- Cache versioning and migration.
- A maximum storage size and eviction policy.
- Explicit cache hit/miss logging.
- A bypass option for agents that need fresh investigation.

## **3. What I would implement first**

Your proposed cheapest test is sensible. I'd make the experiment slightly more rigorous.

**Phase 1: Exploration cache only**

1. Run an M-sized feature without caching.
2. Record scout token consumption, wall time, inspected files, and findings.
3. Run the same feature again with caching enabled.
4. Measure cache hits, tokens saved, and elapsed time.
5. Change one file that was part of the scout's investigation.
6. Repeat the investigation and verify that the cached answer is invalidated.
7. Change an unrelated file and verify that the cache remains valid.

The two invalidation tests are important. A cache that saves tokens but returns stale architectural information is merely a faster way to make mistakes.

**Metrics I'd track:**

| Metric                | Purpose                                     |
| --------------------- | ------------------------------------------- |
| Cache hit rate        | How frequently previous work is reused      |
| Tokens saved          | Actual reduction in agent consumption       |
| Wall time saved       | Actual execution improvement                |
| Invalidation accuracy | Whether relevant changes invalidate results |
| Incorrect reuse rate  | Whether stale information reaches agents    |

## **4. One additional idea: cache knowledge, not just answers**

There is an opportunity beyond what you've described.

Imagine the harness has spent 20 sessions working on the same project.

It has repeatedly discovered:

- Certain directories contain generated code.
- Certain modules must never be modified directly.
- The project has specific architectural conventions.
- Certain test commands are unreliable.
- Certain implementation patterns are preferred.

Instead of making every scout rediscover these facts, the harness gradually develops a validated project knowledge base.

I'd separate this into two categories:

**Project knowledge:** Persistent architectural facts and conventions.

**Task knowledge:** Results from specific investigations, implementations, tests, and plans.

Project knowledge changes relatively infrequently. Task knowledge is more granular and should have precise dependencies.

This distinction will make cache management significantly easier as the system grows.

## **My verdict**

Worth implementing

I would prioritize it as follows:

1. Exploration cache.
2. Shared content-addressed memoization engine.
3. File summaries.
4. Dependency-aware unit reuse.
5. Test-result caching.
6. Historical plan reuse and estimation.

The important architectural decision is to make this a **core capability of the harness**, rather than a collection of unrelated optimizations.

One final point: don't measure success purely by reduced token consumption. Measure whether the harness produces the same or better engineering results with less repeated work.

That's the actual objective: **agents should spend their intelligence solving new problems, not repeatedly rediscovering old answers.**