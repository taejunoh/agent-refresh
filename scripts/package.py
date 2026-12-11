"""Build the desktop plugin ZIP from an explicit list of public files."""

from pathlib import Path
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/agent-refresh"
OUTPUT = ROOT / "dist/agent-refresh.zip"
FILES = (
    "plugin.json",
    "assets/icon.png",
    "skills/agent-refresh/SKILL.md",
    "skills/agent-refresh/agents/openai.yaml",
    "skills/agent-refresh/scripts/read_settings.py",
)


def build(plugin: Path = PLUGIN, output: Path = OUTPUT) -> None:
    contents = {}
    for name in FILES:
        path = plugin / name
        if path.resolve(strict=True) != path.absolute():
            raise ValueError(f"Refusing to package a symbolic link: {name}")
        contents[name] = path.read_bytes()

    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "w") as archive:
        for name, data in contents.items():
            entry = ZipInfo(name)  # Fixed timestamp and uncompressed bytes.
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data)


if __name__ == "__main__":
    build()
    print(OUTPUT)
