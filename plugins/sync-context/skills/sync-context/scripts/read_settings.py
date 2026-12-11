"""Print a bounded, read-only inventory of direct Codex TOML settings."""

import argparse
import errno
import json
import os
import re
import stat
import sys
from contextlib import ExitStack, contextmanager
from pathlib import Path

if sys.version_info < (3, 11) or os.name != "posix":
    print("Requires Python 3.11+ on POSIX.", file=sys.stderr)
    sys.exit(2)

import tomllib

MAX_BYTES = 256 * 1024
MAX_AGENTS = 128
MODEL = re.compile(
    r"(?:gpt-[0-9]{1,2}(?:\.[0-9]{1,2})?o?|o[1-9])"
    r"(?:-(?:astra|codex|mini|nano|max|pro|spark)){0,2}"
)
EFFORTS = ("none", "minimal", "low", "medium", "high", "xhigh", "max")
ROLE = re.compile(r"(?!sk-|gh[pousr]_)[a-z][a-z0-9_-]{0,47}")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "Invalid arguments. See --help.\n")


def error_status(exc):
    if exc.errno == errno.ENOENT:
        return "missing"
    if exc.errno in (errno.ELOOP, errno.ENOTDIR, errno.ENXIO):
        return "unsafe"
    return "unreadable"


@contextmanager
def directory(path, parent=None):
    # Anchor every component at its open parent, including the supplied root.
    if (parent is None and not path.is_absolute()) or ".." in path.parts:
        raise OSError(errno.ENOTDIR, "unsafe")
    with ExitStack() as stack:
        for part in path.parts:
            parent = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                             dir_fd=parent)
            stack.callback(os.close, parent)
        yield parent


def inspect_file(parent, filename, layer, agent=False):
    row = {"layer": layer, "role": "?" if agent else None, "status": "unsafe"}
    try:
        info = os.stat(filename, dir_fd=parent, follow_symlinks=False)
        if not stat.S_ISREG(info.st_mode):
            return row
        flags = os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW
        with os.fdopen(os.open(filename, flags, dir_fd=parent), "rb") as stream:
            actual = os.fstat(stream.fileno())
            if not stat.S_ISREG(actual.st_mode) or not os.path.samestat(info, actual):
                return row
            data = stream.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            return dict(row, status="too_large")
        settings = tomllib.loads(data.decode("utf-8"))
    except OSError as exc:
        return dict(row, status=error_status(exc))
    except (ValueError, RecursionError, OverflowError):
        return dict(row, status="invalid")

    partial = any(key in settings for key in ("profile", "profiles", "config_file"))
    agents = settings.get("agents", {})
    if not isinstance(agents, dict) or any(isinstance(v, dict) for v in agents.values()):
        partial = True
    if agent:
        name = settings.get("name", filename[:-5])
        if isinstance(name, str) and ROLE.fullmatch(name):
            row["role"] = name
        else:
            partial = True
    if "model" in settings:
        model = settings["model"]
        if isinstance(model, str) and MODEL.fullmatch(model):
            row["model"] = model
        else:
            partial = True
    if "model_reasoning_effort" in settings:
        effort = settings["model_reasoning_effort"]
        if effort in EFFORTS:
            row["model_reasoning_effort"] = effort
        else:
            partial = True
    return dict(row, status="partial" if partial else "ok")


def inspect_layer(path, layer):
    summary = {"layer": layer, "role": None}
    try:
        with directory(path) as root:
            yield inspect_file(root, "config.toml", layer)
            summary["role"] = "*"
            with directory(Path("agents"), root) as agents:
                names = []
                with os.scandir(agents) as entries:
                    for i, entry in enumerate(entries):
                        if i >= 1024 or len(names) >= MAX_AGENTS:
                            yield dict(summary, status="truncated")
                            break
                        if entry.name.endswith(".toml"):
                            names.append(entry.name)
                for name in sorted(names):
                    yield inspect_file(agents, name, layer, agent=True)
    except OSError as exc:
        yield dict(summary, status=error_status(exc))


def main():
    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--trusted-project", action="append", default=[], type=Path,
                        metavar="ROOT", help="physical absolute path, repeatable")
    args = parser.parse_args()
    home = os.getenv("CODEX_HOME") or os.path.expanduser("~/.codex")
    rows = list(inspect_layer(Path(home), "global"))
    for i, root in enumerate(args.trusted_project, 1):
        rows.extend(inspect_layer(root / ".codex", f"project:{i}"))
    print(json.dumps(rows, ensure_ascii=True))


if __name__ == "__main__":
    main()
