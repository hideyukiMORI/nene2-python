# フレームワークモジュールリファレンス

`nene2` パッケージの公開 API の一覧です。

---

## nene2.http

### `PaginationQueryParser`

クエリパラメーター `limit` と `offset` をパースします。

**FastAPI Depends（推奨）**:

```python
from typing import Annotated
from fastapi import Depends
from nene2.http import PaginationQueryParser

@router.get("/items")
def list_items(pagination: Annotated[PaginationQueryParser, Depends()]) -> JSONResponse:
    result = use_case.execute(pagination.limit, pagination.offset)
```

**レガシー（Request ベース）**:

```python
from nene2.http import PaginationQueryParser

pagination = PaginationQueryParser.parse(request)
# pagination.limit  → int (max 100, default 20)
# pagination.offset → int (default 0)
```

### `PaginationResponse`

ページネーションレスポンスの構造。

```python
from nene2.http import PaginationResponse

body = PaginationResponse(items=[...], limit=20, offset=0, total=42).to_dict()
# → {"items": [...], "limit": 20, "offset": 0, "total": 42}
```

### `problem_details_response()`

RFC 9457 準拠のエラーレスポンスを生成します。

```python
from nene2.http import problem_details_response

return problem_details_response("not-found", "Not Found", 404, "Note 42 not found.")
```

### `PaginationQuery`

`PaginationQueryParser.parse()` が返すデータクラス。`limit: int` と `offset: int` を持ちます。

### `HealthCheckProtocol` / `HealthStatus`

ヘルスチェックの契約と結果型。

```python
from nene2.http import HealthCheckProtocol, HealthStatus

class MyHealthCheck:
    def check(self) -> HealthStatus:
        return HealthStatus(status="ok")
```

`HealthStatus` フィールド: `status: str`（`"ok"` または `"error"`）、`checks: dict[str, str]`。
`is_healthy` プロパティは `status == "ok"` のとき `True`。

### ETag と条件付きリクエスト

```python
from nene2.http import check_not_modified, check_precondition, generate_etag

etag = generate_etag({"id": 1, "title": "Hello"})
# If-None-Match が一致すると 304 を返す（GET）
check_not_modified(request, etag)
# If-Match が一致しないと 412 を返す（PUT/PATCH/DELETE）
check_precondition(request, etag)
```

### クエリパラメーターのヘルパー

よく使うクエリの形式に対応した、型付きのパーサーです（入力が不正な場合は `ValidationException` を raise します）:

```python
from nene2.http import query_array, query_bool, query_comma_separated, query_int, query_string

limit = query_int(request, "limit", default=20, minimum=1, maximum=100)
tags = query_comma_separated(request, "tags", max_items=10)
```

### `RequestScopedContext[T]`

依存性注入に使う、リクエストスコープの値ホルダー（アプリスコープの状態については [lifespan-and-app-state](../how-to/lifespan-and-app-state.md) を参照）。

### `PaginationDep`

`PaginationQueryParser` 用の FastAPI `Depends()` エイリアス。手動でのパースよりこちらを推奨します。

---

## nene2.use_case

### `UseCaseProtocol[I, O]`

同期 UseCase の構造的型契約。

```python
from nene2.use_case import UseCaseProtocol

class MyUseCase:
    def execute(self, input_: MyInput) -> MyOutput: ...

assert isinstance(MyUseCase(), UseCaseProtocol)
```

### `AsyncUseCaseProtocol[I, O]`

非同期 UseCase の構造的型契約。

```python
from nene2.use_case import AsyncUseCaseProtocol

class MyAsyncUseCase:
    async def execute(self, input_: MyInput) -> MyOutput: ...

assert isinstance(MyAsyncUseCase(), AsyncUseCaseProtocol)
```

> **注意**: `isinstance` はメソッドの存在のみを確認します。同期/非同期の区別は `mypy --strict` で静的に強制されます。

---

## nene2.config

### `AppSettings`

環境変数と `.env` から設定を読み込む Pydantic Settings クラス。

```python
from nene2.config import AppSettings

cfg = AppSettings()                                   # 環境変数 / .env から読み込み
cfg_test = AppSettings(throttle_enabled=False)        # テスト用オーバーライド
```

