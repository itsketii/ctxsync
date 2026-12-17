#!/usr/bin/env python3
"""
ctxsync v0.1 - Move a project between AI assistants with minimal token cost.
ctxsync v0.1 - Passer un projet d'une IA a une autre avec un cout minimal en tokens.

Commands / Commandes:
    init      create the .ai/ folder            / cree le dossier .ai/
    sync      generate AGENTS.md, CLAUDE.md,    / genere les fichiers d'instructions
              GEMINI.md, copilot-instructions.md
    handoff   build a compact block to paste    / construit un bloc compact a coller
    wrapup    print the end-of-session prompt   / affiche le prompt de fin de session
    save      save an AI's answer as STATE.md   / enregistre la reponse d'une IA dans STATE.md

Optional dependency / Dependance optionnelle: pip install tiktoken
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

# ----------------------------------------------------------------------------
# Config
# ----------------------------------------------------------------------------

AI_DIR = ".ai"
CONFIG_FILE = "config.json"
HANDOFF_FILE = "handoff.md"
LANG = "both"  # en | fr | both

SKIP_DIRS = {
    ".git", ".ai", "node_modules", "__pycache__", "venv", ".venv", "env",
    "bin", "obj", "dist", "build", ".idea", ".vs", ".vscode", "migrations",
}

TARGETS = {
    "agents": ".ai/generated/AGENTS.md",
    "claude": ".ai/generated/CLAUDE.md",
    "gemini": ".ai/generated/GEMINI.md",
    "copilot": ".ai/generated/copilot-instructions.md",
}

TEMPLATES = {
    "PROJECT.md": """# Project / Projet
<!-- What the project is, the stack, the structure. Write it once, keep it short. -->
<!-- Ce qu'est le projet, la stack, la structure. A ecrire une fois, court. -->

## Goal / Objectif
...

## Stack
...

## Structure
...
""",
    "DECISIONS.md": """# Decisions / Decisions
<!-- Choices already made, so no AI re-debates them. One line each. -->
<!-- Choix deja faits, pour qu'aucune IA ne les remette en question. Une ligne chacun. -->

- ...
""",
    "STATE.md": """# State / Etat
<!-- Updated at the end of each session (see `ctxsync wrapup`). -->
<!-- Mis a jour a la fin de chaque session (voir `ctxsync wrapup`). -->

## Done / Fait
- ...

## In progress / En cours
- ...

## Next step / Prochaine etape
- ...

## Open questions / Questions ouvertes
- ...
""",
    "PROMPT.md": """# Prompt pour remplir le contexte du projet

Copie-colle le prompt ci-dessous dans une IA qui peut lire les fichiers du projet :

---
Analyse le projet ouvert pour m'aider à remplir ces trois fichiers :

1. `.ai/PROJECT.md` : objectif, technologies, structure et commandes de lancement/test documentées.
2. `.ai/DECISIONS.md` : décisions de conception explicitement confirmées par le code ou la documentation.
3. `.ai/STATE.md` : fonctionnalités déjà présentes, travaux en cours et prochaines étapes.

Ne modifie aucun fichier. Retourne le contenu Markdown complet de chaque fichier, séparément, prêt à copier-coller. N'invente aucune information : indique « à confirmer » si un fait n'est pas vérifiable. Ne déduis pas les tâches en cours uniquement à partir du code. N'inclus aucun secret, mot de passe ni contenu de fichier `.env`.
---
""",
}

HANDOFF_HEADER = (
    "You are joining an in-progress project. Read the context below, then continue "
    "from the 'Next step' in STATE. Do not redo choices listed in DECISIONS. "
    "Ask a question only if you are blocked.\n"
    "Tu rejoins un projet en cours. Lis le contexte ci-dessous puis continue a partir "
    "de la 'Prochaine etape' de STATE. Ne remets pas en cause les choix de DECISIONS. "
    "Ne pose une question que si tu es bloque.\n"
)

WRAPUP_EN = """Before we stop, summarize this session so another AI can continue the project.
Reply ONLY with an updated STATE.md in exactly this format, under 200 words:

# State
## Done
## In progress
## Next step
## Open questions

If we made new lasting decisions, add a final section "## New decisions" with one line per decision."""

WRAPUP_FR = """Avant de s'arreter, resume cette session pour qu'une autre IA puisse continuer le projet.
Reponds UNIQUEMENT avec un STATE.md mis a jour, exactement dans ce format, moins de 200 mots :

