# Contributing to unexport

Thanks for being here. The project grows one extractor at a time, and every extractor is one person who wanted their own app supported.

## Ways to contribute

- **Add an app**: the main one. [docs/ADD_EXTRACTOR.md](docs/ADD_EXTRACTOR.md) is the full walkthrough. Pick an issue labelled `good first issue` + `extractor`, comment "I'll take it", and open the PR.
- **Improve an extractor**: real exports are messy. If yours broke an extractor, add the variant to the fixture and a test, then fix it.
- **Docs / website**: typos, clearer steps, a new FAQ entry — welcome.
- **Bug reports**: open an issue with the app name, the extractor name, and what you expected.

## Ground rules

- Be kind. See [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
- One extractor per PR.
- Never commit real personal data. Fixtures are fake or scrubbed (`unexport anonymize <path> -o tests/fixtures/<app>/`).
- Stdlib only. If you think you need a dependency, open an issue first.
- Run `pytest` before pushing. CI runs it on Python 3.10–3.13.

## Workflow

1. Comment on the issue so nobody duplicates your work.
2. Fork, clone, `pip install -e ".[dev]"`.
3. `unexport new-extractor <app>` scaffolds everything.
4. Fill in `detect()` + `extract()`, make a small scrubbed fixture, run `pytest`.
5. Open the PR and fill the template.

## Review

A maintainer reviews every PR, usually within 24 hours. We may push small fixes directly to your branch or ask for a change — either way you're credited in the README and in the release notes.
