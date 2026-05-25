from pathlib import Path
from typing import Any
import yaml


class PromptLoader:
    """Load and render YAML prompt templates with variable interpolation."""

    def __init__(self, prompts_dir: Path | str) -> None:
        self._dir = Path(prompts_dir)

    def load(self, name: str, **variables: Any) -> str:
        """Load prompt by name and render with variables. Returns user prompt string."""
        path = self._dir / f"{name}.yaml"
        if not path.exists():
            raise FileNotFoundError(f"Prompt not found: {path}")

        with path.open() as f:
            data = yaml.safe_load(f)

        user_template: str = data.get("user", "")
        try:
            return user_template.format(**variables)
        except KeyError as e:
            raise KeyError(f"Missing variable {e} for prompt '{name}'") from e

    def load_messages(self, name: str, **variables: Any) -> list[dict[str, str]]:
        """Load prompt as OpenAI-style messages list."""
        path = self._dir / f"{name}.yaml"
        if not path.exists():
            raise FileNotFoundError(f"Prompt not found: {path}")

        with path.open() as f:
            data = yaml.safe_load(f)

        messages = []
        if system := data.get("system", ""):
            messages.append({"role": "system", "content": system.format(**variables)})
        if user := data.get("user", ""):
            messages.append({"role": "user", "content": user.format(**variables)})
        return messages