# Etat
## Fait
## En cours
## Prochaine etape
## Questions ouvertes

Si nous avons pris de nouvelles decisions durables, ajoute une derniere section "## Nouvelles decisions" avec une ligne par decision."""

# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------


def t(en, fr):
    """Bilingual message / Message bilingue."""
    if LANG == "en":
        return en
    if LANG == "fr":
        return fr
    return f"{en} / {fr}"


def info(en, fr):
    print(t(en, fr))


def fail(en, fr, code=1):
    print(t(en, fr), file=sys.stderr)
    sys.exit(code)


try:
    import tiktoken  # type: ignore

    _enc = tiktoken.get_encoding("cl100k_base")

    def count(s):
        return len(_enc.encode(s, disallowed_special=()))

    EXACT = True
except Exception:  # not installed, or encoding cannot be downloaded

    def count(s):
        return (len(s) + 3) // 4

    EXACT = False


def truncate(text, budget):
    """Cut text so that it fits in `budget` tokens."""
    if count(text) <= budget:
        return text
    lo, hi = 0, len(text)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if count(text[:mid]) <= budget:
            lo = mid
        else:
            hi = mid - 1
    return text[:lo].rstrip() + "\n[... truncated / tronque ...]"


def git(root, *args):
    try:
        r = subprocess.run(
            ["git", *args], cwd=root, capture_output=True,
            text=True, encoding="utf-8", errors="replace",
        )
    except FileNotFoundError:
        return None
    return r.stdout if r.returncode == 0 else None


def find_root():
    p = Path.cwd().resolve()
    for d in [p, *p.parents]:
        if (d / AI_DIR).is_dir():
            return d
    return None


def need_root():
    root = find_root()
    if root is None:
        fail("No .ai/ folder found. Run `ctxsync init` first.",
             "Aucun dossier .ai/ trouve. Lance d'abord `ctxsync init`.")
    return root


def load_cfg(root):
    p = root / AI_DIR / CONFIG_FILE
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    return {"last_handoff": None}


def save_cfg(root, cfg):
    (root / AI_DIR / CONFIG_FILE).write_text(
        json.dumps(cfg, indent=2), encoding="utf-8")


def read_ai(root, name):
    p = root / AI_DIR / name
    if not p.exists():
        return ""
    text = p.read_text(encoding="utf-8")
    # HTML comments are hints for the human, not context: do not spend tokens on them
    text = re.sub(r"<!--.*?-->\s*", "", text, flags=re.S)
    return text.strip()


def copy_to_clipboard(text):
    try:
        if sys.platform == "win32":
            subprocess.run(["clip"], input=text.encode("utf-16le"), check=True)
        elif sys.platform == "darwin":
            subprocess.run(["pbcopy"], input=text.encode("utf-8"), check=True)
        else:
            subprocess.run(["xclip", "-selection", "clipboard"],
                           input=text.encode("utf-8"), check=True)
        return True
    except Exception:
        return False


def file_tree(root, max_lines):
    out = git(root, "ls-files")
    if out is not None and out.strip():
        paths = sorted(out.splitlines())
    else:
        paths = []
        for p in sorted(root.rglob("*")):
            rel = p.relative_to(root)
            if any(part in SKIP_DIRS for part in rel.parts):
                continue
            if p.is_file():
                paths.append(rel.as_posix())
    paths = [p for p in paths if not any(part in SKIP_DIRS for part in Path(p).parts)]
    if len(paths) > max_lines:
        extra = len(paths) - max_lines
        paths = paths[:max_lines] + [f"... (+{extra} more / de plus)"]
    return "\n".join(paths)


def diff_since(root, since):
    if git(root, "rev-parse", "--git-dir") is None:
        return ""
    base = since or "HEAD"
    stat = git(root, "diff", base, "--stat", "--no-color") or ""
    body = git(root, "diff", base, "--unified=1", "--no-color") or ""
    if not body.strip():
        return ""
    return (stat.strip() + "\n\n" + body.strip()).strip()


# ----------------------------------------------------------------------------
# Commands
# ----------------------------------------------------------------------------


def cmd_init(args):
    root = Path.cwd().resolve()
    ai = root / AI_DIR
    ai.mkdir(exist_ok=True)
    for name, content in TEMPLATES.items():
        p = ai / name
        if p.exists():
            info(f"  kept {name}", f"  {name} conserve")
        else:
            p.write_text(content, encoding="utf-8")
            info(f"  created {name}", f"  {name} cree")
    if not (ai / CONFIG_FILE).exists():
        save_cfg(root, {"last_handoff": None})
    gitignore = root / ".gitignore"
    gitignore_content = gitignore.read_text(encoding="utf-8") if gitignore.exists() else ""
    if ".ai/" not in gitignore_content.splitlines():
        separator = "" if not gitignore_content or gitignore_content.endswith(("\n", "\r")) else "\n"
        gitignore.write_text(gitignore_content + separator + ".ai/\n", encoding="utf-8")
        info("Added .ai/ to .gitignore.", "Ajout de .ai/ dans .gitignore.")
    else:
        info(".ai/ is already in .gitignore.", ".ai/ est deja dans .gitignore.")
    info(f"Done. Edit the files in {AI_DIR}/ then run `ctxsync sync`.",
         f"Termine. Modifie les fichiers de {AI_DIR}/ puis lance `ctxsync sync`.")


def cmd_sync(args):
    root = need_root()
    chosen = args.only or list(TARGETS)
    parts = []
    for name, title in (("PROJECT.md", "Project"), ("DECISIONS.md", "Decisions"),
                        ("STATE.md", "State")):
        body = read_ai(root, name)
        if body:
            parts.append(body)
    if not parts:
        fail("The .ai/ files are empty.", "Les fichiers .ai/ sont vides.")
    header = (
        "<!-- Generated by ctxsync from .ai/ - do not edit here. "
        "Edit .ai/*.md then run `ctxsync sync`. -->\n"
        "<!-- Genere par ctxsync depuis .ai/ - ne pas modifier ici. "
        "Modifier .ai/*.md puis lancer `ctxsync sync`. -->\n\n"
    )
    content = header + "\n\n".join(parts) + "\n"
    for key in chosen:
        target = root / TARGETS[key]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        info(f"  wrote {TARGETS[key]}", f"  {TARGETS[key]} ecrit")
    info(f"Context size: ~{count(content)} tokens per file.",
         f"Taille du contexte : ~{count(content)} tokens par fichier.")


def cmd_handoff(args):
    root = need_root()
    cfg = load_cfg(root)

    files_block = []
    for f in args.files or []:
        p = (root / f) if not Path(f).is_absolute() else Path(f)
        if not p.is_file():
            info(f"  warning: {f} not found", f"  attention : {f} introuvable")
            continue
        try:
            txt = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            txt = p.read_text(encoding="latin-1")
        rel = p.resolve().relative_to(root).as_posix() if root in p.resolve().parents else str(p)
        files_block.append(f"### {rel}\n```\n{txt.rstrip()}\n```")

    sections = [
        ("PROJECT", read_ai(root, "PROJECT.md")),
        ("STATE", read_ai(root, "STATE.md")),
        ("DECISIONS", read_ai(root, "DECISIONS.md")),
        ("FILE TREE / ARBORESCENCE", file_tree(root, args.tree_lines)),
        ("FILES / FICHIERS", "\n\n".join(files_block)),
        ("CHANGES SINCE LAST HANDOFF / CHANGEMENTS", diff_since(
            root, args.since or cfg.get("last_handoff"))),
    ]

    out = [HANDOFF_HEADER]
    remaining = args.max - count(HANDOFF_HEADER)
    stats = []
    for title, body in sections:
        if not body:
            continue
        block = f"## {title}\n{body}\n"
        n = count(block)
        if n <= remaining:
            out.append(block)
            remaining -= n
            stats.append((title, n, "ok"))
        elif remaining > 60:
            cut = truncate(block, remaining)
            n2 = count(cut)
            out.append(cut + "\n")
            remaining = max(0, remaining - n2)
            stats.append((title, n2, "truncated / tronque"))
        else:
            stats.append((title, 0, "skipped / ignore"))

    text = "\n".join(out).strip() + "\n"
    (root / AI_DIR / HANDOFF_FILE).write_text(text, encoding="utf-8")

    for title, n, status in stats:
        print(f"  {title:<42} {n:>6} tokens  [{status}]")
    mark = "" if EXACT else " (estimate, install tiktoken for exact count / estimation, installe tiktoken)"
    info(f"Total: {count(text)} / {args.max} tokens{mark}",
         f"Total : {count(text)} / {args.max} tokens{mark}")
    info(f"Saved to {AI_DIR}/{HANDOFF_FILE}",
         f"Enregistre dans {AI_DIR}/{HANDOFF_FILE}")

    if args.copy:
        if copy_to_clipboard(text):
            info("Copied to clipboard.", "Copie dans le presse-papiers.")
        else:
            info("Could not copy, open the file instead.",
                 "Copie impossible, ouvre le fichier.")
    if args.print:
        print("\n" + text)

    if not args.no_mark:
        head = git(root, "rev-parse", "HEAD")
        if head:
            cfg["last_handoff"] = head.strip()
            save_cfg(root, cfg)


def cmd_wrapup(args):
    prompt = WRAPUP_FR if LANG == "fr" else WRAPUP_EN
    print(prompt)
    if args.copy:
        if copy_to_clipboard(prompt):
            info("\nCopied to clipboard.", "\nCopie dans le presse-papiers.")


def cmd_save(args):
    root = need_root()
    info("Paste the AI's STATE.md answer, then finish with Ctrl+Z + Enter (Windows) "
         "or Ctrl+D (Linux/macOS):",
         "Colle la reponse STATE.md de l'IA, puis termine par Ctrl+Z + Entree (Windows) "
         "ou Ctrl+D (Linux/macOS) :")
    data = sys.stdin.read().strip()
    if not data:
        fail("Nothing received.", "Rien recu.")
    p = root / AI_DIR / "STATE.md"
    if p.exists():
        (root / AI_DIR / "STATE.previous.md").write_text(
            p.read_text(encoding="utf-8"), encoding="utf-8")
    p.write_text(data + "\n", encoding="utf-8")
    info("STATE.md updated (old version kept as STATE.previous.md). "
         "If the AI listed new decisions, copy them into DECISIONS.md.",
         "STATE.md mis a jour (ancienne version dans STATE.previous.md). "
         "Si l'IA a liste de nouvelles decisions, copie-les dans DECISIONS.md.")
    info("Run `ctxsync sync` to refresh the generated files.",
         "Lance `ctxsync sync` pour mettre a jour les fichiers generes.")


# ----------------------------------------------------------------------------
# Entry point
# ----------------------------------------------------------------------------


def main():
    global LANG
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass

    ap = argparse.ArgumentParser(
        prog="ctxsync",
        description="Move a project between AI assistants with minimal token cost. / "
                    "Passer un projet d'une IA a une autre avec peu de tokens.")
    ap.add_argument("--lang", choices=["en", "fr", "both"], default="both",
                    help="CLI message language / langue des messages")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("init", help="create .ai/ / cree .ai/").set_defaults(fn=cmd_init)

    p = sub.add_parser("sync", help="generate AI instruction files / genere les fichiers IA")
    p.add_argument("--only", nargs="+", choices=list(TARGETS),
                   help="only these targets / seulement ces cibles")
    p.set_defaults(fn=cmd_sync)

    p = sub.add_parser("handoff", help="build a compact context block / bloc de contexte compact")
    p.add_argument("--max", type=int, default=3000, help="token budget / budget de tokens")
    p.add_argument("--files", nargs="*", help="files to include / fichiers a inclure")
    p.add_argument("--since", help="git ref for the diff / reference git pour le diff")
    p.add_argument("--tree-lines", type=int, default=80, help="max tree lines / lignes max")
    p.add_argument("--copy", action="store_true", help="copy to clipboard / copier")
    p.add_argument("--print", action="store_true", help="print the block / afficher le bloc")
    p.add_argument("--no-mark", action="store_true",
                   help="do not move the diff baseline / ne pas deplacer la base du diff")
    p.set_defaults(fn=cmd_handoff)

    p = sub.add_parser("wrapup", help="end-of-session prompt / prompt de fin de session")
    p.add_argument("--copy", action="store_true", help="copy to clipboard / copier")
    p.set_defaults(fn=cmd_wrapup)

    sub.add_parser("save", help="save an AI's answer as STATE.md / enregistrer STATE.md"
                   ).set_defaults(fn=cmd_save)

    args = ap.parse_args()
    LANG = args.lang
    args.fn(args)


if __name__ == "__main__":
    main()
