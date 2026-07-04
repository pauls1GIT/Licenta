# Lingua Nostra test starter pack

Place this `tests/` folder and `pytest.ini` in the backend project root, next to the `app/` folder.

Install dependencies:

```bash
pip install pytest pytest-asyncio httpx
```

Run all tests:

```bash
pytest
```

Run only unit tests:

```bash
pytest -m unit
```

Run API tests:

```bash
pytest -m api
```

Some imports may need minor adjustment because project names can differ. The intended mapping is:

- `app/application/use_cases/...` => use-case tests
- `app/domain/...` => domain rule tests
- `app/infrastructure/...` => repository / Unit of Work / adapter tests
- `app/presentation/api/controllers/...` => API tests through FastAPI TestClient
- `app/presentation/websockets/...` => BattleRuntime / WebSocket tests
