"""Controllo minimo della logica pura di obsidian_sync. Lancio: python3 scripts/test_obsidian_sync.py"""
from obsidian_sync import areas, note_title

assert note_title("KB: `uv` risolve `torch` come build CUDA") == "uv risolve torch come build CUDA"
assert note_title("KB: README di `core`/`pipeline`: c?") == "README di core pipeline c"
assert areas(["specs/010-x/tasks.md", "core/src/a.py", "core/b.py", "README.md"]) == ["README.md", "core", "specs/010-x"]
print("ok")
