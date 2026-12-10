"""Build report/build/report.pdf from the sections listed in report/structure.md."""
import subprocess
import textwrap
from pathlib import Path

REPORT = Path(__file__).resolve().parents[1] / "report"
BUILD = REPORT / "build"

_, front, body = (REPORT / "structure.md").read_text().split("---\n", 2)
files = [REPORT / line[2:].strip() for line in body.splitlines() if line.startswith("- sections/")]
abstract, parts = "", []
for f in files:
    text = f.read_text()
    if f.name == "abstract.md":  # goes into the metadata
        abstract = "\n".join(l for l in text.splitlines() if not l.startswith("#")).strip()
    else:
        parts.append(text)

meta = front.rstrip("\n") + "\nabstract: |\n" + textwrap.indent(abstract, "  ")
joined = f"---\n{meta}\n---\n\n" + "\n\n".join(parts)

BUILD.mkdir(exist_ok=True)
# start clean: a build that was interrupted leaves half-written helper files that break the next one
for ext in ("aux", "out", "fls", "fdb_latexmk"):
    (BUILD / f"report.{ext}").unlink(missing_ok=True)
subprocess.run(["pandoc", "-s", "-N", "-f", "markdown", "-t", "latex",
                "--template", str(REPORT / "template.latex"),
                "--lua-filter", str(REPORT / "filters" / "tables.lua"),
                "-V", f"graphicspath={REPORT}/", "-o", str(BUILD / "report.tex")],
               input=joined, text=True, check=True)
subprocess.run(["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", "-quiet",
                f"-outdir={BUILD}", str(BUILD / "report.tex")], check=True)
print(f"wrote {BUILD / 'report.pdf'}")