詳細は [設定リファレンス](configuration.md) を参照してください。

---

## nene2.middleware

### `ErrorHandlerMiddleware`

未処理の例外をすべてキャッチし、RFC 9457 Problem Details レスポンスに変換します。
ドメイン例外ハンドラーは `DomainExceptionHandlerProtocol` を実装して登録します。

```python
from starlette.responses import Response
from nene2.http import problem_details_response
from nene2.middleware import ErrorHandlerMiddleware
from nene2.middleware.domain_exception import DomainExceptionHandlerProtocol

class NoteNotFoundExceptionHandler:
    def handles(self, exc: Exception) -> bool:
        return isinstance(exc, NoteNotFoundException)

    def handle(self, exc: Exception) -> Response:
        assert isinstance(exc, NoteNotFoundException)
        return problem_details_response("not-found", "Not Found", 404, str(exc))

# 登録 — domain_handlers にリストで渡す:
app.add_middleware(
    ErrorHandlerMiddleware,
    debug=settings.app_debug,
    domain_handlers=[NoteNotFoundExceptionHandler()],
)
```

`DomainExceptionHandlerProtocol` には 2 つのメソッドが必要です:

| メソッド | シグネチャ | 目的 |
|---|---|---|
| `handles` | `(exc: Exception) -> bool` | このハンドラーが担当する例外なら `True` を返す |
| `handle` | `(exc: Exception) -> Response` | 例外を HTTP レスポンスに変換する |

### その他のミドルウェア

| クラス | モジュール | 役割 |
|---|---|---|
| `SecurityHeadersMiddleware` | `nene2.middleware.security_headers` | セキュリティヘッダー付与 |
| `RequestIdMiddleware` | `nene2.middleware.request_id` | X-Request-ID の生成・引き継ぎ |
| `RequestLoggingMiddleware` | `nene2.middleware.request_logging` | structlog リクエストロギング |
| `RequestSizeLimitMiddleware` | `nene2.middleware.request_size_limit` | ペイロードサイズ制限 |
| `ThrottleMiddleware` | `nene2.middleware.throttle` | IP ごとの固定ウィンドウ方式のレート制限 |

#### `add_middleware` 引数

Starlette はミドルウェアを**登録と逆の順序**で適用します。最後に登録したものが最外側のレイヤーになります。`ErrorHandlerMiddleware` を最初に登録すると最内側のレイヤーになり、ルートハンドラーで発生した未処理の例外をすべてキャッチできます。

| ミドルウェア | キーワード引数 | デフォルト |
|---|---|---|
| `ErrorHandlerMiddleware` | `debug: bool`, `domain_handlers: list[DomainExceptionHandlerProtocol] \| None` | `False`, `None` |
| `SecurityHeadersMiddleware`  | _（なし）_                                                                       | —                   |
| `RequestIdMiddleware`        | _（なし）_                                                                       | —                   |
| `RequestLoggingMiddleware`   | _（なし）_                                                                       | —                   |
| `RequestSizeLimitMiddleware` | `max_bytes: int` | `1_048_576` (1 MiB) |
| `ThrottleMiddleware` | `limit: int`, `window: int` | `60`, `60` |

`ThrottleMiddleware` には `enabled` フラグがありません。有効・無効を切り替えるには、登録処理を `if settings.throttle_enabled:` で囲みます。

> **注意 — `X-Forwarded-For` 偽装**: レート制限のキーは `X-Forwarded-For` ヘッダーの最初のエントリから生成されますが、クライアントがこのヘッダーを偽装することで制限を回避できます。本番環境では、信頼できるリバースプロキシ（nginx、Caddy、AWS ALB 等）の背後にアプリを配置し、リバースプロキシが `X-Forwarded-For` を上書きするよう設定してください。詳細は [ADR-0006](../../adr/0006-rate-limiting.md) を参照してください。

#### 完全な登録順（任意ミドルウェア含む）

