# Contributing

Thank you for helping. You do not need to program: reports from Malayalam speakers are just as useful.

- **A word sounds wrong?** Open an [issue](https://github.com/iamaashikms/kelkkam-malayalam-tts/issues) with
  the text, the engine and the voice.
- **Something fails?** Add what you did, the message you saw, your computer and its memory.
- **An idea?** Describe what you want to do, not only the feature.

## Changing the code

```bash
./scripts/setup.sh              # includes the developer tools
./scripts/check.sh              # formatting, lint, types, tests
./scripts/check.sh --model      # also tests every installed engine with its real voice
python3 scripts/try_install.py results  # installs and uses the app like a new user
.venv/bin/python -m scripts.benchmark   # speed and memory of Maya on your Mac
```

1. Fork the project and branch from `feature`, for example `fix/short-name`.
2. Make the change with a test. Read the [architecture](docs/ARCHITECTURE.md) first; larger choices are
   explained in [docs/decisions](docs/decisions).
3. Run `./scripts/check.sh` and open a pull request into `feature`.

On Windows, run the setup with `py scripts\setup.py`, and `check.sh` in Git Bash. Every pull request is
tested on a Mac, Windows and Linux.

Never commit models, audio or secrets. Commit messages start with `feat:`, `fix:`, `test:`, `docs:` or
`chore:`. Your contribution is published under the project's licence, GPL-3.0-or-later.

## For maintainers

Three branches are permanent and must never be deleted: `main` (stable releases), `feature` (finished
features) and `testing` (the same, being tested). Merge `feature` into `testing`, run
`./scripts/check.sh --model` and try the app by hand. Then update the changelog and open a pull request
from `feature` into `main`. Use merge commits, not squash, so that the branches keep a shared history.
