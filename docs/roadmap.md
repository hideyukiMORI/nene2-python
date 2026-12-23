# Roadmap — nene2-python

Reach feature parity with the PHP version of NENE2, then build on it with a framework that plays to Python's own strengths.

---

## Current status (v1.8.97 — 2026-05-23)

### Implemented ✅ (framework core)
| Area | Python implementation | Status |
|---|---|---|
| HTTP core | `nene2.http` — pagination, problem_details, ETag, query helpers, `RequestScopedContext` | ✅ |
| Middleware | Full set + `setup_middlewares()` + `InMemoryRateLimitStorage` | ✅ |
| Validation | `ValidationException`, `ValidationError` | ✅ |
| Configuration | `AppSettings` (pydantic-settings) | ✅ |
| Database | `SqlAlchemyQueryExecutor` / `SqlAlchemyTransactionManager` / MySQL and PostgreSQL adapters | ✅ |
| Authentication | Bearer / API Key / `CompositeAuthMiddleware` / `LocalTokenIssuer` / `make_require_auth()` | ✅ |
| Cache | `nene2.cache.TtlCache[V]` | ✅ |
| Security | `nene2.security.verify_hmac_signature()` | ✅ |
| MCP | `LocalMcpServer` / `HttpxMcpClient` | ✅ |
| Example: Note / Tag / Comment | Full CRUD + UseCase + Handler + SQLite Repository | ✅ |
| CI | GitHub Actions — pytest (466) / mypy / ruff / pip-audit, Python 3.12 + 3.14 | ✅ |
| Documentation | Diátaxis + [FT INDEX](field-trials/INDEX.md) + [todo/current](todo/current.md) | ✅ |
| Field Trials | **FT1–FT282 (282 trials)** — exhaustive sweep complete; now in maintenance + on-demand mode ([methodology](explanation/field-trial-methodology.md)) | ✅ |