```python
# 登録順: 最内側から最外側へ。Starlette は逆順に実行します（最後に登録したものが最外側）。
app.add_middleware(ErrorHandlerMiddleware, debug=settings.app_debug, domain_handlers=[...])
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RequestIdMiddleware)
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(RequestSizeLimitMiddleware, max_bytes=settings.max_body_size)
if settings.throttle_enabled:
    app.add_middleware(ThrottleMiddleware, limit=settings.throttle_limit, window=settings.throttle_window)
# Auth ミドルウェア — CORS より前に登録して CORS 層の内側に配置する
if settings.bearer_token_enabled:
    app.add_middleware(BearerTokenMiddleware, verifier=LocalTokenVerifier(settings.bearer_tokens))
if settings.api_key_enabled:
    app.add_middleware(ApiKeyAuthMiddleware, verifier=LocalTokenVerifier(settings.api_keys))
# CORS は最外側に配置 — 必ず最後に登録する。
# OPTIONS preflight リクエストは Auth チェックの前に CORSMiddleware に到達しなければならない。
# CORSMiddleware を Auth より前に登録すると、Auth が最外側になり preflight が 401 になる。
if settings.cors_enabled:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=settings.cors_allow_credentials,
        allow_methods=settings.cors_allow_methods,
        allow_headers=settings.cors_allow_headers,
    )
```

> **CORS + Auth ルール**: `CORSMiddleware` は Auth ミドルウェアの*後に*登録してください。
> Starlette の逆順ルールにより「最後に登録 = 最外側」となり、CORS が Auth をラップします。
> これによりブラウザの preflight（`OPTIONS`）リクエストが認証前に処理されます。

### `setup_middlewares()`

nene2 のミドルウェアスタック一式（任意の CORS を含む）を、正しい LIFO 順序で登録します。
カスタムミドルウェアが不要な場合は、手動で `add_middleware` を呼ぶよりこちらを推奨します。

```python
from nene2.middleware import setup_middlewares

setup_middlewares(
    app,
    debug=settings.app_debug,
    domain_handlers=[NoteNotFoundExceptionHandler()],
    throttle_limit=settings.throttle_limit if settings.throttle_enabled else None,
    max_request_bytes=settings.max_body_size,
    cors_allowed_origins=settings.cors_origins if settings.cors_enabled else None,
)
```

[ミドルウェアスタックのハウツー](../how-to/middleware-stack.md) を参照してください。

### `SimpleDomainHandler`

例外の型とステータスコードから `DomainExceptionHandlerProtocol` の実装を作るヘルパー。

### レート制限のストレージ

| シンボル | 役割 |
|---|---|
| `RateLimitStorageProtocol` | スロットルのカウンター用の差し替え可能なストレージ |
| `InMemoryRateLimitStorage` | デフォルトのプロセス内実装 |
| `ThrottleMiddleware` | 独自のバックエンドを使うための `storage=` を任意で受け取る |

---

## nene2.auth

### `LocalTokenVerifier`

`secrets.compare_digest` で静的トークンリストを検証します。

```python
from nene2.auth import LocalTokenVerifier

verifier = LocalTokenVerifier(["token-a", "token-b"])
verifier.verify("token-a")  # True
verifier.verify("wrong")    # False
```

### `TokenVerifierProtocol` / `TokenIssuerProtocol`

カスタム検証器・発行器の実装に使うプロトコル（JWT など）。

### `TokenVerificationException`

トークンが無効な場合に verifier から raise します。
`BearerTokenMiddleware` が自動的に `401 Unauthorized` に変換します。

### `CompositeAuthMiddleware`

複数の認証方式を併用するための、パスのプレフィックスごとのルール（例: `/api/*` は Bearer、`/internal/*` は API Key）。

```python
from nene2.auth import CompositeAuthMiddleware, CompositeAuthRule, bearer_check, api_key_check

app.add_middleware(
    CompositeAuthMiddleware,
    rules=[
        CompositeAuthRule(prefix="/api", check=bearer_check(verifier)),
        CompositeAuthRule(prefix="/internal", check=api_key_check(verifier)),
    ],
)
```

### `LocalTokenIssuer` / `LocalBearerJwtVerifier`

HMAC 署名付き Bearer Token の開発用ヘルパー（`src/example/` の保護ルートを参照）。

### `make_require_auth()`

認証ヘッダーがない場合に 401 Problem Details を返す、FastAPI `Depends()` のファクトリー。

---

## nene2.database

### `SqlAlchemyQueryExecutor`

SQLAlchemy Core のラッパー。パラメーター化クエリを実行します。

