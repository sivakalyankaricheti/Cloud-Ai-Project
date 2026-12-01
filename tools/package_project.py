"""Create a clean project archive without generated layout-review files."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT.parent / "event-driven-ml-pipeline-complete.zip"
EXCLUDED_DIRS = {
    ".build",
    ".git",
    ".pytest_cache",
    ".ruff_cache",
    "__pycache__",
    ".venv",
    "report_render",
    "report_render_deliverable",
    "report_render_final",
    "report_render_metrics",
    "report_render_sentiment",
    "report_render_verified",
}


def main() -> None:
    with ZipFile(OUT, "w", compression=ZIP_DEFLATED, compresslevel=8) as archive:
        for path in ROOT.rglob("*"):
            if not path.is_file():
                continue
            relative = path.relative_to(ROOT)
            if any(part in EXCLUDED_DIRS for part in relative.parts):
                continue
            if path.suffix == ".png" and not relative.is_relative_to(Path("docs") / "screenshots"):
                continue
            if path.suffix == ".log":
                continue
            archive.write(path, Path(ROOT.name) / relative)
    print(f"Created {OUT}")


if __name__ == "__main__":
    main()
