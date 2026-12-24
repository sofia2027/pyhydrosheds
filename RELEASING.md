# Releasing

GitHub sends each release to PyPI. There is no token to store or paste.

1. Set the new version in `pyproject.toml` and `src/pyhydrosheds/__init__.py`,
   and move the "Unreleased" notes in `CHANGELOG.md` under it.
2. Run `pytest -m network`, which downloads small real files. GitHub runs the
   other tests.
3. Push to `main` and wait for the checks to pass.
4. On GitHub, open **Releases > Draft a new release**, create the tag `v` plus
   the version (for example `v0.1.1`), and publish it.

PyPI accepts a version number only once, even if that release is deleted later.