```python
from nene2.database import SqlAlchemyQueryExecutor

executor = SqlAlchemyQueryExecutor(engine)
rows = executor.fetch_all("SELECT * FROM notes WHERE id = :id", {"id": 1})
executor.write("INSERT INTO notes (title, body) VALUES (:t, :b)", {"t": "t", "b": "b"})
```

#### `write()` の戻り値

`write()` は `int` を返します。その意味は SQL の操作によって異なります:

| 操作 | 戻り値 |
|---|---|
| `AUTOINCREMENT` / `SERIAL` 付き `INSERT` | `lastrowid` — 新規行の主キー（常に > 0） |
| 自動採番の主キーがない `INSERT`、または複数行の `INSERT` | ドライバーによって異なります。この値に頼らないでください |
| `UPDATE` / `DELETE` | `rowcount` — 影響行数（0 は該当なし） |

複数行の `INSERT` では、SQLite は最後に生成された ID を、MySQL は最初に生成された ID を返します。挿入した行数を数えるには、戻り値を使わず、別のクエリを実行してください。

単一行の INSERT 後にエンティティを再構築するには、`lastrowid` を使います:

```python
new_id = executor.write("INSERT INTO notes (title) VALUES (:title)", {"title": "Hello"})
return Note(id=new_id, title="Hello")
```

UPDATE / DELETE で存在しない行を検出するには、`rowcount` を使います:

```python
affected = executor.write("UPDATE notes SET title=:title WHERE id=:id", {"title": t, "id": pk})
if affected == 0:
    raise NoteNotFoundException(pk)
```

### `SqlAlchemyTransactionManager`

トランザクションを管理します。手動の `begin/commit/rollback` より `transactional()` を推奨します。

```python
from nene2.database import SqlAlchemyTransactionManager

mgr = SqlAlchemyTransactionManager(engine)

result = mgr.transactional(
    lambda ex: ex.fetch_one("SELECT COUNT(*) AS cnt FROM notes")
)
```

#### `transactional()` とリポジトリパターンの組み合わせ（`_in_tx` パターン）

UseCase で複数の書き込みをアトミックに行う場合は、`executor` を引数で受け取る `_in_tx` サフィックス付きのメソッドをリポジトリインターフェースに定義します。UseCase は、`transactional()` のコールバックに渡された `executor` を各 `_in_tx` メソッドに渡します。

**リポジトリインターフェース:**

```python
from nene2.database import DatabaseQueryExecutorInterface
from abc import ABC, abstractmethod

class AccountRepositoryInterface(ABC):
    # 通常メソッド — self._executor を使う（自動コミット）
    @abstractmethod
    def find_by_id(self, account_id: int) -> Account | None: ...

    # _in_tx バリアント — transactional() コールバック内からのみ呼ぶ
    @abstractmethod
    def find_by_id_in_tx(
        self, executor: DatabaseQueryExecutorInterface, account_id: int
    ) -> Account | None: ...

    @abstractmethod
    def update_balance_in_tx(
        self, executor: DatabaseQueryExecutorInterface, account_id: int, delta: int
    ) -> None: ...
```

**UseCase（送金の例）:**

```python
from nene2.database import DatabaseQueryExecutorInterface, DatabaseTransactionManagerInterface

class TransferUseCase:
    def __init__(
        self,
        transaction_manager: DatabaseTransactionManagerInterface,
        account_repo: AccountRepositoryInterface,
        transfer_repo: TransferRepositoryInterface,
    ) -> None:
        self._tx = transaction_manager
        self._accounts = account_repo
        self._transfers = transfer_repo

    def execute(self, input_: TransferInput) -> Transfer:
        def _run(executor: DatabaseQueryExecutorInterface) -> Transfer:
            source = self._accounts.find_by_id_in_tx(executor, input_.from_account_id)
            if source is None:
                raise AccountNotFoundException(input_.from_account_id)
            if source.balance_cents < input_.amount_cents:
                raise InsufficientBalanceException(...)

            self._accounts.update_balance_in_tx(executor, input_.from_account_id, -input_.amount_cents)
            self._accounts.update_balance_in_tx(executor, input_.to_account_id, input_.amount_cents)
            return self._transfers.create_in_tx(executor, input_.from_account_id, input_.to_account_id, input_.amount_cents)

        return self._tx.transactional(_run)
```

