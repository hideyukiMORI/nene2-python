# Field-Trial-Methodik — Zweck, Phasen und Abschluss

Dieses Dokument erläutert **warum** die Field-Trial-Schleife (FT) existiert, **wie sich ihr Zweck im Laufe der Zeit verändert hat** und **was als „abgeschlossen“ gilt**. Den mechanischen Ablauf (Rhythmus, Berichtsvorlage, DX-Review-Personas) finden Sie in CLAUDE.md 12 und [`docs/templates/field-trial-report.md`](../templates/field-trial-report.md).

---

## Warum die FT-Schleife existiert

Ein Field Trial implementiert eine echte Arbeitslast auf Basis von nene2-python in einer **isolierten Sandbox** (einem separaten Verzeichnis `nene2-python-FT/ftNNN-*/` außerhalb dieses Repositorys), führt die vollständige Prüfsuite aus und dokumentiert die Reibungspunkte, auf die ein Implementierer tatsächlich stößt. Das Ziel ist es, Dokumentation und Design aus der Beobachtung heraus wachsen zu lassen, statt aus Spekulation:

- den Nachweis erbringen, dass die Framework-API über verschiedene Domänen hinweg **stabil und ergonomisch** ist;
- **Reibungspunkte** (`F-1`, `F-2`, …) als konkrete, behebbare Beobachtungen aufdecken;
- **Sicherheitswissen** durch Diagnosen und Cracker-Pentests aufbauen;
- das Framework **AI-lesbar** halten, indem Entscheidungen dokumentiert werden.

Das bleibende Ergebnis jedes FTs ist sein **Bericht in `docs/field-trials/`** — die Sandbox selbst kann jederzeit verworfen werden (ihre `.venv` ist mit `uv sync` regenerierbar, und alte Sandboxes werden regelmäßig mit `ft-status.sh --clean-sandbox` bereinigt).

---

## Phasen (der Zweck änderte sich im Laufe der Zeit)

Die FT-Schleife war keine einheitliche Aktivität. Ihr Zweck entwickelte sich weiter, und #540 existiert genau deshalb, weil diese Entwicklung nie dokumentiert wurde.

### Phase 0 — Framework-Feedback-Schleife (FT1–FT6)

Echte Beispielanwendungen (lunchlog, bookshelf, tasklist, wallet, weather, …) erprobten **Framework-Features**: Auth (Bearer/ApiKey), Middleware-Stack, MCP-Server/Client, Transaktionen, `AsyncUseCaseProtocol`. Das Ziel war die **Härtung der eigenen Framework-API**. Erkenntnisse flossen direkt in `nene2.*` zurück.

### Phase 1 — Systematische stdlib-Validierung (FT7–~FT202)

Sobald die Kern-API stabil war, schwenkte die Schleife darauf um, **pro FT ein Modul der Standardbibliothek** in eine dünne nene2-HTTP-Schicht zu kapseln. Jeder FT beantwortet die Fragen: „Ist die parse → use-case → response-Form des Frameworks für *diese* Domäne ergonomisch, und welche Fallstricke gibt es bei der sicheren Verwendung *dieses* Moduls?“ Diese Phase erzeugte den Großteil des [FT INDEX](../field-trials/INDEX.md) und des How-to-Korpus.

### Phase 2 — Sicherheitsvertiefung (FT203+)

Ab ~FT203 konzentrierte sich die Schleife zunehmend auf **Sicherheitsprimitive** und die Serie zur Vermeidung gefährlicher Primitive: `secrets`/`hashlib`/`hmac` (Krypto), `pickle`/`marshal`/`ast.literal_eval`/`eval` (Deserialisierung), `subprocess` (Command-Injection), `urllib.parse`/`ipaddress` (SSRF), `re` (ReDoS), `zipfile`/`tarfile`/`zlib`/`gzip`/`lzma` (Slip & Dekomprimierungsbomben), `string.Formatter`/`string.Template` (Format-String / SSTI). Diese FTs haben den höchsten bleibenden Wert, da sie gleichzeitig als **Audit-Checkliste** dienen.

### Rhythmus

- **Sicherheitsdiagnose** (🔒) bei jedem FT, bei dem `FT % 3 == 0`.
- **Cracker-Pentest** (🔍) bei jedem FT, bei dem `FT % 4 == 0`.
- **6-Persona-DX-Review** bei jedem FT.

---

## Abschluss — was „fertig" bedeutet

Die erschöpfende stdlib-Durchsicht war nie dazu gedacht, ewig zu laufen, und spätestens seit Phase 2 ist der **sicherheitsrelevante Teil der Standardbibliothek abgedeckt** (Serialisierung, Komprimierung/Archive, Parsing/Markup, Krypto/Auth, Subprocess, Dateisystempfade, Netzwerkeingabe, Regex, Absicherung numerischer Eingaben). Das weitere Kapseln rein rechenintensiver Module (`colorsys`, `cmath`, `calendar`, `math`, …) bringt, gemessen am ursprünglichen Zweck, **immer weniger Nutzen**.

