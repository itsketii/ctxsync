# ctxsync

---

**EN** - Move a project between AI assistants (Claude, Gemini, Copilot, Mistral, Perplexity, Antigravity...) with minimal token cost.
**FR** - Passer un projet d'une IA à une autre avec un coût minimal en tokens.

## Idea / Principe

**EN** - Each project has a `.ai/` folder that is the single source of truth. You write the context once; `ctxsync` generates the instruction file each AI tool reads, and builds a compact block to paste into any chat.
**FR** - Chaque projet a un dossier `.ai/` qui est la source unique de vérité. Tu écris le contexte une fois ; `ctxsync` génère le fichier d'instructions lu par chaque outil IA et construit un bloc compact à coller dans n'importe quel chat.

```
.ai/
  PROJECT.md     what the project is / ce qu'est le projet
  DECISIONS.md   choices already made / choix déjà faits
  STATE.md       done, in progress, next step / fait, en cours, prochaine étape
  config.json    internal (last handoff) / interne
  handoff.md     last generated block / dernier bloc généré
```

## Quick start / Démarrage rapide (Windows)

**FR** - `ctxsync` est un outil en ligne de commande : il ne lance pas de serveur ni de fenêtre. Ouvre PowerShell dans le dossier du projet que tu veux préparer, puis lance :

```powershell
python "C:\chemin\vers\ctxsync\ctxsync.py" --help
python "C:\chemin\vers\ctxsync\ctxsync.py" init
```

Remplace le chemin par l'emplacement réel de `ctxsync.py`. `init` crée `.ai/` dans le dossier courant et ajoute automatiquement `.ai/` au `.gitignore`. Complète les fichiers dans `.ai/`, puis lance :

```powershell
python "C:\chemin\vers\ctxsync\ctxsync.py" sync
```

Si tu as configuré le raccourci PowerShell ci-dessous, tu peux remplacer `python "C:\chemin\vers\ctxsync\ctxsync.py"` par `ctxsync`.

**EN** - `ctxsync` is a command-line tool; it does not start a server or open a window. Open PowerShell in the project folder you want to prepare and run:

```powershell
python "C:\path\to\ctxsync\ctxsync.py" --help
python "C:\path\to\ctxsync\ctxsync.py" init
python "C:\path\to\ctxsync\ctxsync.py" sync
```

Replace the path with the actual location of `ctxsync.py`. `init` creates `.ai/` in the current folder and automatically adds `.ai/` to `.gitignore`. Fill in the files in `.ai/` before running `sync`.

## Install / Installation (Windows)

1. Install Python 3.9+ (check "Add to PATH").
2. Optional, exact token count / optionnel, comptage exact : `pip install tiktoken`
3. Put `ctxsync.py` somewhere, then run it from your project folder / lance-le depuis ton dossier projet :

```
python C:\tools\ctxsync\ctxsync.py init
```

Shortcut / Raccourci : create `C:\tools\ctxsync\ctxsync.bat` containing / contenant :

```
@python C:\tools\ctxsync\ctxsync.py %*
```

and add `C:\tools\ctxsync` to your PATH. Then just type `ctxsync ...`.

PowerShell shortcut / Raccourci PowerShell : add this function to `$PROFILE` to use `ctxsync` without typing `python` and the script path each time:

```powershell
function ctxsync {
    python "C:\tools\ctxsync\ctxsync.py" @args
}
```

Save the profile and start a new PowerShell terminal, or reload it with `. $PROFILE`.

## Commands / Commandes

| Command | EN | FR |
| --- | --- | --- |
| `ctxsync init` | Create `.ai/` with templates | Crée `.ai/` avec des modèles |
| `ctxsync sync` | Generate `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md` | Génère les 4 fichiers d'instructions |
| `ctxsync sync --only claude gemini` | Only some targets (`agents claude gemini copilot`) | Seulement certaines cibles |
| `ctxsync handoff` | Build a compact block (default 3000 tokens) | Construit un bloc compact (3000 tokens par défaut) |
| `ctxsync handoff --max 1500 --files a.py b.py --copy` | Token budget, files to include, copy to clipboard | Budget, fichiers à inclure, copie presse-papiers |
| `ctxsync wrapup --copy` | End-of-session prompt | Prompt de fin de session |
| `ctxsync save` | Paste the AI's answer, saves it as `STATE.md` | Colle la réponse de l'IA, l'enregistre en `STATE.md` |

Global option / Option globale : `--lang en|fr|both` (CLI messages / messages du CLI).

## Workflow

1. `ctxsync init` then fill in `PROJECT.md` and `DECISIONS.md` (once / une fois).
2. `ctxsync sync` - AI tools that read project files (Claude Code, Copilot, Gemini/Antigravity...) now know the project.
3. Switching to a web chat / Pour un chat web : `ctxsync handoff --files <files you work on> --copy`, then paste. / puis colle.
4. End of session / Fin de session : `ctxsync wrapup --copy`, paste into the AI, then `ctxsync save` and paste its answer. Copy any new decisions into `DECISIONS.md`.
5. Next AI / IA suivante : go to step 3. / retour à l'étape 3.

## Notes

- **EN** - The diff in `handoff` covers changes since the last handoff (tracked files, including uncommitted edits). New untracked files appear in the file tree; pass them with `--files`.
  **FR** - Le diff de `handoff` couvre les changements depuis le dernier handoff (fichiers suivis, modifications non commitées incluses). Les nouveaux fichiers non suivis apparaissent dans l'arborescence ; passe-les avec `--files`.
- **EN** - If the budget is too small, sections are truncated in this order of importance: PROJECT, STATE, DECISIONS, tree, files, diff.
  **FR** - Si le budget est trop petit, les sections sont tronquées dans cet ordre : PROJECT, STATE, DECISIONS, arborescence, fichiers, diff.
- **EN** - Without `tiktoken`, tokens are estimated (characters / 4).
  **FR** - Sans `tiktoken`, les tokens sont estimés (caractères / 4).
- `ctxsync init` adds `.ai/` to the project's `.gitignore`, keeping its local context and handoff out of Git. Generated instruction files (`CLAUDE.md`, etc.) can be committed.
