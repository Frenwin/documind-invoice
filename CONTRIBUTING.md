# Contributing to DocuMind Invoice

Thank you for your interest in contributing!

## Getting Started

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Make your changes
4. Write or update tests
5. Run tests: `cd backend && pytest tests/ -v`
6. Commit: `git commit -m "feat: describe your change"`
7. Push and open a Pull Request

## Commit Convention

We follow [Conventional Commits](https://www.conventionalcommits.org/):

```
feat: add new extraction field
fix: correct date parsing for Indonesian format
docs: update API reference
test: add unit tests for NLP extractor
refactor: simplify OCR service
chore: update dependencies
```

## Adding New Extraction Patterns

To add a new field extraction pattern:

1. Add your regex to `backend/app/services/nlp/patterns.py`
2. Add extraction logic to `backend/app/services/nlp/extractor.py`
3. Add the field to the `ExtractedData` model in `backend/app/models/invoice.py`
4. Write a test in `backend/tests/test_nlp.py`

## Code Style

- Python: follow PEP 8, use type hints
- JavaScript: ES2020+, functional React components
- Run `black .` for Python formatting