Die FT-Schleife ist daher **als erschöpfende Durchsicht abgeschlossen** und wechselt in den **Wartungs- + On-Demand**-Modus. Ein neuer FT ist nur dann gerechtfertigt, wenn einer dieser Auslöser eintritt:

1. **Neue Framework-Fähigkeit** muss validiert werden (zurück zum Phase-0-Feedback-Stil).
2. **Eine neue Abhängigkeit** (stdlib oder Drittanbieter) wird *in das Framework oder die Beispiele aufgenommen* — vor der Nutzung validieren.
3. **Eine nicht abgedeckte Sicherheitskategorie** wird identifiziert (z. B. eine neue Injection-Klasse).
4. **Explizite Anfrage** vom Maintainer.

Im Wartungsmodus besteht die wiederkehrende Pflicht im monatlichen Zyklus `uv lock --upgrade` → `pip-audit` → Test → PR (CLAUDE.md 5), nicht in neuen FTs.

### Wie man entscheidet, ob man aufhört oder weitermacht

- Wenn ein FT-Kandidat **keinem** der vier Auslöser oben zugeordnet werden kann, führen Sie ihn besser **nicht** durch — schließen Sie die Schleife und investieren Sie den Zyklus stattdessen in offene Issues oder Framework-Features.
- „Abschluss“ ist eine dokumentierte Entscheidung, keine Zahl. Halten Sie die Entscheidung in [`docs/todo/current.md`](../todo/current.md) fest (und aktualisieren Sie die Fußzeile des [FT INDEX](../field-trials/INDEX.md)), wenn die Schleife pausiert wird.

---

## Klassifizierung von Reibung und Entscheidungen

Wenn ein On-Demand-FT durchgeführt wird, dokumentieren Sie jeden Reibungspunkt (F-1, F-2, …) mit einer **Art** und einer **Entscheidung**, damit die Erkenntnisse über alle Trials hinweg konsistent und auswertbar bleiben, statt als Freitext erfasst zu werden.

**Reibungsarten**

| Art | Bedeutung |
|---|---|
| `docs-gap` | Das Framework verhält sich korrekt, aber aus der Dokumentation/den Beispielen ging das nicht hervor. |
| `feature-gap` | Eine tatsächlich fehlende Fähigkeit, die der Implementierer erwartet hatte. |
| `design-trade-off` | Die Reibung ist eine akzeptierte Konsequenz einer bewussten Designentscheidung. |
| `process-gap` | Tooling-/Workflow-Reibung (CI, Prüfungen, Gerüste), nicht die API selbst. |
| `python-idiomatic-trade-off` | Python-spezifische Reibung (Pydantic v2-Coercion, async/await, `uv lock`, mypy strict) ohne eindeutig „richtige“ Antwort. |

Die letzte Art ersetzt NeNes auf Altsystem-Modernisierungen zugeschnittenes `legacy-preserved`, das auf ein von Grund auf neues Python-Framework nicht zutrifft.

**Entscheidungsarten** — jedem Reibungspunkt wird genau eine zugeordnet:

| Entscheidung | Aktion |
|---|---|
| `fix-in-framework` | Framework-/Beispielcode im selben FT-PR ändern. |
| `document` | Verhalten ist korrekt; Dokumentation / CLAUDE.md ergänzen oder präzisieren. |
| `keep` | So belassen und die Begründung festhalten. |
| `defer` | Als Follow-up-Issue mit angegebenem Grund verfolgen — der einzige Fall, in dem ein Issue den FT-PR überlebt (CLAUDE.md 12). |

Diese Taxonomie wurde aus dem Governance-Vorschlag des Schwester-Repositorys (#545) abgeleitet. Der Rest dieses Vorschlags (Bootstrap-Skript, ein dediziertes ADR, ein separates FT-README) war bereits durch CLAUDE.md 12, die bestehende [Berichtsvorlage](../templates/field-trial-report.md) und dieses Dokument abgedeckt — oder ist weitgehend wertlos geworden, seit die Schleife ihren Abschluss erreicht hat.

---

## Zusammenfassung

| Phase | Bereich | Zweck | Status |
|---|---|---|---|
| 0 — Framework-Feedback | FT1–FT6 | nene2-API härten | ✅ abgeschlossen |
| 1 — stdlib-Validierung | FT7–~FT202 | Ergonomie bestätigen + Dokumentation ausbauen | ✅ durchgearbeitet |
| 2 — Sicherheitsvertiefung | FT203+ | Sicherheitsprimitive als Audit-Checkliste | ✅ Oberfläche abgedeckt |
| Wartung + On-Demand | — | FT nur bei den 4 Auslösern; monatliche Aktualisierung der Abhängigkeiten | 🔄 aktuell |
