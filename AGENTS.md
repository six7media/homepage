# six7 Media homepage: rules for agents

One static page, served at both six7.pw and six7media.net. `README.md` explains the files.

## Commands
```sh
python3 build.py   # writes dist/
python3 test.py    # the check GitHub runs
```

## Rules
1. **This repository is public.** No private notes, server details, keys or names of people in files, commits or pull requests.
2. Both addresses serve the same page.
3. The page has no scripts and loads nothing from other sites.
4. The footer's words live in `footer.json`. They are the standard footer of every six7 Media site, so change them only when the owner asks.
5. Work on a branch with a pull request.

## Easy to get wrong
- Merging does not put a change live. The built `dist/` is copied to the servers from the owner's private infrastructure repository.
- The fonts hold only the letters already used: new words need them cut again, and a cut copy of Marcellus must be renamed (`README.md` has both commands).
