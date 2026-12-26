import os

EXTS = {".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".json", ".sql", ".css", ".html", ".md"}
NAMES = {"Dockerfile", ".env.example"}
IGNORE_DIRS = {"node_modules", ".git", "dist", "build", ".next", "coverage"}
OUTPUT_FILE = "full_codebase.txt"

files = []
for root, dirs, filenames in os.walk("."):
    dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]
    for f in sorted(filenames):
        if f == OUTPUT_FILE:
            continue
        if os.path.splitext(f)[1] in EXTS or f in NAMES:
            files.append(os.path.join(root, f))

with open(OUTPUT_FILE, "w", encoding="utf-8") as out:
    out.write("=== PROJECT TREE ===\n" + "\n".join(files) + "\n\n")
    for p in files:
        out.write(f"\n{'=' * 80}\nFILE: {p}\n{'=' * 80}\n")
        try:
            with open(p, "r", encoding="utf-8", errors="ignore") as src:
                out.write(src.read() + "\n")
        except Exception as e:
            out.write(f"[READ ERROR: {e}]\n")

size_kb = os.path.getsize(OUTPUT_FILE) / 1024
print(f"Done! Bundled {len(files)} files into {OUTPUT_FILE} ({size_kb:.1f} KB)")
