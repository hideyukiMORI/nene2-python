# テストを実行する

## 基本コマンド

```bash
# 全テストを実行（カバレッジ付き）
uv run pytest

# 失敗時の詳細表示
uv run pytest --tb=short -v

# 特定のファイルだけ実行
uv run pytest tests/example/note/

# カバレッジ HTML レポートを生成
uv run pytest --cov=src --cov-report=html
# → htmlcov/index.html をブラウザで開く
```

## テスト構造

```
tests/
  nene2/              フレームワークコアのユニットテスト
    use_case/         UseCaseProtocol 準拠テスト
    auth/             認証ミドルウェアとベリファイアー
    database/         TransactionManager テスト
    mcp/              McpHttpClient テスト
    middleware/       各ミドルウェアのユニットテスト
  example/
    note/             Note ドメインテスト
      test_list_notes.py          UseCase ユニットテスト
      test_note_repository.py     Repository 契約テスト
      test_async_note_use_case.py 非同期 UseCase テスト
    comment/
      test_comment_use_case.py    UseCase ユニットテスト（DB なし）
      test_comment_repository.py  InMemory + SQLAlchemy の契約テスト
      test_comment_http.py        HTTP 統合テスト（TestClient）
```

## テストの種類

### UseCase ユニットテスト

DB も HTTP も使わず、InMemory リポジトリを使用。最も高速。

```python
def test_create_note() -> None:
    repo = InMemoryNoteRepository()
    note = CreateNoteUseCase(repo).execute(CreateNoteInput(title="t", body="b"))
    assert note.title == "t"
```

### Repository 契約テスト

`@pytest.fixture(params=["inmemory", "sqlalchemy"])` で 2 実装を同一テストで検証。

```python
@pytest.fixture(params=["inmemory", "sqlalchemy"])
def repo(request): ...

def test_save_and_find(repo) -> None:
    note = repo.save("title", "body")
    assert repo.find_by_id(note.id) == note
```

### HTTP 統合テスト

FastAPI `TestClient` 経由。HTTP からリポジトリまでのスタック全体を検証。

```python
def test_create_note_returns_201() -> None:
    client = TestClient(create_app(AppSettings(throttle_enabled=False)))
    response = client.post("/notes", json={"title": "t", "body": "b"})
    assert response.status_code == 201
```

### 非同期テスト

`pyproject.toml` で `asyncio_mode = "auto"` を設定済みのため、`async def test_*` がそのまま動きます。

```python
async def test_async_list_notes() -> None:
    repo = InMemoryNoteRepository()
    result = await AsyncListNotesUseCase(repo).execute(ListNotesInput(limit=10, offset=0))
    assert result.total == 0
```

## 統合テストでのインメモリ SQLite

`SqlAlchemyQueryExecutor` や `SqlAlchemyTransactionManager` をインメモリの SQLite データベースで使うときは、必ず `poolclass=StaticPool` を渡してください。渡さないと、SQLAlchemy が新しい物理接続を開き、その接続からは空のデータベースしか見えないことがあります。

```python
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
```

`StaticPool` は、すべての論理接続が同じ SQLite 接続を共有することを保証します。そのため、ある操作で作成したテーブルが次の操作からも見えます。

**SQLite の外部キー制約**: SQLite はデフォルトで外部キー制約を無効にしています。エンジンを作成した直後に `PRAGMA foreign_keys=ON` で有効にしてください。

```python
from sqlalchemy import text

with engine.begin() as conn:
    conn.execute(text("PRAGMA foreign_keys=ON"))
```

`StaticPool` では、1 回の呼び出しが唯一の共有接続に適用されるため、以降のすべての操作で外部キー制約が適用されます。

## caplog で structlog の出力をキャプチャする

`conftest.py` のモジュールレベルで `configure_for_testing()` を呼び出すと、structlog の出力が標準ライブラリの logging を経由するようになり、pytest の `caplog` フィクスチャでキャプチャできます。

```python
# conftest.py
from nene2.log import configure_for_testing
configure_for_testing()
```

テストでは、メッセージ文字列に対してアサーションを書きます。

```python
def test_handler_logs(caplog: pytest.LogCaptureFixture) -> None:
    client = TestClient(create_app())
    client.post("/api/echo", json={"message": "hello"})
    assert any("processing echo" in r.message for r in caplog.records)
```

**注意**: `caplog.records` が返すのは標準ライブラリの `LogRecord` オブジェクトです。`structlog.contextvars.bind_contextvars()` でバインドしたフィールド（`request_id` など）には `record.request_id` のように直接アクセスできず、フォーマット済みのメッセージ文字列の一部として現れます。

## TestClient の HTTP メソッドと json パラメーター

`TestClient` の `.get()`、`.post()`、`.put()`、`.patch()` は `json=` パラメーターを受け付けますが、
`.delete()` は受け付けません（`TypeError` が発生します）。DELETE でボディを送るには `.request()` を使います。

```python
# ✅ GET/POST/PUT/PATCH は json= を受け付ける
r = client.post("/items", json={"name": "Alice"})
r = client.put("/items/1", json={"name": "Bob"})

# ❌ DELETE は json= を受け付けない
r = client.delete("/items/bulk", json={"ids": [1, 2]})  # TypeError

# ✅ DELETE でボディを送るには request() を使う
r = client.request("DELETE", "/items/bulk", json={"ids": [1, 2]})
```

**設計上の注意**: RFC 9110 は、DELETE でリクエストボディを送ることを推奨していません（無視するサーバーもあります）。一括削除では、代替として `POST /items/bulk-delete` パターンも検討してください。

---

## カバレッジ要件

| 対象 | 目標 |
|---|---|
| 全体 | 80% 以上（CI で `pytest --cov-fail-under=80` により強制） |
| UseCase / Domain | 90% 以上（CI で `example/*/use_case.py`、`entity.py`、`async_use_case.py` に対して強制） |

現在のベースライン: **466 テスト**、全体のカバレッジは約 93%。

## 静的解析

```bash
uv run mypy src/          # 型チェック（strict）
uv run ruff check src/ tests/    # リント
uv run ruff format --check src/ tests/  # フォーマットチェック
uv run pip-audit --ignore-vuln PYSEC-2025-183  # 依存関係スキャン（CI と同じ）
```

CI は **Python 3.12 と 3.14** で実行されます（`.github/workflows/ci.yml` を参照）。
