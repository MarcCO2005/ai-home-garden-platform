# Phase 3 — LangGraph Orchestrator Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a LangGraph content pipeline orchestrator with 7 stub stages (keyword research → content generation → validation → scoring → publication → monitoring → improvement) that runs async, checkpoints state, and streams agent events to Redis for the WebSocket endpoint.

**Architecture:** The orchestrator lives in `services/orchestrator/` and is fully independent of the gateway. Each pipeline stage is an async node function that updates state and publishes a Redis pub/sub event to `agent_logs:{workflow_run_id}`. The runner function wraps the compiled graph, updates the `WorkflowRun` DB record on start/complete/fail, and can be called from background tasks (Phase 4 ARQ) or tests. Phase 5 will replace the stub node bodies with actual LLM agents.

**Tech Stack:** LangGraph 0.2+, langgraph (StateGraph, START, END, MemorySaver), structlog (already installed), shared/ layer (scoring, cache, db, logging).

---

## File Map

**Create:**
- `services/orchestrator/__init__.py` — empty
- `services/orchestrator/state.py` — `ContentPipelineState` TypedDict
- `services/orchestrator/nodes.py` — 7 async node functions + `_emit()` Redis helper
- `services/orchestrator/graph.py` — `build_graph(checkpointer)` → compiled LangGraph
- `services/orchestrator/runner.py` — `run_pipeline(db, workflow_run_id, keywords)` async function
- `tests/orchestrator/__init__.py` — empty
- `tests/orchestrator/test_state.py`
- `tests/orchestrator/test_graph.py`
- `tests/orchestrator/test_nodes.py`
- `tests/orchestrator/test_runner.py`

**Modify:**
- `requirements.txt` — add `langgraph>=0.2`

---

## Task 1: Install LangGraph + ContentPipelineState

**Files:**
- Create: `services/orchestrator/__init__.py`
- Create: `services/orchestrator/state.py`
- Create: `tests/orchestrator/__init__.py`
- Create: `tests/orchestrator/test_state.py`
- Modify: `requirements.txt`

- [ ] **Step 1: Install langgraph**

```powershell
python -m pip install "langgraph>=0.2"
```

Expected: installs without error. Verify:
```powershell
python -c "import langgraph; print(langgraph.__version__)"
```

- [ ] **Step 2: Append to requirements.txt (UTF-16 LE encoded)**

```powershell
$lines = Get-Content requirements.txt -Encoding Unicode
$lines += "langgraph>=0.2"
Set-Content requirements.txt -Encoding Unicode -Value $lines
```

- [ ] **Step 3: Write the failing test**

`tests/orchestrator/test_state.py`:

```python
import pytest
from services.orchestrator.state import ContentPipelineState, make_initial_state


def test_make_initial_state_returns_required_keys():
    state = make_initial_state(
        workflow_run_id="abc-123",
        keywords=["best tomato varieties"],
    )
    assert state["workflow_run_id"] == "abc-123"
    assert state["keywords"] == ["best tomato varieties"]
    assert state["target_keyword"] is None
    assert state["article_content"] is None
    assert state["seo_score"] is None
    assert state["quality_score"] is None
    assert state["validation_passed"] is False
    assert state["status"] == "started"
    assert state["errors"] == []
```

- [ ] **Step 4: Run to confirm it fails**

```bash
python -m pytest tests/orchestrator/test_state.py -v
```

Expected: `ModuleNotFoundError` — module does not exist yet.

- [ ] **Step 5: Create empty init files**

`services/orchestrator/__init__.py` — empty  
`tests/orchestrator/__init__.py` — empty

- [ ] **Step 6: Create state.py**

`services/orchestrator/state.py`:

```python
from typing import TypedDict, Optional


class ContentPipelineState(TypedDict):
    workflow_run_id: str
    keywords: list[str]
    target_keyword: Optional[str]
    article_title: Optional[str]
    article_content: Optional[str]
    article_slug: Optional[str]
    seo_score: Optional[float]
    quality_score: Optional[float]
    validation_passed: bool
    status: str
    errors: list[str]


def make_initial_state(workflow_run_id: str, keywords: list[str]) -> ContentPipelineState:
    return ContentPipelineState(
        workflow_run_id=workflow_run_id,
        keywords=keywords,
        target_keyword=None,
        article_title=None,
        article_content=None,
        article_slug=None,
        seo_score=None,
        quality_score=None,
        validation_passed=False,
        status="started",
        errors=[],
    )
```

- [ ] **Step 7: Run test — must PASS**

```bash
python -m pytest tests/orchestrator/test_state.py -v
```

