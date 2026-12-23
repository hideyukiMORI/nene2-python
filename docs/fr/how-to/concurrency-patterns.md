# How-to : Choisir un pattern de concurrence

Un guide qui synthétise les résultats de FT188 (threading) à FT192 (asyncio).
Dans nene2-python, la **couche UseCase est indépendante de HTTP**, donc le choix du modèle de
concurrence se fait dans le UseCase ou la couche handler HTTP.

---

## Tableau de sélection rapide

| Cas d'usage | Recommandé | FT |
|---|---|---|
| Attendre des I/O dans un handler FastAPI | `async def` + `await` | FT192 |
| Exécuter un UseCase sans bloquer la boucle d'événements | `AsyncUseCaseProtocol` | FT6, FT14 |
| Déléguer du travail CPU à un thread | `asyncio.to_thread()` ou `ThreadPoolExecutor` | FT188, FT191 |
| Déléguer du travail CPU à un processus | `ProcessPoolExecutor` / `multiprocessing` | FT190, FT191 |
| Exécuter une commande externe en arrière-plan | `subprocess` (`shell=False` + liste blanche) | FT189 |
| Cache partagé en mémoire | `TtlCache[V]` (thread-safe) | FT119, FT171 |

---

## asyncio (FT192)

Les routes FastAPI peuvent être `async def`. Pour paralléliser plusieurs opérations I/O :

```python
import asyncio

async def execute(self, input_: ListNotesInput) -> ListNotesOutput:
    items_task = asyncio.create_task(self._repository.find_all_async(...))
    total_task = asyncio.create_task(self._repository.count_async())
    items, total = await asyncio.gather(items_task, total_task)
    return ListNotesOutput(items=items, total=total, ...)
```

**Note** : Pour un champ `int`, Pydantic v2 rejette un `float` ayant une partie fractionnaire. Rendez les bornes numériques explicites avec
`Field(ge=..., le=...)`.

---

## threading (FT188)

Sous le GIL, le threading ne convient pas au parallélisme CPU, mais il est utile comme passerelle vers
**les API legacy dont les I/O bloquantes n'ont pas encore été rendues async**.

- `threading.Lock` / `asyncio.Lock` — protéger les états partagés
- `ThreadPoolExecutor` — déléguer des fonctions sync (combiner avec FT191)

---

## subprocess (FT189)

**Règles obligatoires** (CLAUDE.md / diagnostic de sécurité FT189) :

1. `shell=False` uniquement
2. Vérifier que le nom de la commande figure dans une liste blanche
3. Définir un délai d'expiration et une limite de taille pour stdout
4. `# noqa: S603` pour ruff uniquement après la vérification de la liste blanche (indiquer la raison dans la docstring)

---

## Alignement avec nene2

| Couche | Concurrence |
|---|---|
| UseCase | `AsyncUseCaseProtocol` ou purement synchrone (testable avec des repositories InMemory) |
| HTTP | handlers `async def`, `BackgroundTasks` ([background-tasks.md](background-tasks.md)) |
| Middleware | ASGI asynchrone ; ne pas mettre de travail bloquant dans le middleware |
| MCP | exposer le UseCase directement comme outil — la concurrence reste dans le UseCase |

Rapports détaillés : [FT188](../field-trials/2026-05-field-trial-188.md) · [FT189](../field-trials/2026-05-field-trial-189.md) · [FT190](../field-trials/2026-05-field-trial-190.md) · [FT191](../field-trials/2026-05-field-trial-191.md) · [FT192](../field-trials/2026-05-field-trial-192.md)
