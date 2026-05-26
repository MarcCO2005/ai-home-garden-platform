# Phase 4 — ARQ Worker Harness Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Wire an ARQ background worker so that POST /workflows creates a WorkflowRun and immediately enqueues an async pipeline job, decoupling HTTP response time from the multi-stage LangGraph execution.

**Architecture:** ARQ is a Redis-backed async job queue. The gateway enqueues a `run_content_pipeline` job right after inserting the WorkflowRun row. The ARQ worker process picks it up, opens its own DB session, and calls `run_pipeline()` from Phase 3. The HTTP response returns instantly with status `pending`; the WebSocket endpoint (`/ws/logs/{id}`) streams real-time progress via Redis pub/sub. The `WorkflowRunCreate` schema gains an optional `keywords` field (not persisted as a column — it's forwarded to the job).

**Tech Stack:** ARQ 0.26+, arq.connections.RedisSettings, arq.create_pool, shared/db/session.py AsyncSessionLocal (already built), services/orchestrator/runner.py run_pipeline (Phase 3).

---

## File Map

**Create:**
- `services/worker/__init__.py` — empty
- `services/worker/jobs.py` — `run_content_pipeline(ctx, workflow_run_id_str, keywords)` job function
- `services/worker/settings.py` — `WorkerSettings` class (ARQ config + on_startup DB factory)
- `tests/worker/__init__.py` — empty
- `tests/worker/test_jobs.py` — job function tests (DB + runner mocked)

**Modify:**
- `shared/schemas/workflow.py` — add `keywords: list[str] = []` to `WorkflowRunCreate`
- `services/gateway/dependencies.py` — add `get_arq_pool()` async dependency
- `services/gateway/routers/workflows.py` — `create_workflow_run` enqueues job after insert
- `tests/gateway/test_workflows.py` — update create test to verify enqueue is called
- `requirements.txt` — add `arq>=0.26`

---

## Task 1: Install ARQ + Job Function

**Files:**
- Create: `services/worker/__init__.py`
- Create: `services/worker/jobs.py`
- Create: `tests/worker/__init__.py`
- Create: `tests/worker/test_jobs.py`
- Modify: `requirements.txt`

- [ ] **Step 1: Install ARQ**

```powershell
python -m pip install "arq>=0.26"
```

Verify:
```powershell
python -c "import arq; print(arq.__version__)"
```

- [ ] **Step 2: Append to requirements.txt (UTF-16 LE)**

```powershell
$lines = Get-Content requirements.txt -Encoding Unicode
$lines += "arq>=0.26"
Set-Content requirements.txt -Encoding Unicode -Value $lines
```

- [ ] **Step 3: Write the failing tests**

`tests/worker/test_jobs.py`:

```python
import uuid
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from services.worker.jobs import run_content_pipeline


def make_ctx():
    return {"db_session_factory": MagicMock()}


@pytest.mark.asyncio
async def test_job_calls_run_pipeline_with_correct_args():
    ctx = make_ctx()
    run_id = uuid.uuid4()
    mock_db = AsyncMock()
    mock_db.__aenter__ = AsyncMock(return_value=mock_db)
    mock_db.__aexit__ = AsyncMock(return_value=False)
    ctx["db_session_factory"].return_value = mock_db

    with patch("services.worker.jobs.run_pipeline", new_callable=AsyncMock) as mock_run:
        mock_run.return_value = {"status": "completed"}
        result = await run_content_pipeline(ctx, str(run_id), ["best tomato varieties"])

    mock_run.assert_called_once_with(mock_db, run_id, ["best tomato varieties"])
    assert result["status"] == "completed"


@pytest.mark.asyncio
async def test_job_converts_string_uuid_to_uuid_object():
    ctx = make_ctx()
    run_id = uuid.uuid4()
    mock_db = AsyncMock()
    mock_db.__aenter__ = AsyncMock(return_value=mock_db)
    mock_db.__aexit__ = AsyncMock(return_value=False)
    ctx["db_session_factory"].return_value = mock_db

    captured_args = {}

    async def capture(*args, **kwargs):
        captured_args["workflow_run_id"] = args[1]
        return {"status": "completed"}

    with patch("services.worker.jobs.run_pipeline", side_effect=capture):
        await run_content_pipeline(ctx, str(run_id), [])

    assert isinstance(captured_args["workflow_run_id"], uuid.UUID)
    assert captured_args["workflow_run_id"] == run_id


@pytest.mark.asyncio
async def test_job_propagates_pipeline_exception():
    ctx = make_ctx()
    run_id = uuid.uuid4()
    mock_db = AsyncMock()
    mock_db.__aenter__ = AsyncMock(return_value=mock_db)
    mock_db.__aexit__ = AsyncMock(return_value=False)
    ctx["db_session_factory"].return_value = mock_db

    with patch("services.worker.jobs.run_pipeline", new_callable=AsyncMock) as mock_run:
        mock_run.side_effect = RuntimeError("pipeline failed")
        with pytest.raises(RuntimeError, match="pipeline failed"):
            await run_content_pipeline(ctx, str(run_id), ["keyword"])
```

- [ ] **Step 4: Run to confirm they fail**

```bash
python -m pytest tests/worker/test_jobs.py -v
```

Expected: `ModuleNotFoundError` — `services.worker.jobs` does not exist.

- [ ] **Step 5: Create empty init files**

`services/worker/__init__.py` — empty  
`tests/worker/__init__.py` — empty

- [ ] **Step 6: Create jobs.py**

`services/worker/jobs.py`:

```python
import uuid
from shared.logging.structured import get_logger
from services.orchestrator.runner import run_pipeline

logger = get_logger(__name__)


async def run_content_pipeline(ctx: dict, workflow_run_id_str: str, keywords: list[str]) -> dict:
    workflow_run_id = uuid.UUID(workflow_run_id_str)
    logger.info("worker.job.start", workflow_run_id=workflow_run_id_str, keywords=keywords)
    async with ctx["db_session_factory"]() as db:
        final_state = await run_pipeline(db, workflow_run_id, keywords)
    logger.info("worker.job.done", workflow_run_id=workflow_run_id_str, status=final_state.get("status"))
    return {"status": final_state.get("status"), "workflow_run_id": workflow_run_id_str}
```

- [ ] **Step 7: Run tests — must all PASS**

```bash
python -m pytest tests/worker/test_jobs.py -v
```

Expected: `3 passed`

- [ ] **Step 8: Commit**

```bash
git add services/worker/__init__.py services/worker/jobs.py tests/worker/__init__.py tests/worker/test_jobs.py requirements.txt
git commit -m "feat: add ARQ job function for async content pipeline execution"
```

---

## Task 2: Worker Settings

**Files:**
- Create: `services/worker/settings.py`

`WorkerSettings` is a plain class (not a dataclass) that ARQ reads via `arq.worker.Worker`. It declares which functions the worker will handle, how to connect to Redis, and lifecycle hooks to set up the DB session factory in `ctx`.

- [ ] **Step 1: Write the failing test**

Add to `tests/worker/test_jobs.py` (append, do not replace the file):

```python
def test_worker_settings_declares_run_content_pipeline():
    from services.worker.settings import WorkerSettings
    fn_names = [f.__name__ for f in WorkerSettings.functions]
    assert "run_content_pipeline" in fn_names


def test_worker_settings_has_redis_settings():
    from services.worker.settings import WorkerSettings
    assert WorkerSettings.redis_settings is not None
```

- [ ] **Step 2: Run to confirm they fail**

```bash
python -m pytest tests/worker/test_jobs.py::test_worker_settings_declares_run_content_pipeline tests/worker/test_jobs.py::test_worker_settings_has_redis_settings -v
```

Expected: `ImportError` — `services.worker.settings` does not exist.

- [ ] **Step 3: Create settings.py**

`services/worker/settings.py`:

```python
from arq.connections import RedisSettings
from shared.db.session import AsyncSessionLocal
from shared.logging.structured import configure_logging, get_logger
from services.gateway.config import get_settings
from services.worker.jobs import run_content_pipeline

logger = get_logger(__name__)


async def on_startup(ctx: dict) -> None:
    settings = get_settings()
    configure_logging(level=settings.log_level)
    ctx["db_session_factory"] = AsyncSessionLocal
    logger.info("worker.startup")


async def on_shutdown(ctx: dict) -> None:
    logger.info("worker.shutdown")


class WorkerSettings:
    functions = [run_content_pipeline]
    redis_settings = RedisSettings.from_dsn(get_settings().redis_url)
    on_startup = on_startup
    on_shutdown = on_shutdown
    max_jobs = 10
    job_timeout = 600
```

- [ ] **Step 4: Run tests — must all PASS**

```bash
python -m pytest tests/worker/ -v
```

Expected: `5 passed`

- [ ] **Step 5: Commit**

```bash
git add services/worker/settings.py tests/worker/test_jobs.py
git commit -m "feat: add ARQ WorkerSettings with DB session factory and Redis config"
```

---

## Task 3: Gateway Integration — Enqueue on Workflow Create

**Files:**
- Modify: `shared/schemas/workflow.py`
- Modify: `services/gateway/dependencies.py`
- Modify: `services/gateway/routers/workflows.py`
- Modify: `tests/gateway/test_workflows.py`

The `keywords` field is added to `WorkflowRunCreate` so callers can pass them in the POST body. It is not persisted as a DB column — `insert_run` excludes it from the ORM mapping. The ARQ pool is a singleton dependency; tests override it with a mock.

- [ ] **Step 1: Write the updated gateway test**

Open `tests/gateway/test_workflows.py`. Replace the entire file with:

```python
import uuid
import pytest
from datetime import datetime
from httpx import AsyncClient
from unittest.mock import AsyncMock, MagicMock, patch

API_KEY = "dev-secret-key"
HEADERS = {"X-API-Key": API_KEY}


def make_mock_run(**kwargs):
    run = MagicMock()
    run.id = kwargs.get("id", uuid.uuid4())
    run.graph_name = kwargs.get("graph_name", "content_pipeline")
    run.status = kwargs.get("status", "pending")
    run.checkpoint_data = kwargs.get("checkpoint_data", None)
    run.started_at = kwargs.get("started_at", None)
    run.completed_at = kwargs.get("completed_at", None)
    run.created_at = kwargs.get("created_at", datetime.utcnow())
    return run


@pytest.mark.asyncio
async def test_list_workflow_runs_returns_200(client: AsyncClient):
    with patch("services.gateway.routers.workflows.select_runs", new_callable=AsyncMock) as mock_sel:
        mock_sel.return_value = []
        response = await client.get("/workflows", headers=HEADERS)
    assert response.status_code == 200
    assert isinstance(response.json(), list)


@pytest.mark.asyncio
async def test_create_workflow_run_returns_201_and_enqueues_job(client: AsyncClient):
    mock_run = make_mock_run()
    mock_pool = AsyncMock()
    mock_pool.enqueue_job = AsyncMock()

    with patch("services.gateway.routers.workflows.insert_run", new_callable=AsyncMock) as mock_ins, \
         patch("services.gateway.routers.workflows.get_arq_pool", new_callable=AsyncMock, return_value=mock_pool):
        mock_ins.return_value = mock_run
        response = await client.post(
            "/workflows",
            json={"graph_name": "content_pipeline", "keywords": ["best tomato varieties"]},
            headers=HEADERS,
        )

    assert response.status_code == 201
    assert response.json()["graph_name"] == "content_pipeline"
    mock_pool.enqueue_job.assert_called_once_with(
        "run_content_pipeline",
        str(mock_run.id),
        ["best tomato varieties"],
    )


@pytest.mark.asyncio
async def test_get_workflow_run_not_found_returns_404(client: AsyncClient):
    with patch("services.gateway.routers.workflows.get_run_by_id", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = None
        response = await client.get(f"/workflows/{uuid.uuid4()}", headers=HEADERS)
    assert response.status_code == 404
```

- [ ] **Step 2: Run to confirm the enqueue test fails**

```bash
python -m pytest tests/gateway/test_workflows.py::test_create_workflow_run_returns_201_and_enqueues_job -v
```

Expected: test fails — `get_arq_pool` does not exist in the router yet.

- [ ] **Step 3: Add keywords to WorkflowRunCreate**

Edit `shared/schemas/workflow.py` — replace the entire file:

```python
import uuid
from datetime import datetime
from typing import Optional, Any
from shared.schemas.base import BaseSchema


class WorkflowRunCreate(BaseSchema):
    graph_name: str
    status: str = "pending"
    keywords: list[str] = []


class WorkflowRunRead(BaseSchema):
    id: uuid.UUID
    graph_name: str
    status: str
    checkpoint_data: Optional[dict[str, Any]]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    created_at: datetime


class AgentLogRead(BaseSchema):
    id: uuid.UUID
    workflow_run_id: Optional[uuid.UUID]
    agent_name: str
    score: Optional[float]
    duration_ms: Optional[int]
    error: Optional[str]
    created_at: datetime
```

- [ ] **Step 4: Add get_arq_pool to dependencies.py**

Edit `services/gateway/dependencies.py` — replace the entire file:

```python
from typing import AsyncGenerator, Optional
from fastapi import Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from arq import create_pool
from arq.connections import RedisSettings
from shared.db.session import AsyncSessionLocal
from services.gateway.config import get_settings

_arq_pool = None


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session


async def get_arq_pool():
    global _arq_pool
    if _arq_pool is None:
        settings = get_settings()
        _arq_pool = await create_pool(RedisSettings.from_dsn(settings.redis_url))
    return _arq_pool


async def require_api_key(x_api_key: Optional[str] = Header(default=None)) -> str:
    if x_api_key is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing X-API-Key header")
    settings = get_settings()
    if x_api_key != settings.api_key:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid API key")
    return x_api_key
```

- [ ] **Step 5: Update workflows router to enqueue**

Edit `services/gateway/routers/workflows.py` — replace the entire file:

```python
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from shared.db.models import WorkflowRun
from shared.schemas.workflow import WorkflowRunCreate, WorkflowRunRead
from services.gateway.dependencies import get_db, require_api_key, get_arq_pool

router = APIRouter(prefix="/workflows", tags=["workflows"])


async def select_runs(db: AsyncSession) -> list[WorkflowRun]:
    result = await db.execute(select(WorkflowRun).order_by(WorkflowRun.created_at.desc()))
    return list(result.scalars().all())


async def get_run_by_id(db: AsyncSession, run_id: uuid.UUID) -> Optional[WorkflowRun]:
    result = await db.execute(select(WorkflowRun).where(WorkflowRun.id == run_id))
    return result.scalar_one_or_none()


async def insert_run(db: AsyncSession, data: WorkflowRunCreate) -> WorkflowRun:
    run = WorkflowRun(**data.model_dump(exclude={"keywords"}))
    db.add(run)
    await db.commit()
    await db.refresh(run)
    return run


@router.get("", response_model=list[WorkflowRunRead], dependencies=[Depends(require_api_key)])
async def list_workflow_runs(db: AsyncSession = Depends(get_db)):
    return await select_runs(db)


@router.post("", response_model=WorkflowRunRead, status_code=status.HTTP_201_CREATED,
             dependencies=[Depends(require_api_key)])
async def create_workflow_run(
    payload: WorkflowRunCreate,
    db: AsyncSession = Depends(get_db),
    arq_pool=Depends(get_arq_pool),
):
    run = await insert_run(db, payload)
    await arq_pool.enqueue_job("run_content_pipeline", str(run.id), payload.keywords)
    return run


@router.get("/{run_id}", response_model=WorkflowRunRead, dependencies=[Depends(require_api_key)])
async def get_workflow_run(run_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    run = await get_run_by_id(db, run_id)
    if not run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workflow run not found")
    return run
```

- [ ] **Step 6: Run the gateway workflow tests**

```bash
python -m pytest tests/gateway/test_workflows.py -v
```

Expected: `3 passed`

- [ ] **Step 7: Run the full test suite**

```bash
python -m pytest tests/ --ignore=tests/shared/test_db_models.py -v
```

Expected: all pass (44 existing + 5 worker = 49 total)

- [ ] **Step 8: Commit and push**

```bash
git add shared/schemas/workflow.py services/gateway/dependencies.py services/gateway/routers/workflows.py tests/gateway/test_workflows.py docs/
git commit -m "feat: enqueue ARQ job on workflow create, wire get_arq_pool dependency"
git push
```

---

## Self-Review

### Spec Coverage

| Requirement | Task |
|-------------|------|
| Install ARQ | Task 1 |
| Job function `run_content_pipeline` | Task 1 |
| `WorkerSettings` with `on_startup` DB factory | Task 2 |
| `WorkerSettings.functions` declares job | Task 2 |
| Redis connection via `redis_url` config | Task 2 |
| `keywords` added to `WorkflowRunCreate` | Task 3 |
| `get_arq_pool()` FastAPI dependency | Task 3 |
| `insert_run` excludes `keywords` from ORM | Task 3 |
| POST /workflows enqueues job after insert | Task 3 |
| Gateway test verifies enqueue call | Task 3 |

### Placeholder Scan

No TBD, TODO, or vague steps present. All test code has concrete assertions. All implementation code is complete.

### Type Consistency

- `run_content_pipeline(ctx, workflow_run_id_str: str, keywords: list[str])` — defined in Task 1, referenced by name string `"run_content_pipeline"` in `WorkerSettings.functions` (Task 2) and `arq_pool.enqueue_job("run_content_pipeline", ...)` (Task 3). ✓
- `get_arq_pool()` — defined in `dependencies.py` Task 3, imported in `routers/workflows.py` Task 3, patched as `services.gateway.routers.workflows.get_arq_pool` in test Task 3. ✓
- `insert_run(db, data)` — signature unchanged from Phase 2; only the body changes to add `exclude={"keywords"}`. ✓
- `WorkflowRunCreate.keywords: list[str] = []` — added in Task 3, forwarded as `payload.keywords` in router Task 3, passed as arg `keywords` in job Task 1. ✓
- `ctx["db_session_factory"]` — set in `on_startup` Task 2 to `AsyncSessionLocal`, consumed in `jobs.py` Task 1 as `async with ctx["db_session_factory"]() as db`. ✓