Expected: `1 passed`

- [ ] **Step 8: Commit**

```bash
git add services/orchestrator/__init__.py services/orchestrator/state.py tests/orchestrator/__init__.py tests/orchestrator/test_state.py requirements.txt
git commit -m "feat: add LangGraph install and ContentPipelineState TypedDict"
```

---

## Task 2: Stub Nodes + Redis Event Emitter

**Files:**
- Create: `services/orchestrator/nodes.py`
- Create: `tests/orchestrator/test_nodes.py`

Each node receives the full `ContentPipelineState`, performs stub work, publishes a Redis event, and returns a `dict` with only the keys it updates (LangGraph merges partials automatically).

- [ ] **Step 1: Write the failing tests**

`tests/orchestrator/test_nodes.py`:

```python
import pytest
from unittest.mock import AsyncMock, patch
from services.orchestrator.state import make_initial_state
from services.orchestrator import nodes


@pytest.fixture
def base_state():
    return make_initial_state("run-001", ["best tomato varieties"])


@pytest.mark.asyncio
async def test_keyword_research_node_sets_target_keyword(base_state):
    with patch("services.orchestrator.nodes._emit", new_callable=AsyncMock):
        result = await nodes.keyword_research_node(base_state)
    assert result["target_keyword"] == "best tomato varieties"
    assert result["status"] == "keyword_research_done"


@pytest.mark.asyncio
async def test_content_generation_node_sets_article_fields(base_state):
    base_state["target_keyword"] = "best tomato varieties"
    with patch("services.orchestrator.nodes._emit", new_callable=AsyncMock):
        result = await nodes.content_generation_node(base_state)
    assert result["article_title"] is not None
    assert result["article_content"] is not None
    assert result["article_slug"] is not None
    assert result["status"] == "content_generated"


@pytest.mark.asyncio
async def test_validation_node_passes_when_content_present(base_state):
    base_state["article_content"] = "Some article content here."
    with patch("services.orchestrator.nodes._emit", new_callable=AsyncMock):
        result = await nodes.validation_node(base_state)
    assert result["validation_passed"] is True
    assert result["status"] == "validation_done"


@pytest.mark.asyncio
async def test_scoring_node_returns_float_scores(base_state):
    base_state["article_content"] = "Best tomato varieties for your home garden. Tomato growing tips."
    base_state["target_keyword"] = "best tomato varieties"
    base_state["article_title"] = "Best Tomato Varieties"
    with patch("services.orchestrator.nodes._emit", new_callable=AsyncMock):
        result = await nodes.scoring_node(base_state)
    assert isinstance(result["seo_score"], float)
    assert isinstance(result["quality_score"], float)
    assert 0.0 <= result["seo_score"] <= 100.0
    assert 0.0 <= result["quality_score"] <= 100.0


@pytest.mark.asyncio
async def test_emit_publishes_to_redis():
    mock_redis = AsyncMock()
    mock_redis.publish = AsyncMock()
    with patch("services.orchestrator.nodes.get_redis", new_callable=AsyncMock, return_value=mock_redis):
        await nodes._emit("run-001", "keyword_research", "running")
    mock_redis.publish.assert_called_once()
    channel, payload = mock_redis.publish.call_args[0]
    assert channel == "agent_logs:run-001"
    assert "keyword_research" in payload
```

- [ ] **Step 2: Run to confirm they fail**

```bash
python -m pytest tests/orchestrator/test_nodes.py -v
```

Expected: `ModuleNotFoundError` — `services.orchestrator.nodes` does not exist.

- [ ] **Step 3: Create nodes.py**

`services/orchestrator/nodes.py`:

