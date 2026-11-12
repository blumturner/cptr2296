# Lab 11B Starter

This is the Week 10 membership-report artifact prepared for a controlled Week 11 refactor. It works for the supplied sample and has an intentionally limited test suite.

## Set up

```text
python -m pip install -U pytest ruff mypy
python -m pytest -q
ruff check .
ruff format --check .
mypy membership_report.py
```

Keep the initial output before you edit. Then refactor in small, reviewable steps. Do not delete or weaken a valid test to obtain a passing result.

Mypy may report little or nothing before you add more useful type information. That is a limitation of the available type information, not proof of complete type safety.
