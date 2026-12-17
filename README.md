# ctxsync

---

**EN** - Move project context between AI assistants (Claude, Gemini, Copilot, Mistral, Perplexity, Antigravity...) with minimal token cost. ctxsync generates local instruction files that you can copy to each assistant's recognized location.
**FR** - Transférer le contexte d'un projet entre assistants IA (Claude, Gemini, Copilot, Mistral, Perplexity, Antigravity...) avec un coût minimal en tokens. ctxsync génère des fichiers d'instructions locaux que tu peux copier vers l'emplacement reconnu par chaque assistant.

**Latest release / Dernière version : [v1.0.0](https://github.com/itsketii/ctxsync/releases/tag/v1) (`v1`).**

## Idea / Principe

**EN** - Each project has a `.ai/` folder that is the single source of truth. You write the context once; `ctxsync` generates the instruction file each AI tool reads, and builds a compact block to paste into any chat.
**FR** - Chaque projet a un dossier `.ai/` qui est la source unique de vérité. Tu écris le contexte une fois ; `ctxsync` génère le fichier d'instructions lu par chaque outil IA et construit un bloc compact à coller dans n'importe quel chat.

```
.ai/
  PROJECT.md     what the project is / ce qu'est le projet
  DECISIONS.md   choices already made / choix déjà faits
  STATE.md       done, in progress, next step / fait, en cours, prochaine étape
  PROMPT.md      prompt to draft the three context files / prompt pour rédiger les trois fichiers
  config.json    internal (last handoff) / interne
  handoff.md     last generated block / dernier bloc généré
  generated/     generated assistant instructions / instructions générées
```

## Quick start / Démarrage rapide (Windows)

**FR** - `ctxsync` est un outil en ligne de commande : il ne lance pas de serveur ni de fenêtre. Après avoir configuré la commande (voir Installation), ouvre PowerShell dans le dossier du projet que tu veux préparer :

```powershell
ctxsync --help
ctxsync init
```

`init` crée les modèles manquants dans `.ai/` et ajoute automatiquement `.ai/` au `.gitignore`. Copie le prompt de `.ai/PROMPT.md` dans une IA qui peut lire le dépôt ; colle ses réponses dans les trois fichiers de contexte, puis lance :

```powershell
ctxsync sync
```

**EN** - `ctxsync` is a command-line tool; it does not start a server or open a window. After setting up the command (see Installation), open PowerShell in the project folder you want to prepare:

```powershell
ctxsync --help
ctxsync init
```

`init` creates missing templates in `.ai/` and automatically adds `.ai/` to `.gitignore`. Copy the prompt from `.ai/PROMPT.md` into an AI that can read the repository; paste its answers into the three context files, then run `ctxsync sync`.

### What gets changed / Ce qui est modifié

**FR** - Les commandes agissent dans le dossier courant du terminal. `init` crée les modèles manquants dans `.ai/` et conserve ceux qui existent déjà. Le fichier `.ai/PROMPT.md` fournit une demande à copier dans une IA pour obtenir un brouillon des trois fichiers de contexte ; il ne les remplit pas lui-même. `sync` lit uniquement `.ai/PROJECT.md`, `.ai/DECISIONS.md` et `.ai/STATE.md`, puis génère les quatre instructions dans `.ai/generated/`. Comme `.ai/` est ignoré par Git, ces fichiers restent locaux et ne sont pas partagés avec le dépôt. Ils ne seront donc pas chargés automatiquement par Copilot, Claude ou Gemini aux emplacements standard. `sync` remplace les fichiers générés existants dans `.ai/generated/`. Pour les partager ou permettre le chargement automatique, il faudra les copier vers les chemins standard et les ajouter au dépôt.

**EN** - Commands operate in the terminal's current directory. `init` creates missing `.ai/` templates and keeps existing ones. `.ai/PROMPT.md` provides a prompt to copy into an AI to get drafts for the three context files; it does not fill them itself. `sync` reads only `.ai/PROJECT.md`, `.ai/DECISIONS.md`, and `.ai/STATE.md`, then generates all four instruction files in `.ai/generated/`. Since `.ai/` is Git-ignored, these files stay local and are not shared with the repository. They will therefore not be loaded automatically by Copilot, Claude, or Gemini from their standard locations. `sync` replaces existing generated files in `.ai/generated/`. To share or enable automatic loading, copy them to the standard paths and add them to the repository.

### Internet / Internet

**FR** - L'outil fonctionne hors ligne et n'envoie pas les fichiers du projet à un service. Si `tiktoken` est installé mais que ses données ne sont pas encore en cache, il peut essayer de les télécharger ; sans elles, le comptage des tokens utilise une estimation.

**EN** - The tool works offline and does not send project files to a service. If `tiktoken` is installed but its tokenizer data is not cached, it may try to download it; without that data, token counts use an estimate.

## Install / Installation (Windows)

1. Install Python 3.9+ (check "Add to PATH").
2. Optional, exact token count / optionnel, comptage exact : `pip install tiktoken`
3. Keep `ctxsync.py` in a folder of your choice. To make the short `ctxsync` command available in PowerShell and Command Prompt, create a file named `ctxsync.bat` in the same folder:

```bat
@echo off
python "%~dp0ctxsync.py" %*
```

Add that folder to your Windows `PATH`, then open a new terminal. Run `ctxsync --help` from any project folder. The launcher finds `ctxsync.py` beside itself, so its contents do not need a machine-specific path.

Ajoute ce dossier au `PATH` de Windows, puis ouvre un nouveau terminal. Lance `ctxsync --help` depuis le dossier de n'importe quel projet. Le lanceur retrouve `ctxsync.py` dans son propre dossier : aucun chemin propre à ta machine n'est à saisir dans les commandes.

## Commands / Commandes

| Command                                                 | EN                                                                                        | FR                                                                                                |
| ------------------------------------------------------- | ----------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------- |
| `ctxsync init`                                        | Create `.ai/` with templates and add it to `.gitignore`                               | Crée `.ai/` avec des modèles et l'ajoute au `.gitignore`                                    |
| `ctxsync sync`                                        | Generate four instruction files in `.ai/generated/` | Génère les quatre fichiers d'instructions dans `.ai/generated/` |
| `ctxsync sync --only claude gemini`                   | Only some targets (`agents claude gemini copilot`)                                      | Seulement certaines cibles                                                                        |
| `ctxsync handoff`                                     | Build a compact block (default 3000 tokens)                                               | Construit un bloc compact (3000 tokens par défaut)                                               |
| `ctxsync handoff --max 1500 --files a.py b.py --copy` | Token budget, files to include, copy to clipboard                                         | Budget, fichiers à inclure, copie presse-papiers                                                 |
| `ctxsync wrapup --copy`                               | End-of-session prompt                                                                     | Prompt de fin de session                                                                          |
| `ctxsync save`                                        | Paste the AI's answer and save it as `STATE.md` (backs up the previous file)            | Colle la réponse de l'IA et l'enregistre dans `STATE.md` (l'ancienne version est sauvegardée) |

