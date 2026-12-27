"""Collect installed distribution license files for packaged binary notices."""
from importlib.metadata import distributions
from pathlib import Path
import sys

destination = Path(sys.argv[1])
destination.mkdir(parents=True, exist_ok=True)
for dist in sorted(distributions(), key=lambda d: d.metadata["Name"].lower()):
    name = dist.metadata["Name"]
    folder = destination / (name + "-" + dist.version)
    for file in dist.files or ():
        parts = file.parts
        if not any(part.endswith(".dist-info") for part in parts):
            continue
        if not (file.name.lower().startswith(("license", "licence", "copying", "notice"))
                or "licenses" in parts):
            continue
        source = Path(dist.locate_file(file))
        if source.is_file():
            folder.mkdir(exist_ok=True)
            (folder / file.name).write_bytes(source.read_bytes())
