# Guide pour publier une release sur PyPI

Ce guide décrit le flux de release vérifié : **CHANGELOG → montée de version → tag →
publication automatisée (TestPyPI → PyPI → GitHub Release)**. L'automatisation se trouve dans
[`.github/workflows/publish.yml`](../../.github/workflows/publish.yml) et se déclenche sur
les tags `v*` via **PyPI Trusted Publishing** (OIDC — sans tokens à longue durée de vie).

## Configuration initiale (mainteneur — déjà fait)

Le workflow de publication utilise Trusted Publishing et les GitHub Environments. C'est
**déjà configuré** et opérationnel ; ces informations sont consignées ici pour référence et en cas de reconfiguration :

1. **PyPI / TestPyPI — Trusted Publisher** pour `nene2-python` :
   - Owner : `hideyukiMORI`, Repository : `nene2-python`
   - Workflow : `publish.yml`
   - Environment : `pypi` (sur pypi.org) et `testpypi` (sur test.pypi.org)
   - Enregistré sur https://pypi.org/manage/account/publishing/ et l'équivalent TestPyPI.
2. **Dépôt GitHub → Settings → Environments** : `testpypi` et `pypi` existent
   (ajoutez des reviewers requis sur `pypi` pour imposer une approbation manuelle si vous le souhaitez).

Le paquet est **publié** — `pip install nene2-python` installe la dernière version
(v1.8.163+) directement depuis PyPI.

## Procédure de release (par release)

1. **Mettre à jour `CHANGELOG.md`** — ajouter une section `## [X.Y.Z] — YYYY-MM-DD`. L'étape
   GitHub Release extrait les notes en repérant cet en-tête, donc la section doit exister,
   faute de quoi les notes de release seront vides.
2. **Incrémenter la version** dans `pyproject.toml` et mettre à jour le fichier de verrouillage :
   ```bash
   uv lock
   ```
3. **Ouvrir une PR**, passer la CI (le job `package-build` valide la distribution), et merger
   dans `main`.
4. **Tagger et pousser** la release :
   ```bash
   git checkout main && git pull
   git tag vX.Y.Z
   git push origin vX.Y.Z
   ```
5. `publish.yml` s'exécute automatiquement : `uv build` → publication sur **TestPyPI** →
   publication sur **PyPI** → création d'une **GitHub Release** avec les notes du CHANGELOG et
   les artefacts dist joints.

## Vérification locale (avant le tag)

Le job CI `package-build` exécute cette vérification à chaque PR, mais vous pouvez la reproduire :

```bash
uv build                        # sdist + wheel dans dist/
uvx twine check dist/*          # validité des métadonnées PyPI
uv venv /tmp/verify
uv pip install --python /tmp/verify/bin/python dist/*.whl
/tmp/verify/bin/python -c "import nene2; print('OK')"   # import propre ; example/tests ne doivent PAS être importables
```

Depuis la v1.8.163, cette vérification réussit : `twine check` affiche `PASSED`, le wheel s'importe
proprement dans un venv vierge, et seul `src/nene2` est livré (`example`/`tests` sont exclus
par `[tool.hatch.build.targets.wheel] packages = ["src/nene2"]`).

## Notes

- **Versioning** : `version` dans `pyproject.toml` est la source de vérité et est incrémentée
  à chaque PR de FT, de fonctionnalité ou de correctif. Les tags Git `v*` sont créés sélectivement au moment de la release
  (le workflow de publication se déclenche uniquement sur les tags), donc `pyproject` avance
  plus vite que les tags.
- **Granularité du CHANGELOG** : les résumés d'une ligne par version se trouvent dans le tableau de jalons de
  [`docs/todo/current.md`](../todo/current.md) ; `CHANGELOG.md` enregistre les entrées agrégées
  à raison d'une par release.
- Cette procédure correspond au **Field Trial « flux de publication » de classe FT7** (#541) : le flux
  est pleinement opérationnel — v1.8.163 a été publiée sur PyPI par ce biais et est installable
  via `pip install nene2-python`.