Global option / Option globale : `--lang en|fr|both` (CLI messages / messages du CLI).

## Workflow

1. `ctxsync init`, use `.ai/PROMPT.md` to get drafts, then review and save them in `.ai/PROJECT.md`, `.ai/DECISIONS.md`, and `.ai/STATE.md` (once / une fois).
2. `ctxsync sync` - generates local instruction files in `.ai/generated/`. They are not loaded automatically from there; copy them to the standard paths if you want an assistant to discover them automatically.
3. Switching to a web chat / Pour un chat web : `ctxsync handoff --files <files you work on> --copy`, then paste. / puis colle.
4. End of session / Fin de session : `ctxsync wrapup --copy`, paste into the AI, then run `ctxsync save` and paste its answer. On Windows, finish input with Ctrl+Z then Enter; on macOS/Linux, use Ctrl+D. Copy any new decisions into `DECISIONS.md`.
5. Next AI / IA suivante : go to step 3. / retour à l'étape 3.

## Notes

- **EN** - In a Git repository, the handoff file tree lists tracked files. Untracked files are not listed or included; pass them with `--files` to include their contents. The diff covers tracked changes since the last handoff (or `HEAD` if there has not been one).
  **FR** - Dans un dépôt Git, l'arborescence du handoff ne liste que les fichiers suivis. Les fichiers non suivis ne sont ni listés ni inclus ; passe-les avec `--files` pour inclure leur contenu. Le diff couvre les changements des fichiers suivis depuis le dernier handoff (ou depuis `HEAD` s'il n'y en a pas encore eu).
- **EN** - If the budget is too small, sections are truncated in this order of importance: PROJECT, STATE, DECISIONS, tree, files, diff.
  **FR** - Si le budget est trop petit, les sections sont tronquées dans cet ordre : PROJECT, STATE, DECISIONS, arborescence, fichiers, diff.
- **EN** - Without `tiktoken`, tokens are estimated (characters / 4).
  **FR** - Sans `tiktoken`, les tokens sont estimés (caractères / 4).
- `ctxsync init` adds `.ai/` to the project's `.gitignore`, keeping its local context, handoff, and generated instructions out of Git.