`transactional()` は内部で `engine.begin()` を使用します — コールバック内で例外が発生した場合、自動的にロールバックされます。

**InMemory でのテスト:** `DatabaseTransactionManagerInterface` を、ノーオペレーションの executor を渡してコールバックを直接呼び出す形で実装します。InMemory リポジトリの `_in_tx` メソッドは executor を無視し、自身のインメモリストアを操作します。詳細なパターンと実装例は [sqlalchemy-repository.md](../how-to/sqlalchemy-repository.md) を参照してください。

### `DatabaseHealthCheck`

`HealthCheckProtocol` を実装し、DB 接続を確認して `HealthStatus` を返します。

```python
from nene2.database import DatabaseHealthCheck
from nene2.http import HealthStatus

health = DatabaseHealthCheck(executor)
status: HealthStatus = health.check()
# status.status → "ok" または "error"
# status.checks → {"database": "ok"} または {"database": "error"}
```

### `DatabaseConnectionException`

DB 接続不能時に `DatabaseHealthCheck` やリポジトリ操作から raise されます。

---

## nene2.mcp

### `LocalMcpServer`

FastMCP をラップして UseCase を MCP ツールとして登録します。

```python
from nene2.mcp import LocalMcpServer

server = LocalMcpServer("my-server", instructions="...")

@server.tool("List all notes.")
def list_notes(limit: int = 20, offset: int = 0) -> list[dict]: ...

server.run(transport="stdio")
```

### `HttpxMcpClient`

MCP ツールハンドラーから nene2 API を呼び出す HTTP クライアント。

```python
from nene2.mcp import HttpxMcpClient

client = HttpxMcpClient("bearer-token")
response = client.get("http://localhost:8080", "/notes")
response.is_successful()   # True
response.body              # str — 生のレスポンステキスト
response.status_code       # int
response.request_id()      # str | None — X-Request-ID ヘッダーの値
```

### `McpHttpResponse`

`HttpxMcpClient` メソッドの戻り値の型。

フィールド: `status_code: int`、`headers: dict[str, str]`、`body: str`（生のレスポンステキスト）。

メソッド:
- `is_successful() -> bool`（`200 ≤ status_code < 300` のとき `True`）
- `request_id() -> str | None` — `X-Request-ID` レスポンスヘッダーの値を返す（なければ `None`）

### `McpHttpClientProtocol`

カスタム MCP HTTP クライアントの構造的契約。`get()`・`post()`・`put()`・`delete()` で `McpHttpResponse` を返し、`has_authentication() -> bool` を実装します。

---

## nene2.log

### `setup_logging()`

structlog を初期化します。ConsoleRenderer（ローカル）と JSON（本番）を切り替えます。

```python
from nene2.log import setup_logging

setup_logging(app_env="production")  # JSON レンダラー
setup_logging(app_env="local")       # Console レンダラー
```

---

## nene2.validation

### `ValidationException` / `ValidationError`

HTTP 境界で `ValidationException` を raise すると、`422 Unprocessable Entity` が返されます。

```python
from nene2.validation.exceptions import ValidationError, ValidationException

errors = [ValidationError("body", "Body must not be empty.", "required")]
raise ValidationException(errors)
```

---

## nene2.cache

### `TtlCache[V]`

キーごとに TTL で失効する、スレッドセーフなインメモリキャッシュ。冪等性キー、短期間だけ保持する参照結果、レート制限の補助データなどに使います。

```python
from nene2.cache import TtlCache

cache: TtlCache[str] = TtlCache(ttl_seconds=60.0)
cache.set("key", "value")
cache.get("key")  # str | None
```

`app.state` への組み込みについては、[lifespan と app.state のハウツー](../how-to/lifespan-and-app-state.md) を参照してください。

---

## nene2.security

### `verify_hmac_signature()`

Webhook エンドポイント向けの、タイミング安全な HMAC 検証。

```python
from nene2.security import verify_hmac_signature

if not verify_hmac_signature(body, secret.get_secret_value(), signature_header):
    return problem_details_response("unauthorized", "Unauthorized", 401, "Invalid signature.")
```

[Webhook のハウツー](../how-to/webhook.md) を参照してください。