```python
import json
from shared.logging.structured import get_logger
from shared.cache.redis import get_redis
from shared.scoring.engine import SeoScorer, QualityScorer
from services.orchestrator.state import ContentPipelineState

logger = get_logger(__name__)


async def _emit(workflow_run_id: str, agent: str, status: str, data: dict | None = None) -> None:
    try:
        redis = await get_redis()
        payload = json.dumps({
            "agent": agent,
            "status": status,
            "workflow_run_id": workflow_run_id,
            **(data or {}),
        })
        await redis.publish(f"agent_logs:{workflow_run_id}", payload)
    except Exception as exc:
        logger.warning("redis.publish.failed", agent=agent, error=str(exc))


async def keyword_research_node(state: ContentPipelineState) -> dict:
    wid = state["workflow_run_id"]
    await _emit(wid, "keyword_research", "running")
    logger.info("node.keyword_research.start", workflow_run_id=wid)
    target = state["keywords"][0] if state["keywords"] else "home garden tips"
    await _emit(wid, "keyword_research", "done", {"target_keyword": target})
    return {"target_keyword": target, "status": "keyword_research_done"}


async def content_generation_node(state: ContentPipelineState) -> dict:
    wid = state["workflow_run_id"]
    await _emit(wid, "content_generation", "running")
    logger.info("node.content_generation.start", workflow_run_id=wid)
    kw = state.get("target_keyword") or "gardening"
    title = f"Complete Guide to {kw.title()}"
    slug = kw.lower().replace(" ", "-")[:80]
    content = (
        f"# {title}\n\n"
        f"Growing {kw} successfully requires the right approach. "
        f"In this comprehensive guide we cover everything you need to know about {kw}. "
        f"Whether you are a beginner or experienced gardener, {kw} can transform your garden.\n\n"
        f"## Getting Started\n\nStart with quality soil and adequate sunlight.\n\n"
        f"## Common Mistakes\n\nAvoid overwatering and poor drainage.\n\n"
        f"## FAQ\n\n**Q: When to plant?** A: Spring is ideal.\n"
    )
    await _emit(wid, "content_generation", "done")
    return {
        "article_title": title,
        "article_slug": slug,
        "article_content": content,
        "status": "content_generated",
    }


async def validation_node(state: ContentPipelineState) -> dict:
    wid = state["workflow_run_id"]
    await _emit(wid, "validation", "running")
    logger.info("node.validation.start", workflow_run_id=wid)
    passed = bool(state.get("article_content"))
    await _emit(wid, "validation", "done", {"passed": passed})
    return {"validation_passed": passed, "status": "validation_done"}


async def scoring_node(state: ContentPipelineState) -> dict:
    wid = state["workflow_run_id"]
    await _emit(wid, "scoring", "running")
    logger.info("node.scoring.start", workflow_run_id=wid)
    content = state.get("article_content") or ""
    keyword = state.get("target_keyword") or ""
    title = state.get("article_title") or ""
    words = content.split()
    heading_count = content.count("\n#")
    has_faq = "FAQ" in content or "faq" in content.lower()
    seo_breakdown = SeoScorer().score(
        content=content,
        title=title,
        primary_keyword=keyword,
        semantic_keywords=[keyword] if keyword else [],
        has_faq=has_faq,
        has_internal_links=False,
        heading_count=heading_count,
        word_count=len(words),
    )
    quality_breakdown = QualityScorer().score(content=content)
    await _emit(wid, "scoring", "done", {
        "seo_score": seo_breakdown.total,
        "quality_score": quality_breakdown.total,
    })
    return {
        "seo_score": seo_breakdown.total,
        "quality_score": quality_breakdown.total,
        "status": "scoring_done",
    }


async def publication_node(state: ContentPipelineState) -> dict:
    wid = state["workflow_run_id"]
    await _emit(wid, "publication", "running")
    logger.info("node.publication.start", workflow_run_id=wid)
    await _emit(wid, "publication", "done")
    return {"status": "published"}


async def monitoring_node(state: ContentPipelineState) -> dict:
    wid = state["workflow_run_id"]
    await _emit(wid, "monitoring", "running")
    logger.info("node.monitoring.start", workflow_run_id=wid)
    await _emit(wid, "monitoring", "done")
    return {"status": "monitoring_done"}


async def improvement_node(state: ContentPipelineState) -> dict:
    wid = state["workflow_run_id"]
    await _emit(wid, "improvement", "running")
    logger.info("node.improvement.start", workflow_run_id=wid)
    await _emit(wid, "improvement", "done")
    return {"status": "completed"}
```

- [ ] **Step 4: Run tests — must all PASS**

```bash
python -m pytest tests/orchestrator/test_nodes.py -v
```

Expected: `5 passed`

- [ ] **Step 5: Commit**

```bash
git add services/orchestrator/nodes.py tests/orchestrator/test_nodes.py
git commit -m "feat: add orchestrator stub nodes with Redis pub/sub event emission"
```

---

## Task 3: Graph Definition

**Files:**
- Create: `services/orchestrator/graph.py`
- Create: `tests/orchestrator/test_graph.py`

- [ ] **Step 1: Write the failing tests**

`tests/orchestrator/test_graph.py`:

