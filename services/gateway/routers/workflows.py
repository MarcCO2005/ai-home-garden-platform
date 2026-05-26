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
