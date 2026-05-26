"""Path resolution, configuration loading, and general utilities.

All path resolution is relative to the project root, detected automatically
so scripts work from any working directory.
"""

import os
from pathlib import Path
from typing import Optional


def get_project_root() -> Path:
    """Walk up from this file to find the project root (where top-level pyproject.toml lives)."""
    current = Path(__file__).resolve()
    for parent in current.parents:
        if (parent / "pyproject.toml").exists() and (parent.name == "shared" or parent.name == "fixed-income-study"):
            if parent.name == "shared":
                # shared/ is not the root; go one more level up
                continue
            return parent
    # Fallback: shared/src/fixed_income_shared -> shared/ -> fixed-income-study/
    return current.parents[3]


def get_data_dir(subdir: str = "") -> Path:
    """Return shared/data/[subdir] path, creating it if needed."""
    p = get_project_root() / "shared" / "data" / subdir
    p.mkdir(parents=True, exist_ok=True)
    return p


def get_results_dir(subdir: str = "") -> Path:
    """Return shared/results/[subdir] path, creating it if needed."""
    p = get_project_root() / "shared" / "results" / subdir
    p.mkdir(parents=True, exist_ok=True)
    return p


def load_config(config_path: Optional[Path] = None) -> dict:
    """Load YAML config; fall back to environment variables."""
    import yaml
    if config_path and config_path.exists():
        with open(config_path) as f:
            return yaml.safe_load(f) or {}
    # Environment variable fallback: only simple string keys
    config = {}
    for key, value in os.environ.items():
        if key.startswith("FI_"):
            config[key[3:].lower()] = value
    return config