```python
import pytest
from langgraph.checkpoint.memory import MemorySaver
from services.orchestrator.graph import build_graph


def test_build_graph_compiles_without_error():
    graph = build_graph()
    assert graph is not None


def test_graph_has_all_seven_nodes():
    graph = build_graph()
    node_names = set(graph.nodes.keys())
    expected = {
        "keyword_research",
        "content_generation",
        "validation",
        "scoring",
        "publication",
        "monitoring",
        "improvement",
    }
    assert expected.issubset(node_names)


def test_build_graph_accepts_custom_checkpointer():
    checkpointer = MemorySaver()
    graph = build_graph(checkpointer=checkpointer)
    assert graph is not None


@pytest.mark.asyncio
async def test_graph_runs_end_to_end_with_memory_checkpointer():
    from unittest.mock import AsyncMock, patch
    from services.orchestrator.state import make_initial_state

    with patch("services.orchestrator.nodes._emit", new_callable=AsyncMock):
        graph = build_graph()
        state = make_initial_state("test-run-graph", ["tomato growing tips"])
        config = {"configurable": {"thread_id": "test-run-graph"}}
        result = await graph.ainvoke(state, config=config)

    assert result["status"] == "completed"
    assert result["target_keyword"] == "tomato growing tips"
    assert result["article_content"] is not None
    assert result["validation_passed"] is True
    assert isinstance(result["seo_score"], float)
```

- [ ] **Step 2: Run to confirm they fail**

```bash
python -m pytest tests/orchestrator/test_graph.py -v
```

Expected: `ModuleNotFoundError` — `services.orchestrator.graph` does not exist.

- [ ] **Step 3: Create graph.py**

`services/orchestrator/graph.py`:

```python
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from services.orchestrator.state import ContentPipelineState
from services.orchestrator import nodes


def build_graph(checkpointer=None):
    builder = StateGraph(ContentPipelineState)

    builder.add_node("keyword_research", nodes.keyword_research_node)
    builder.add_node("content_generation", nodes.content_generation_node)
    builder.add_node("validation", nodes.validation_node)
    builder.add_node("scoring", nodes.scoring_node)
    builder.add_node("publication", nodes.publication_node)
    builder.add_node("monitoring", nodes.monitoring_node)
    builder.add_node("improvement", nodes.improvement_node)

    builder.add_edge(START, "keyword_research")
    builder.add_edge("keyword_research", "content_generation")
    builder.add_edge("content_generation", "validation")
    builder.add_edge("validation", "scoring")
    builder.add_edge("scoring", "publication")
    builder.add_edge("publication", "monitoring")
    builder.add_edge("monitoring", "improvement")
    builder.add_edge("improvement", END)

    return builder.compile(checkpointer=checkpointer or MemorySaver())
```

- [ ] **Step 4: Run tests — must all PASS**

```bash
python -m pytest tests/orchestrator/test_graph.py -v
```

Expected: `4 passed`

- [ ] **Step 5: Run all orchestrator tests so far**

```bash
python -m pytest tests/orchestrator/ -v
```

Expected: `10 passed` (1 state + 5 nodes + 4 graph)

- [ ] **Step 6: Commit**

```bash
git add services/orchestrator/graph.py tests/orchestrator/test_graph.py
git commit -m "feat: add LangGraph content pipeline graph with 7-stage linear flow"
```

---

## Task 4: Runner — DB Integration

**Files:**
- Create: `services/orchestrator/runner.py`
- Create: `tests/orchestrator/test_runner.py`

The runner reads the `WorkflowRun` record, sets `status = "running"`, invokes the graph, then updates `status = "completed"` / `"failed"` and stores the final state in `checkpoint_data`.

- [ ] **Step 1: Write the failing tests**

`tests/orchestrator/test_runner.py`:

```python
import uuid
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from services.orchestrator.runner import run_pipeline


def make_mock_db(run_status="pending"):
    db = AsyncMock()
    mock_run = MagicMock()
    mock_run.status = run_status
    mock_run.checkpoint_data = None

    mock_result = MagicMock()
    mock_result.scalar_one.return_value = mock_run
    db.execute = AsyncMock(return_value=mock_result)
    db.commit = AsyncMock()
    return db, mock_run


@pytest.mark.asyncio
async def test_runner_sets_status_running_then_completed():
    db, mock_run = make_mock_db()
    run_id = uuid.uuid4()

    with patch("services.orchestrator.nodes._emit", new_callable=AsyncMock):
        result = await run_pipeline(db, run_id, ["best tomato varieties"])

    assert mock_run.status == "completed"
    assert db.commit.call_count >= 2  # once for "running", once for "completed"
    assert result["status"] == "completed"


@pytest.mark.asyncio
async def test_runner_stores_checkpoint_data():
    db, mock_run = make_mock_db()
    run_id = uuid.uuid4()

    with patch("services.orchestrator.nodes._emit", new_callable=AsyncMock):
        await run_pipeline(db, run_id, ["tomato varieties"])

    assert mock_run.checkpoint_data is not None
    assert "article_content" in mock_run.checkpoint_data


@pytest.mark.asyncio
async def test_runner_sets_failed_on_exception():
    db, mock_run = make_mock_db()
    run_id = uuid.uuid4()

    with patch(
        "services.orchestrator.runner.build_graph",
        side_effect=RuntimeError("graph exploded"),
    ):
        with pytest.raises(RuntimeError, match="graph exploded"):
            await run_pipeline(db, run_id, ["some keyword"])

    assert mock_run.status == "failed"
```

