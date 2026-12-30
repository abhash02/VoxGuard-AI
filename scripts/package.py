"""Allow-list only project sources and aggregate experimental evidence."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / "VoxGuard-AI-source.zip"
ROOT_FILES = [
    ".env.example",
    ".gitignore",
    "README.md",
    "PROJECT_STATUS.md",
    "pyproject.toml",
    "setup.bat",
    "start.bat",
    "stop.bat",
    "datasets/README.md",
    "frontend/package.json",
    "frontend/package-lock.json",
    "frontend/index.html",
    "frontend/playwright.config.ts",
    "frontend/vite.config.ts",
    "frontend/tsconfig.json",
    "backend/requirements.txt",
    "backend/requirements-lock-win.txt",
]
FOLDERS = [
    "backend/app",
    "backend/tests",
    "tests",
    "frontend/src",
    "frontend/e2e",
    "frontend/public",
    "docs",
    "ml/configs",
    "notebooks",
    "scripts",
]


def main():
    files = [BASE / name for name in ROOT_FILES]
    files.extend((BASE / "ml").glob("*.py"))
    for folder in FOLDERS:
        files.extend(
            path
            for path in (BASE / folder).rglob("*")
            if path.suffix in {".md", ".py", ".json", ".tsx", ".ts", ".css", ".svg", ".ipynb", ".png", ".csv"}
            and path.parent != BASE / "docs/evidence"
        )
    reports = ["pilot", "pilot-mp3", "pilot-noise15", "hindi", "asv-checkpoint"]
    reports.extend(
        "asv-sample-" + part + "-" + model
        for part in ("test", "external")
        for model in ("cnn", "logistic", "svm", "forest", "ensemble")
    )
    files.extend(
        BASE / "reports" / name / "metrics.json"
        for name in reports
        if (BASE / "reports" / name / "metrics.json").exists()
    )
    with ZipFile(OUT, "w", compression=ZIP_DEFLATED) as z:
        for file in files:
            if file.is_symlink() or not file.resolve().is_relative_to(BASE):
                raise ValueError("Unexpected link")
            z.write(file, "VoxGuard-AI/" + file.relative_to(BASE).as_posix())
        for name in [
            "selection.json",
            "test_comparison.csv",
            "external_comparison.csv",
            "cnn.csv",
            "importance.csv",
        ]:
            source = BASE / "reports/asv-sample" / name
            if not source.is_file():
                source = BASE / "docs/evidence" / name
            if source.is_file():
                z.write(source, "VoxGuard-AI/docs/evidence/" + name)
    with ZipFile(OUT) as z:
        assert z.testzip() is None
        assert len(z.namelist()) == len(set(z.namelist()))
        print(OUT, len(z.namelist()), "files,", OUT.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
