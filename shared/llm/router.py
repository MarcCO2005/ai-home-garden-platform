from enum import StrEnum


class TaskType(StrEnum):
    WRITING = "writing"
    PLANNING = "planning"
    SCORING = "scoring"
    VALIDATION = "validation"
    CLASSIFICATION = "classification"
    RESEARCH = "research"
    IMPROVEMENT = "improvement"


_TASK_MODEL_MAP: dict[TaskType, str] = {
    TaskType.WRITING: "gpt-4o",
    TaskType.PLANNING: "claude-sonnet-4-6",
    TaskType.SCORING: "claude-opus-4-7",
    TaskType.VALIDATION: "gpt-4o",
    TaskType.CLASSIFICATION: "gpt-4o-mini",
    TaskType.RESEARCH: "gpt-4o",
    TaskType.IMPROVEMENT: "claude-opus-4-7",
}


class ModelRouter:
    def get_model(self, task: TaskType) -> str:
        return _TASK_MODEL_MAP[task]
