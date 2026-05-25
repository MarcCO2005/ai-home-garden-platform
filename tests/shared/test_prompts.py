import pytest
from pathlib import Path
from shared.prompts.loader import PromptLoader


FIXTURES_DIR = Path(__file__).parent.parent / "fixtures" / "prompts"


def test_load_prompt_renders_variables():
    loader = PromptLoader(prompts_dir=FIXTURES_DIR)
    result = loader.load("test_prompt", keyword="tomato varieties", tone="informative")
    assert "tomato varieties" in result
    assert "informative" in result


def test_load_prompt_raises_for_missing_file():
    loader = PromptLoader(prompts_dir=FIXTURES_DIR)
    with pytest.raises(FileNotFoundError):
        loader.load("nonexistent_prompt")


def test_load_prompt_raises_for_missing_variable():
    loader = PromptLoader(prompts_dir=FIXTURES_DIR)
    with pytest.raises(KeyError):
        loader.load("test_prompt")  # missing required vars