### Main features added since v1.8.67
| Version range | Changes |
|---|---|
| v1.8.75–79 | ETag / conditional requests, CompositeAuth, RateLimitStorage, query helpers, LocalTokenIssuer |
| v1.8.80–96 | FT203–219: secrets / datetime / enum / pathlib / concurrency / networking / I/O / argparse, etc. |
| deps | starlette 1.0.1 (resolves PYSEC-2026-161, PR #611) |

### Versioning
- `version` in `pyproject.toml` is incremented with each FT / feature PR (currently **1.8.97**).
- Git tags `v1.8.N` are added only for selected releases (see [GitHub Releases](https://github.com/hideyukiMORI/nene2-python/releases) for the latest tag). During the FT loop, pyproject may be ahead of the tags.

### Remaining work (including open issues)
- ~~[#541](https://github.com/hideyukiMORI/nene2-python/issues/541) PyPI publishing flow~~ — ✅ Up and running. **v1.8.163 published to PyPI** (`pip install nene2-python`). [Procedure](how-to/release-and-publish.md)
- ~~[#553](https://github.com/hideyukiMORI/nene2-python/issues/553) Add `/examples/ping` and `/examples/notes` to the example app (parity)~~ — ✅ Already implemented in #578 (closed after confirming the existing implementation)
- ~~[#539](https://github.com/hideyukiMORI/nene2-python/issues/539) Unify `response_model` across handlers~~ — ✅ Resolved in v1.8.161
- ~~[#540](https://github.com/hideyukiMORI/nene2-python/issues/540) Document the purpose and end point of the FT loop~~ — ✅ [field-trial-methodology.md](explanation/field-trial-methodology.md)
- ~~[#747](https://github.com/hideyukiMORI/nene2-python/issues/747) Integration tests against real PostgreSQL / MySQL databases~~ — ✅ v1.8.164. Verified with CI service containers. Found and fixed an ID generation bug caused by psycopg2 not supporting lastrowid. [Procedure](how-to/run-integration-tests.md)
- ~~Concurrency how-to~~ — ✅ [concurrency-patterns.md](how-to/concurrency-patterns.md) (findings from FT188–192)
- WebSocket support (under consideration)
- Transitive PyJWT CVE (PYSEC-2025-183, via mcp) — ignored in CI, awaiting a fix

---

## Roadmap

### v0.2.0 — Write Operations & Domain Exceptions ✅ DONE

**Goal**: Complete CRUD and establish the domain exception pattern. Catch up with the full Note feature set of the PHP version.

- [x] Note: `UpdateNoteUseCase` + `UpdateNoteHandler` (PUT)
- [x] Note: `DeleteNoteUseCase` + `DeleteNoteHandler` (DELETE → 204)
- [x] Implement the `NoteNotFoundException` + `DomainExceptionHandlerInterface` pattern
- [x] Note: Define `NoteRepositoryInterface` as a Protocol
- [x] Tag: `TagEntity`, `TagRepositoryInterface`, `InMemoryTagRepository`
- [x] Tag: `ListTagsUseCase`, `GetTagUseCase`, `CreateTagUseCase`, `UpdateTagUseCase`, `DeleteTagUseCase`
- [x] Tag: 5 handler (List, Get, Create, Update, Delete)
- [x] `TagNotFoundException`
- [x] `/health` endpoint (`HealthCheckInterface` + basic response)
- [x] GitHub Actions CI (pytest + mypy + ruff + pip-audit)
- [x] `.env.example`

---

### v0.3.0 — Real Database ✅ DONE

**Goal**: Replace InMemory with SQLite to make the framework ready for production use.

- [x] `nene2.database`: `DatabaseQueryExecutorInterface`, `DatabaseTransactionManagerInterface`
- [x] Implement `SqlAlchemyQueryExecutor`
- [x] `SqliteNoteRepository` (all CRUD operations)
- [x] `SqliteTagRepository` (all CRUD operations)
- [x] Alembic setup (`alembic init`, initial migration)
- [x] `DatabaseHealthCheck` (connection check → integrated into `/health`)
- [x] Tests: Establish a strategy for running DB tests against both InMemory and SQLite
- [x] Document the environment variables for `DB_ADAPTER=sqlite`

---

### v0.4.0 — Security & Middleware ✅ DONE

**Goal**: Provide a full set of production-grade middleware equivalent to `Middleware/` and `Log/` in the PHP version.

- [x] `SecurityHeadersMiddleware` (X-Content-Type-Options, X-Frame-Options, Referrer-Policy, CSP)
- [x] `RequestIdMiddleware` (sets a UUID v4 in X-Request-Id)
- [x] `RequestLoggingMiddleware` (structured logging with structlog, including the Request ID)
- [x] `RequestSizeLimitMiddleware` (body size limit, 1 MB by default)
- [x] `ThrottleMiddleware` / `RateLimitMiddleware` (fixed window, InMemory storage)
- [x] CORS: Read the settings for FastAPI's built-in middleware from `AppSettings`
- [x] `structlog` setup (JSON output, Request ID correlation)
- [x] ADR: Logging policy (ADR-0005)
- [x] ADR: Rate limiting design (ADR-0006)

---

### v0.5.0 — Authentication ✅ DONE

**Goal**: Add an authentication layer equivalent to `Auth/` in the PHP version.

- [x] `TokenVerifierProtocol` (Protocol)
- [x] `BearerTokenMiddleware` (validates the Authorization: Bearer header, 401 Problem Details)
- [x] `LocalTokenVerifier` (checks against a fixed token set, timing-safe via `secrets.compare_digest`)
- [x] `ApiKeyAuthMiddleware` (X-Api-Key header)
- [x] Tests: Integration tests with authentication (11 tests)

---

### v1.0.0 — MCP Integration ✅ DONE

**Goal**: Expose UseCases as MCP tools so that AI agents can operate this API directly.

- [x] `nene2.mcp.LocalMcpServer` (FastMCP wrapper, stdio by default)
- [x] Register the Note UseCases as MCP tools (5 tools)
- [x] Register the Tag UseCases as MCP tools (5 tools)
- [x] Claude Desktop setup guide (`docs/howto/mcp-setup.md`)
- [x] ADR-0009: MCP design policy
- [x] Static OpenAPI YAML export (`uv run export-openapi`)

---

### v1.x — Parity Complete & Beyond ✅ DONE (core complete)

Tracking the PHP version and strengthening Python-specific features:

- [x] Field Trial: Implement the Comment domain from scratch to validate the framework (#41)
- [x] Implement MySQL / PostgreSQL repositories (#40)
- [x] Async support: `AsyncUseCaseProtocol` + `nene2.use_case` package (#42)
- [x] Organize the documentation in the Diátaxis structure (tutorial / howto / explanation / reference) (#43)
- [x] Field Trials 1–6: Validation of InMemory / SQLite / authentication / MCP / transactions / AsyncUseCase complete
- [x] Field Trials 7–282: Full stdlib coverage + in-depth security sweep complete → moved to maintenance + on-demand mode ([methodology](explanation/field-trial-methodology.md))
- [x] PyPI publishing (#541) — flow up and running, **v1.8.163 published** (`pip install nene2-python`). [Procedure](how-to/release-and-publish.md)
- [x] Integration tests against real PostgreSQL / MySQL databases (CI Docker service job, #747, v1.8.164) — [Procedure](how-to/run-integration-tests.md)
- [ ] Consider WebSocket support
- [x] Concurrency how-to guide (comparison of threading / asyncio / concurrent.futures and guidance on choosing) — [concurrency-patterns.md](how-to/concurrency-patterns.md)

---

## Feature mapping (PHP version → Python version)

| PHP class | Python equivalent | Status |
|---|---|---|
| `Config/AppConfig` | `nene2.config.AppSettings` | ✅ |
| `Config/AppEnvironment` | `AppSettings.app_env` (str) | ✅ |
| `Error/ErrorHandlerMiddleware` | `nene2.middleware.ErrorHandlerMiddleware` | ✅ |
| `Error/ProblemDetailsResponseFactory` | `nene2.http.problem_details_response()` | ✅ |
| `Error/DomainExceptionHandlerInterface` | `DomainExceptionHandlerProtocol` | ✅ |
| `Http/HealthCheckInterface` | `nene2.http.HealthStatus` + `DatabaseHealthCheck` | ✅ |
| `Http/PaginationQueryParser` | `nene2.http.PaginationQueryParser` | ✅ |
| `Http/PaginationResponse` | `nene2.http.PaginationResponse` | ✅ |
| `Validation/ValidationException` | `nene2.validation.ValidationException` | ✅ |
| `Database/*` | `nene2.database.*` | ✅ |
| `Log/MonologLoggerFactory` | `nene2.log` (structlog) | ✅ |
| `Middleware/SecurityHeadersMiddleware` | `nene2.middleware.SecurityHeadersMiddleware` | ✅ |
| `Middleware/RequestIdMiddleware` | `nene2.middleware.RequestIdMiddleware` | ✅ |
| `Middleware/RequestLoggingMiddleware` | `nene2.middleware.RequestLoggingMiddleware` | ✅ |
| `Middleware/ThrottleMiddleware` | `nene2.middleware.ThrottleMiddleware` | ✅ |
| `Auth/TokenVerifierInterface` | `nene2.auth.TokenVerifierProtocol` | ✅ |
| `Auth/BearerTokenMiddleware` | `nene2.auth.BearerTokenMiddleware` | ✅ |
| `Mcp/LocalMcpServer` | `nene2.mcp.LocalMcpServer` | ✅ |
| `Mcp/LocalMcpToolCatalog` | `example/mcp.py` create_mcp_server() | ✅ |
| `Example/Note` (full CRUD) | `example.note` (full CRUD) | ✅ |
| `Example/Tag` (full CRUD) | `example.tag` (full CRUD) | ✅ |
| `Example/Comment` (full CRUD) | `example.comment` (full CRUD) | ✅ |
| `Example/Health` | `example.health` | ✅ |
| `Auth/TokenIssuerInterface` | `nene2.auth.TokenIssuerProtocol` | ✅ |
| `Auth/TokenVerificationException` | `nene2.auth.TokenVerificationException` | ✅ |
| `Database/DatabaseTransactionManagerInterface` | `nene2.database.DatabaseTransactionManagerInterface` | ✅ |
| `Database/PdoDatabaseTransactionManager` | `nene2.database.SqlAlchemyTransactionManager` | ✅ |
| `Mcp/LocalMcpHttpClientInterface` | `nene2.mcp.McpHttpClientProtocol` | ✅ |
| `Mcp/LocalMcpHttpResponse` | `nene2.mcp.McpHttpResponse` | ✅ |
| `Mcp/NativeLocalMcpHttpClient` | `nene2.mcp.HttpxMcpClient` | ✅ |
| `UseCaseInterface` | `nene2.use_case.UseCaseProtocol[I, O]` | ✅ |
| — | `nene2.use_case.AsyncUseCaseProtocol[I, O]` | ✅ Python-specific |
| — | `nene2.cache.TtlCache[V]` | ✅ Python-specific |
| — | `nene2.security.verify_hmac_signature()` | ✅ Python-specific |
| — | `nene2.http.generate_etag()` / conditional GET | ✅ Python-specific |
| — | `nene2.auth.CompositeAuthMiddleware` | ✅ Python-specific |
| — | `nene2.middleware.setup_middlewares()` | ✅ Python-specific |

---

## Python-specific advantages (areas that go beyond the PHP version)

- **Automatic OpenAPI generation**: FastAPI provides Swagger UI / ReDoc automatically (the PHP version uses handwritten YAML)
- **Type safety**: mypy --strict + Pydantic v2 are more tightly integrated than PHPStan level 8 in PHP
- **Async**: Native `async/await` support (FastAPI + uvicorn)
- **MCP SDK**: The Python MCP SDK is the most complete (official Anthropic SDK)
- **Claude Code integration**: Python codebases are where AI implementation with Claude Code is most effective

Building on these advantages, v1.x aims to go beyond the feature set of the PHP version.