- [ ] **Step 2: Run to confirm they fail**

```bash
python -m pytest tests/orchestrator/test_runner.py -v
```

Expected: `ModuleNotFoundError` — `services.orchestrator.runner` does not exist.

- [ ] **Step 3: Create runner.py**

`services/orchestrator/runner.py`:

```python
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from shared.db.models import WorkflowRun
from shared.logging.structured import get_logger
from services.orchestrator.graph import build_graph
from services.orchestrator.state import ContentPipelineState, make_initial_state

logger = get_logger(__name__)


async def run_pipeline(
    db: AsyncSession,
    workflow_run_id: uuid.UUID,
    keywords: list[str],
) -> ContentPipelineState:
    result = await db.execute(select(WorkflowRun).where(WorkflowRun.id == workflow_run_id))
    run = result.scalar_one()

    run.status = "running"
    await db.commit()

    logger.info("pipeline.start", workflow_run_id=str(workflow_run_id), keywords=keywords)
    graph = build_graph()
    config = {"configurable": {"thread_id": str(workflow_run_id)}}
    initial_state = make_initial_state(
        workflow_run_id=str(workflow_run_id),
        keywords=keywords,
    )

    try:
        final_state = await graph.ainvoke(initial_state, config=config)
        run.status = "completed"
        run.checkpoint_data = {
            k: v for k, v in final_state.items() if k != "workflow_run_id"
        }
        logger.info("pipeline.complete", workflow_run_id=str(workflow_run_id))
    except Exception as exc:
        run.status = "failed"
        run.checkpoint_data = {"error": str(exc)}
        logger.error("pipeline.failed", workflow_run_id=str(workflow_run_id), error=str(exc))
        raise
    finally:
        await db.commit()

    return final_state
```

- [ ] **Step 4: Run tests — must all PASS**

```bash
python -m pytest tests/orchestrator/test_runner.py -v
```

Expected: `3 passed`

- [ ] **Step 5: Run complete test suite**

```bash
python -m pytest tests/ --ignore=tests/shared/test_db_models.py -v
```

Expected: all pass (31 existing + 13 new orchestrator = 44 total)

- [ ] **Step 6: Commit and push**

```bash
git add services/orchestrator/runner.py tests/orchestrator/test_runner.py
git commit -m "feat: add orchestrator runner with DB status tracking and checkpointing"
git push
```

---

## Self-Review

### Spec Coverage

| Requirement | Task |
|-------------|------|
| LangGraph state type | Task 1 |
| 7-stage pipeline (keyword → improvement) | Tasks 2 + 3 |
| Redis pub/sub event emission per node | Task 2 |
| Graph compiles and runs end-to-end | Task 3 |
| DB WorkflowRun status tracking | Task 4 |
| Checkpoint data persisted | Task 4 |
| Error handling / failed status | Task 4 |
| Uses shared/scoring/ in scoring node | Task 2 |
| Uses shared/logging/ everywhere | Tasks 2–4 |

### Placeholder Scan

- No TBD, TODO, or "implement later".
- All node stubs produce real outputs (target_keyword picked from keywords list, real article text, real SEO scores from shared/scoring/).
- All test code is complete with concrete assertions.

### Type Consistency

- `make_initial_state(workflow_run_id, keywords)` defined in Task 1, used in Tasks 3 and 4. ✓
- `keyword_research_node`, `content_generation_node`, `validation_node`, `scoring_node`, `publication_node`, `monitoring_node`, `improvement_node` — defined in Task 2, imported by name in Task 3 `graph.py`. ✓
- `build_graph(checkpointer=None)` defined in Task 3, imported in Task 4 `runner.py`. ✓
- `_emit(workflow_run_id, agent, status, data)` defined in Task 2, patched at `services.orchestrator.nodes._emit` in all tests. ✓
- `SeoScorer().score(content, title, primary_keyword, semantic_keywords, has_faq, has_internal_links, heading_count, word_count)` — signature verified from `shared/scoring/engine.py`. ✓
