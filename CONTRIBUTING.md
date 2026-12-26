# Working on this project

Three branches are permanent and must never be deleted:

- `main`: stable releases
- `feature`: finished features, integrated
- `testing`: integration and regression testing of what is in `feature`

For each change:

1. Branch from `feature`: `git switch -c feat/short-name feature` (or `fix/`, `docs/`, `test/`).
2. Build it with tests. Run `./scripts/check.sh`.
3. Open a pull request into `feature`, review it, merge it, delete the temporary branch.
4. Open a pull request from `feature` into `testing`. There, run `./scripts/check.sh --model` and try
   the app by hand.
5. When everything passes, update `CHANGELOG.md` and open a pull request from `feature` into `main`.

Merge with merge commits, not squash, so the permanent branches keep a shared history.
Commit messages: `feat:`, `fix:`, `test:`, `docs:`, `chore:`.
Never commit models, audio or secrets.
