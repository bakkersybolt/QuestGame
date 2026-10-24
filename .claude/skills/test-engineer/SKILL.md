---
name: test-engineer
description: "Zet de testomgeving op en schrijft en draait unit- en integratietests voor dit project. Gebruik wanneer de gebruiker tests wil toevoegen, een bug wil vastleggen in een test, of wanneer tests falen."
---

# Test-engineer

Werk in deze volgorde: controleer of de testomgeving bestaat, schrijf de test, draai hem en meld het resultaat met de uitvoer. Een test die je niet hebt gedraaid is niet af.

Test per functie het normale pad, de randgevallen en de foutsituaties. Leg een bug eerst vast in een falende test en los hem daarna op.

## Backend (Pytest)

### Eenmalige setup

Het gegenereerde project heeft nog geen testconfiguratie. Maak die aan als `backend/tests/` ontbreekt.

`backend/pytest.ini`:

```ini
[pytest]
asyncio_mode = auto
testpaths = tests
```

`backend/tests/conftest.py`:

```python
import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client
```

Zodra endpoints de database gebruiken, mogen tests de ontwikkeldatabase niet raken. Vervang `get_db` in de fixture door een sessie op een SQLite-database in het geheugen. De modellen zijn al geregistreerd doordat `app.main` ze importeert:

```python
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_db


@pytest.fixture
async def client():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", poolclass=StaticPool)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    session_maker = async_sessionmaker(engine, expire_on_commit=False)

    async def override_get_db():
        async with session_maker() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()
    await engine.dispose()
```

### Een test schrijven

```python
async def test_health_check(client):
    response = await client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
```

Controleer bij endpoints ook de foutcodes: 404 voor een onbekend id en 422 voor ongeldige invoer.

### Gedeelde testhulpen

Importeer nooit uit een ander testbestand (`from tests.test_… import`). Gedeelde hulp hoort op een vaste plek:

- `tests/conftest.py`: fixtures (zoals `client` en `db`) en hulpen die elke test kan gebruiken, zoals het aanmaken en inloggen van een gebruiker;
- `tests/factories.py`: losse rijen per model (`make_<model>(db, **overrides)`; flush, geen commit);
- `tests/scenarios.py`: samengestelde scenario's van meerdere factories, voor tests die een hele situatie nodig hebben.

Heeft een tweede testbestand een hulpfunctie nodig, verplaats die dan eerst naar een van deze bestanden.

### Draaien

```bash
cd backend && .venv/bin/pytest -v
```

## Frontend (Vitest)

### Testomgeving

De testomgeving staat klaar: `frontend/vitest.config.ts` (jsdom, alias `@`), `frontend/src/test/setup.ts` (laadt de Nederlandse zod-teksten) en de gedeelde hulpen in `frontend/src/test/`. Voorbeelden: `frontend/src/views/__tests__/HomeView.spec.ts` en `frontend/src/composables/__tests__/useFormFeedback.spec.ts`.

### Een test schrijven

Zet tests naast de code in een map `__tests__`, bijvoorbeeld `frontend/src/views/__tests__/HomeView.spec.ts`. Test wat de gebruiker ziet en doet: wat er wordt getoond, wat er gebeurt na een klik of invoer, en de validatie van formulieren.

Vervang de API door een mock, zodat tests zonder backend slagen:

```ts
import { describe, expect, it, vi } from 'vitest'

import { mockedApi } from '@/test/api'
import { mountView, settle } from '@/test/helpers'
import HomeView from '@/views/HomeView.vue'

vi.mock('@/services/api', () => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn(), delete: vi.fn() },
}))
const api = mockedApi()

describe('HomeView', () => {
  it('toont dat de backend verbonden is', async () => {
    api.get.mockResolvedValue({ data: { status: 'healthy' } })
    const { wrapper } = await mountView(HomeView, '/')
    await settle()

    expect(wrapper.text()).toContain('Verbonden')
  })
})
```

Gebruik altijd `mockedApi()` uit `frontend/src/test/api.ts`, niet `vi.mocked(api)` of een eigen cast: alleen zo zijn `api.get.mockResolvedValue(…)` en `api.post.mock.calls` getypt. `npm run lint` typecheckt de specs (`vue-tsc --noEmit -p tsconfig.vitest.json`); een typfout in een test laat de lint falen.

Gedeelde helpers staan in `frontend/src/test/helpers.ts`: `mountView(view, path)` (component met router en Pinia), `settle()` en `httpError(status, detail)` (een axios-fout zoals de gemockte `api` die gooit). Zet voorbeelddata (`makeItem(overrides)`) daar ook bij. Gebruik en breid die uit in plaats van eigen helpers per map; importeer nooit uit een ander specbestand.

**Viewtests gebruiken vaste testdata.** Bouw voorbeelddata met de builders in `frontend/src/test/helpers.ts` (of een eigen bestand in `frontend/src/test/`), niet met echte inhoud of kopieën per test. Houd die data gelijk aan de echte API-antwoorden: kijk bij twijfel in de gegenereerde types in `frontend/src/types/schema.d.ts`.

- **vee-validate valideert asynchroon:** `flushPromises()` is niet genoeg; wacht met `settle()`, die ook timers afwacht.
- **Formulieren:** test per formulier dat een mislukte opslag de `FormAlert` toont, dat een leeg verplicht veld de focus krijgt en dat een Pydantic-422 (`httpError(422, [{ loc: ['body', 'name'], type: 'missing' }])`) bij het veld staat. Mount daarvoor met `attachTo: document.body` (zoals `mountView` doet), anders werkt de focus niet.
- **reka-ui Select en Tabs:** de popup van een Select gaat in jsdom lastig open. Kies in Vitest een waarde met `wrapper.findComponent(Select).vm.$emit('update:modelValue', 'waarde')`. Een tab wissel je in Vitest met `trigger('mousedown')` op de `TabsTrigger`.
- **Gegenereerde types:** openapi-typescript zet queryparameters onder `operations["<operation_id>"]`, niet in het blok `paths[...]` (daar staat `query?: never`). Controleer `operations` voordat je meldt dat een parameter ontbreekt.

### Draaien

```bash
cd frontend && npm run test
```
