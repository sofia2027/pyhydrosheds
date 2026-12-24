# Releasing

1. Update the version in `pyproject.toml` and `src/pyhydrosheds/__init__.py`,
   and add an entry to `CHANGELOG.md`.
2. Run `pytest -m "not network"` and `pytest -m network`.
3. Delete old files from `dist/`, then build and check:

       python -m pip install --upgrade build twine
       python -m build
       python -m twine check --strict dist/*

4. Upload. Twine asks for an API token from https://pypi.org/manage/account/token/:

       python -m twine upload dist/*

A version number can only ever be uploaded once, even if it is deleted later.
To rehearse, make an account on https://test.pypi.org and add `--repository testpypi`.
