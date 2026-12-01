#!/usr/bin/env python3
"""Sincronizza il progetto nel vault Obsidian (20 Progetti/Second Brain).

Lanciato dal git hook post-commit (scripts/git-hooks/post-commit). Fa tre cose:
- aggiunge il commit appena fatto a "Diario Second Brain" (--backfill: tutta la history)
- copia docs/knowledge-base/*.md nella cartella "Knowledge base" del vault e ne aggiorna l'indice
- rigenera la tabella delle feature spec-kit (specs/*) con l'avanzamento dei task

Solo stdlib. Se il vault non esiste (es. sul nodo ZimaBlade) esce senza fare nulla.
Percorso del vault sovrascrivibile con la variabile d'ambiente OBSIDIAN_VAULT.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
VAULT = Path(os.environ.get("OBSIDIAN_VAULT", "/mnt/c/Users/Christian/Documents/Obsidian Vault"))
PROJ = VAULT / "20 Progetti" / "Second Brain"
KB_DIR = PROJ / "Knowledge base"  # interamente gestita da questo script
START, END = "<!-- auto:start -->", "<!-- auto:end -->"


def git(*args):
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True, check=True).stdout


def write_if_changed(path, text):
    if not path.exists() or path.read_text(encoding="utf-8") != text:
        path.write_text(text, encoding="utf-8")


def replace_block(path, body):
    """Sostituisce il contenuto tra i marker auto:start/auto:end di una nota."""
    text = path.read_text(encoding="utf-8")
    pre, rest = text.split(START, 1)
    _, post = rest.split(END, 1)
    write_if_changed(path, f"{pre}{START}\n{body.strip()}\n{END}{post}")


def note_title(h1):
    """Titolo H1 -> nome di nota valido (niente caratteri vietati dalle convenzioni del vault)."""
    t = re.sub(r"^KB:\s*", "", h1)
    t = re.sub(r"[/\\]", " ", t)
    return re.sub(r" +", " ", re.sub(r'[`:?*"<>|#^\[\]]', "", t)).strip()


def areas(files):
    """Cartelle toccate da un commit: 'specs/NNN-x' per le feature, primo livello per il resto."""
    out = set()
    for f in files:
        parts = f.split("/")
        out.add("/".join(parts[:2]) if parts[0] == "specs" and len(parts) > 2 else parts[0])
    return sorted(out)


def sync_kb():
    src = sorted(p for p in (REPO / "docs" / "knowledge-base").glob("*.md") if p.name != "README.md")
    titles = {}
    for p in src:
        h1 = next((l[2:] for l in p.read_text(encoding="utf-8").splitlines() if l.startswith("# ")), p.stem)
        titles[p.name] = note_title(h1)

    readme = (REPO / "docs" / "knowledge-base" / "README.md").read_text(encoding="utf-8")
    summary = dict(re.findall(r"\|\s*\[`?([\w.-]+\.md)`?\]\([^)]*\)\s*\|\s*(.+?)\s*\|", readme))

    for p in src:
        rel = p.relative_to(REPO).as_posix()
        dates = git("log", "--format=%ad", "--date=short", "--", rel).split() or [git("log", "-1", "--format=%ad", "--date=short").strip()]
        body = p.read_text(encoding="utf-8")
        # link markdown tra file della KB -> wikilink
        body = re.sub(r"\[[^\]]*\]\(([\w.-]+\.md)\)",
                      lambda m: f"[[{titles[m.group(1)]}]]" if m.group(1) in titles else m.group(0), body)
        front = (f"---\ntags: [second-brain, troubleshooting, kb]\naliases: [{p.stem}]\n"
                 f"created: {dates[-1]}\nupdated: {dates[0]}\nstatus: attivo\n"
                 f'up: "[[Knowledge base Second Brain]]"\nsource: {rel}\n---\n'
                 f"> [!note] Copia automatica di `{rel}` — modificare l'originale nel repo, non questa nota.\n\n")
        write_if_changed(KB_DIR / f"{titles[p.name]}.md", front + body)

    for old in KB_DIR.glob("*.md"):  # KB rinominate o rimosse nel repo
        if old.stem not in titles.values():
            old.unlink()

    lines = [f"- [[{titles[p.name]}]]" + (f": {summary[p.name]}" if p.name in summary else "") for p in src]
    replace_block(PROJ / "Knowledge base Second Brain.md", "\n".join(lines) or "_Nessun caso ancora._")


def sync_features():
    rows = ["| # | Feature | Cartella | Task fatti |", "| --- | --- | --- | --- |"]
    for d in sorted(p for p in (REPO / "specs").iterdir() if p.is_dir()):
        spec = d / "spec.md"
        h1 = next((l for l in spec.read_text(encoding="utf-8").splitlines() if l.startswith("# ")), d.name) if spec.exists() else d.name
        name = re.sub(r"^#\s*(Feature Specification:\s*)?", "", h1)
        tasks = (d / "tasks.md").read_text(encoding="utf-8") if (d / "tasks.md").exists() else ""
        done, todo = len(re.findall(r"^- \[[xX]\]", tasks, re.M)), len(re.findall(r"^- \[ \]", tasks, re.M))
        rows.append(f"| {d.name[:3]} | {name} | `specs/{d.name}` | {done}/{done + todo} |")
    replace_block(PROJ / "Feature Second Brain.md", "\n".join(rows))


def log_commits(hashes):
    diary = PROJ / "Diario Second Brain.md"
    text = diary.read_text(encoding="utf-8")
    entries = []
    for h in hashes:  # dal più vecchio al più nuovo
        short = h[:7]
        if f"`{short}`" in text:
            continue  # già registrato
        day, subject = git("show", "-s", "--format=%ad%n%s", "--date=short", h).split("\n", 1)
        body = git("show", "-s", "--format=%b", h)
        body = "\n".join(l for l in body.splitlines() if not l.lower().startswith("co-authored-by")).strip()
        files = git("show", "--name-only", "--format=", h).split()
        entry = f"### {day} · `{short}` {subject.strip()}\n\n"
        if body:
            entry += body + "\n\n"
        entry += f"**Aree toccate:** {', '.join(f'`{a}`' for a in areas(files)) or '—'}\n"
        entries.append(entry)
    if entries:  # il più recente in alto
        pre, rest = text.split(START, 1)
        diary.write_text(f"{pre}{START}\n" + "\n".join(reversed(entries)) + "\n" + rest.lstrip("\n"), encoding="utf-8")
    # ponytail: un amend o un rebase creano hash nuovi -> voce doppia nel diario, da ripulire a mano se capita


def main():
    if not VAULT.is_dir():
        return
    KB_DIR.mkdir(parents=True, exist_ok=True)
    sync_kb()
    sync_features()
    log_commits(git("rev-list", "--reverse", "HEAD").split() if "--backfill" in sys.argv
                else [git("rev-parse", "HEAD").strip()])


if __name__ == "__main__":
    main()
