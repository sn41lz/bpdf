"""Times bpdf against Python PDF extractors, each as a fresh process, as a script or an agent would run it.

    blood build --release
    uv run --no-project --with pypdf --with pdfplumber python bench/bench.py [file.pdf ...]
"""
import os
import statistics
import subprocess
import sys
import time

BPDF = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bpdf")
FILES = sys.argv[1:] or ["/usr/share/doc/bash/bash.pdf", "/usr/share/doc/bash/bashref.pdf"]
PYPDF = "import sys, pypdf\nfor p in pypdf.PdfReader(sys.argv[1]).pages: sys.stdout.write(p.extract_text())"
PLUMBER = "import sys, pdfplumber\nfor p in pdfplumber.open(sys.argv[1]).pages: sys.stdout.write(p.extract_text())"


def median_ms(cmd, runs):
    times = []
    for i in range(runs + 1):
        start = time.perf_counter()
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        if i:  # The first run only warms the file cache.
            times.append((time.perf_counter() - start) * 1000)
    return statistics.median(times)


def row(name, ms, base):
    print(f"  {name:<24}{ms:>10.1f} ms{ms / base:>9.1f}x")


print(f"binary: {os.path.getsize(BPDF):,} bytes; python {sys.version.split()[0]}")
print(f"process startup: bpdf {median_ms([BPDF, '--version'], 50):.1f} ms, "
      f"python {median_ms([sys.executable, '-c', ''], 30):.1f} ms, "
      f"python + import pypdf {median_ms([sys.executable, '-c', 'import pypdf'], 10):.1f} ms")
for f in FILES:
    print(f"{f} ({os.path.getsize(f):,} bytes)")
    base = median_ms([BPDF, "md", f], 50)
    row("bpdf md", base, base)
    row("bpdf text", median_ms([BPDF, "text", f], 50), base)
    row("bpdf search", median_ms([BPDF, "search", f, "shell"], 50), base)
    row("bpdf info", median_ms([BPDF, "info", f], 50), base)
    row("pypdf", median_ms([sys.executable, "-c", PYPDF, f], 5), base)
    row("pdfplumber", median_ms([sys.executable, "-c", PLUMBER, f], 3), base)
