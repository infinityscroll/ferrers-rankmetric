# Contributing

Please open an issue before a large API or mathematical-convention change.
Bug reports should include a small Ferrers diagram, target distance, input
certificate or basis, expected result, and the observed result. Pull requests
should add a regression test and keep the exact-arithmetic and explicit
work-limit guarantees intact.

Run the standard tests before opening a pull request:

```bash
python3 -m pip install -e .
python3 -m unittest discover -s tests -v
```

This is a small research-maintained project. Issues and pull requests are
reviewed as time permits; no service-level or private support is offered.
Please do not submit secrets or unpublished third-party data in public issues.
