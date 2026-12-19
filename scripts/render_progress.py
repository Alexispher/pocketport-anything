"""Render the README milestone panel from the versioned checklist."""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
START = "<!-- BEGIN DEVELOPMENT PROGRESS -->"
END = "<!-- END DEVELOPMENT PROGRESS -->"


def render(source):
    tracks = []
    for line in source.splitlines():
        if line.startswith("## "):
            tracks.append([line[3:], 0, 0])
        elif re.match(r"^- \[[ x]\] ", line):
            if not tracks:
                raise ValueError("Milestone outside a track")
            tracks[-1][2] += 1
            tracks[-1][1] += line.startswith("- [x]")
    if not tracks or any(total == 0 for _, _, total in tracks):
        raise ValueError("Every track must contain milestones")
    total_done=sum(done for _,done,_ in tracks)
    total_items=sum(total for _,_,total in tracks)
    average=(100*total_done+total_items//2)//total_items
    lines = [
        START,
        "## Engineering Readiness",
        "",
        f"**{average}% engineering readiness** · {total_done}/{total_items} tracked milestones.",
        "",
        "| Engineering track | Progress | Milestones |",
        "| :--- | :--- | ---: |",
    ]
    anchors = set()
    for title, done, total in tracks:
        anchor = re.sub(r"[^a-z0-9 -]", "", title.lower()).replace(" ", "-")
        if anchor in anchors:
            raise ValueError("Duplicate milestone anchor")
        anchors.add(anchor)
        percent = (100 * done + total // 2) // total
        filled = (10 * done + total // 2) // total
        bar = "█" * filled + "░" * (10 - filled)
        lines.append(
            f"| [{title}](docs/DEVELOPMENT_PROGRESS.md#{anchor}) | "
            f"`{bar}` **{percent}%** | {done}/{total} |"
        )
    lines += [
        "",
        "[Milestone breakdown and evidence](docs/DEVELOPMENT_PROGRESS.md).",
        END,
    ]
    return "\n".join(lines)


def main():
    source = (ROOT / "docs/DEVELOPMENT_PROGRESS.md").read_text(encoding="utf-8")
    path = ROOT / "README.md"
    original = path.read_text(encoding="utf-8")
    if original.count(START) != 1 or original.count(END) != 1:
        raise ValueError("Expected exactly one README progress block")
    start = original.index(START)
    end = original.index(END, start) + len(END)
    updated = original[:start] + render(source) + original[end:]
    if sys.argv[1:] == ["--check"]:
        if updated != original:
            print("Progress panel is out of date. Run python scripts/render_progress.py.")
            return 1
        print("Progress panel matches milestone checklist.")
        return 0
    if sys.argv[1:]:
        raise SystemExit("Usage: render_progress.py [--check]")
    path.write_text(updated, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
