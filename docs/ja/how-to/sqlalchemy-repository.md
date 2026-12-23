# SQLAlchemy リポジトリを実装する

`SqlAlchemyQueryExecutor` を使う `SqlAlchemyXxxRepository` の実装パターンを示します。
ORM も特別な仕掛けも使わず、生 SQL で永続化します。

## 前提条件

- ドメインのスキャフォールド（`entity.py`, `repository.py`, `use_case.py`, `handler.py`）が完成している
- `AppSettings` を使う nene2 アプリが、`DB_ADAPTER=sqlite`（または `mysql` / `pgsql`）で動作している

---

## 1. `sqlalchemy_repository.py` を作る

### スキーマヘルパー

ファイルの先頭に `ensure_schema()` を定義します。
アプリ起動時に `create_app()` から一度だけ呼びます。

```python
from nene2.database import DatabaseQueryExecutorInterface

def ensure_schema(executor: DatabaseQueryExecutorInterface) -> None:
    executor.write(
        """
        CREATE TABLE IF NOT EXISTS books (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            title          TEXT    NOT NULL,
            author         TEXT    NOT NULL,
            isbn           TEXT    NOT NULL,
            published_year INTEGER NOT NULL
        )
        """
    )
```

> `ensure_schema()` は（別ファイルの `schema.py` ではなく）`sqlalchemy_repository.py` に置きます。
> これにより、スキーマ定義がそのテーブルを所有するリポジトリのすぐそばにまとまります。
> 複数ドメインのアプリでも、共有のスキーマファイルは作らず、ドメインごとに `ensure_schema()` を 1 つ用意し、
> すべて `create_app()` から呼び出します。

### row → エンティティ 変換ヘルパー

`fetch_one()` / `fetch_all()` の戻り値は `dict[str, Any]` です。
プライベートな静的メソッドに変換ロジックを集約することで、
各クエリメソッドをシンプルに保てます。

```python
from typing import Any
from .entity import Book
from .repository import BookRepositoryInterface

class SqlAlchemyBookRepository(BookRepositoryInterface):
    def __init__(self, executor: DatabaseQueryExecutorInterface) -> None:
        self._executor = executor

    @staticmethod
    def _to_book(row: dict[str, Any]) -> Book:
        return Book(
            id=row["id"],
            title=row["title"],
            author=row["author"],
            isbn=row["isbn"],
            published_year=row["published_year"],
        )
```

> `dict[str, object]` ではなく `dict[str, Any]` を使ってください。
> `fetch_one()` / `fetch_all()` は `dict[str, Any]` を返すため、`row["id"]` は `Any` になり、
> `mypy --strict` でもキャストなしで `int` に代入できます。
> `dict[str, object]` にすると `# type: ignore[call-overload]` が必要になり、
> さらに `unused-ignore` エラーも発生します。

### 完全な実装例

```python
class SqlAlchemyBookRepository(BookRepositoryInterface):
    def __init__(self, executor: DatabaseQueryExecutorInterface) -> None:
        self._executor = executor

    def find_all(self, limit: int, offset: int) -> list[Book]:
        rows = self._executor.fetch_all(
            "SELECT id, title, author, isbn, published_year FROM books "
            "ORDER BY id LIMIT :limit OFFSET :offset",
            {"limit": limit, "offset": offset},
        )
        return [self._to_book(row) for row in rows]

    def count_all(self) -> int:
        row = self._executor.fetch_one("SELECT COUNT(*) AS cnt FROM books")
        return int(row["cnt"]) if row else 0

    def find_by_id(self, book_id: int) -> Book | None:
        row = self._executor.fetch_one(
            "SELECT id, title, author, isbn, published_year FROM books WHERE id = :id",
            {"id": book_id},
        )
        return self._to_book(row) if row else None

    def save(self, book: Book) -> Book:
        new_id = self._executor.write(
            "INSERT INTO books (title, author, isbn, published_year) "
            "VALUES (:title, :author, :isbn, :published_year)",
            {"title": book.title, "author": book.author,
             "isbn": book.isbn, "published_year": book.published_year},
        )
        return Book(id=new_id, title=book.title, author=book.author,
                    isbn=book.isbn, published_year=book.published_year)

    def update(self, book: Book) -> Book:
        self._executor.write(
            "UPDATE books SET title=:title, author=:author, isbn=:isbn, "
            "published_year=:published_year WHERE id=:id",
            {"title": book.title, "author": book.author,
             "isbn": book.isbn, "published_year": book.published_year, "id": book.id},
        )
        return book

    def delete(self, book_id: int) -> None:
        self._executor.write("DELETE FROM books WHERE id = :id", {"id": book_id})

    @staticmethod
    def _to_book(row: dict[str, Any]) -> Book:
        return Book(
            id=row["id"],
            title=row["title"],
            author=row["author"],
            isbn=row["isbn"],
            published_year=row["published_year"],
        )
```

---

## 2. `create_app()` に組み込む

```python
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from nene2.config import AppSettings
from nene2.database import SqlAlchemyQueryExecutor

from bookshelf.repository import BookRepositoryInterface, InMemoryBookRepository
from bookshelf.sqlalchemy_repository import SqlAlchemyBookRepository, ensure_schema


def _build_repository(cfg: AppSettings) -> BookRepositoryInterface:
    if cfg.db_adapter == "sqlite":
        is_memory = cfg.db_name == ":memory:"
        engine = create_engine(
            cfg.db_url,
            connect_args={"check_same_thread": False},
            poolclass=StaticPool if is_memory else None,
        )
        executor = SqlAlchemyQueryExecutor(engine)
        ensure_schema(executor)          # 初回起動時にテーブルを作成
        return SqlAlchemyBookRepository(executor)
    return InMemoryBookRepository()      # テスト・ローカル開発用フォールバック
```

> if/else の分岐は、インターフェース型を返す `_build_repository()` のようなヘルパー関数に
> まとめてください。`create_app()` の if/else ブロックの前で `repo: BookRepositoryInterface` を
> 宣言するよりも、すっきりします。どちらの方法でも `mypy --strict` は通りますが、
> ヘルパーを使うほうが `create_app()` を読みやすく保てます。
>
> 分岐をインラインで書く場合は、先に型を宣言します:
> ```python
> repo: BookRepositoryInterface
> if cfg.db_adapter == "sqlite":
>     repo = SqlAlchemyBookRepository(executor)
> else:
>     repo = InMemoryBookRepository()
> ```

> `StaticPool` は SQLite インメモリ DB（`DB_NAME=:memory:`）で必須です。
> 複数コネクションが開くと各コネクションが別々の空 DB を見てしまうため、
> `StaticPool` で接続を 1 本に固定します。ファイルベース SQLite や他のアダプターには不要です。

---

## 3. `write()` の戻り値

`executor.write()` の戻り値は次のとおりです:

| 操作 | 戻り値 |
|---|---|
| `INSERT` | `lastrowid` — 新規行に自動採番された整数の主キー |
| `UPDATE` / `DELETE` | `rowcount` — 影響を受けた行数（0 件なら `0`） |

INSERT 後にエンティティを再構築するには、`lastrowid` を使います:

```python
new_id = self._executor.write("INSERT INTO ...", {...})
return Book(id=new_id, ...)
```

UPDATE / DELETE で存在しない行を検出するには、`rowcount` を使います:

```python
affected = self._executor.write("UPDATE books SET ... WHERE id = :id", {"id": book_id})
if affected == 0:
    raise BookNotFoundException(book_id)
```

> SQLite、MySQL、PostgreSQL では、単一行の INSERT の `lastrowid` は必ず正の `int` になります。
> 複数行の INSERT や、テーブルに `AUTOINCREMENT` / `SERIAL` カラムがない場合は、
> 行 ID として信頼できません。ID が必要な場合は、こうしたパターンを避けてください。PostgreSQL は `lastrowid` を公開しないため、値は `lastval()` から取得します。

---

## 4. `datetime` フィールドを持つエンティティ

エンティティの `created_at: datetime` フィールドの値を DB 側の `DEFAULT CURRENT_TIMESTAMP` で
生成する場合は、`nene2.database` の `parse_db_datetime()` を使います。

### 必要な理由

SQLite は `CURRENT_TIMESTAMP` を Python の `datetime` オブジェクトではなく、
**ただの文字列**（`"2026-05-20 12:34:56"`）として保存します。`datetime.fromisoformat()` でこの文字列を
パースできますが、返されるのは **naive** な datetime（タイムゾーンなし）なので、JSON レスポンスに
曖昧なタイムスタンプが出てしまいます。`parse_db_datetime()` は、次の 3 つのケースをすべて透過的に処理します:

| ドライバー | 元の値 | `parse_db_datetime()` の適用後 |
|---|---|---|
| SQLite | `"2026-05-20 12:34:56"` (str) | `datetime(…, tzinfo=UTC)` |
| MySQL/PostgreSQL | naive な `datetime` オブジェクト | `datetime(…, tzinfo=UTC)` |
| MySQL/PostgreSQL | aware な `datetime` オブジェクト | 変更なし |

### スキーマ

```python
"created_at DATETIME DEFAULT CURRENT_TIMESTAMP"
```

### INSERT 後に SELECT するパターン

`write()` で得られるのは `lastrowid` だけで、DB が生成した `created_at` は返りません。
もう一度 `fetch_one()` を呼んで、行全体を取得します:

```python
from datetime import datetime
from typing import Any

from nene2.database import DatabaseQueryExecutorInterface, parse_db_datetime

from .entity import Post

def _to_post(row: dict[str, Any]) -> Post:
    return Post(
        id=row["id"],
        title=row["title"],
        body=row["body"],
        created_at=parse_db_datetime(row["created_at"]),
    )

class SqlAlchemyPostRepository(PostRepositoryInterface):
    def save(self, title: str, body: str) -> Post:
        new_id = self._executor.write(
            "INSERT INTO posts (title, body) VALUES (:title, :body)",
            {"title": title, "body": body},
        )
        row = self._executor.fetch_one(
            "SELECT id, title, body, created_at FROM posts WHERE id = :id",
            {"id": new_id},
        )
        if row is None:
            raise RuntimeError(f"Row {new_id} not found after INSERT into posts")
        return _to_post(row)
```

> `if row is None: raise RuntimeError(...)` のガードが必要なのは、`fetch_one()` が
> `dict | None` を返すためです。INSERT の直後に行が実際に `None` になることはなく、
> このガードは型チェッカーを満たすためのものです。`assert` より `RuntimeError` を使ってください。`assert` は
> `python -O` で取り除かれるうえ、テスト以外のコードでは ruff の S101 ルールで指摘されます。

### datetime を扱う InMemory リポジトリ

`InMemoryXxxRepository` では、タイムスタンプを Python 側で生成します:

```python
from datetime import datetime, timezone

def save(self, title: str, body: str) -> Post:
    now = datetime.now(timezone.utc)
    post = Post(id=self._next_id, title=title, body=body, created_at=now)
    self._store[self._next_id] = post
    self._next_id += 1
    return post
```

### JSON シリアライズ

UTC の aware な datetime に対する `datetime.isoformat()` の結果は `"2026-05-20T12:34:56+00:00"` です。
レスポンスの dict では文字列として返します:

```python
def _post_dict(post: Post) -> dict[str, object]:
    return {
        "id": post.id,
        "title": post.title,
        "body": post.body,
        "created_at": post.created_at.isoformat(),   # "2026-05-20T12:34:56+00:00"
    }
```

---

## 5. ネストしたリソース — DELETE での所有関係の検証

リソースが親の下にネストしている場合（例: `DELETE /posts/{post_id}/comments/{comment_id}`）は、
子がその親に属していることを、DB だけに任せず必ず UseCase で検証してください。

### 誤り — `post_id` を無視している

```python
# ハンドラー
@router.delete("/posts/{post_id}/comments/{comment_id}", status_code=204)
async def delete_comment(post_id: int, comment_id: int) -> None:
    delete_use_case.execute(DeleteCommentInput(comment_id))  # post_id が使われていない！
```

これでは、コメント 5 が投稿 2 に属していても、`DELETE /posts/1/comments/5` で削除できてしまいます。

### 正しい例 — UseCase で所有関係を検証する

```python
# use_case.py
@dataclass(frozen=True, slots=True)
class DeleteCommentInput:
    post_id: int
    comment_id: int

class DeleteCommentUseCase:
    def execute(self, input_: DeleteCommentInput) -> None:
        comment = self._repository.find_by_id(input_.comment_id)
        if comment is None or comment.post_id != input_.post_id:
            raise CommentNotFoundException(input_.comment_id)
        self._repository.delete(input_.comment_id)

# ハンドラー
@router.delete("/posts/{post_id}/comments/{comment_id}", status_code=204)
async def delete_comment(post_id: int, comment_id: int) -> None:
    delete_use_case.execute(DeleteCommentInput(post_id, comment_id))
```

> ネストしたリソースの GET と PUT にも同じパターンを適用します。
> 必ず `post_id` を UseCase に渡し、`comment.post_id == input_.post_id` を検証してください。

---

## 6. テストでは `InMemoryXxxRepository` を使う

DB のモックは禁止です。UseCase のユニットテストはインメモリ実装を使います。

```python
from bookshelf.repository import InMemoryBookRepository
from bookshelf.use_case import CreateBookUseCase, CreateBookInput

def test_create_book() -> None:
    repo = InMemoryBookRepository()
    use_case = CreateBookUseCase(repo)
    book = use_case.execute(CreateBookInput(
        title="Clean Code", author="Robert C. Martin",
        isbn="978-0132350884", published_year=2008,
    ))
    assert book.id == 1
    assert book.title == "Clean Code"
```

SQLAlchemy リポジトリ自体のテストにはインメモリ SQLite エンジンを使います。

```python
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from nene2.database import SqlAlchemyQueryExecutor
from bookshelf.sqlalchemy_repository import SqlAlchemyBookRepository, ensure_schema

def _make_repo() -> SqlAlchemyBookRepository:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    executor = SqlAlchemyQueryExecutor(engine)
    ensure_schema(executor)
    return SqlAlchemyBookRepository(executor)
```

---

## 7. `transactional()` を使った複数書き込みのアトミックな実行

複数テーブルへの書き込みをアトミックに行う UseCase では、`SqlAlchemyTransactionManager.transactional()` と `_in_tx` リポジトリメソッドを組み合わせます。

### インターフェースに `_in_tx` メソッドを定義する

`transactional()` コールバック内からのみ呼ぶ専用メソッドを用意します。このメソッドは `executor` を明示的な引数として受け取ります。

```python
from nene2.database import DatabaseQueryExecutorInterface
from abc import ABC, abstractmethod

class AccountRepositoryInterface(ABC):
    @abstractmethod
    def find_by_id(self, account_id: int) -> Account | None: ...

    # _in_tx バリアント — transactional() コールバック内からのみ呼ぶ
    @abstractmethod
    def find_by_id_in_tx(
        self, executor: DatabaseQueryExecutorInterface, account_id: int
    ) -> Account | None: ...

    @abstractmethod
    def update_balance_in_tx(
        self, executor: DatabaseQueryExecutorInterface, account_id: int, delta_cents: int
    ) -> None: ...
```

### SQLAlchemy リポジトリで `_in_tx` を実装する

`_in_tx` メソッドは `self._executor` の代わりに渡された `executor` を使うため、同じ接続を共有し、同じトランザクションに参加します。

```python
class SqlAlchemyAccountRepository(AccountRepositoryInterface):
    def __init__(self, executor: SqlAlchemyQueryExecutor) -> None:
        self._executor = executor

    def find_by_id(self, account_id: int) -> Account | None:
        row = self._executor.fetch_one(
            "SELECT id, name, balance_cents FROM accounts WHERE id = :id",
            {"id": account_id},
        )
        return self._to_entity(row) if row else None

    def find_by_id_in_tx(
        self, executor: DatabaseQueryExecutorInterface, account_id: int
    ) -> Account | None:
        row = executor.fetch_one(
            "SELECT id, name, balance_cents FROM accounts WHERE id = :id",
            {"id": account_id},
        )
        return self._to_entity(row) if row else None

    def update_balance_in_tx(
        self, executor: DatabaseQueryExecutorInterface, account_id: int, delta_cents: int
    ) -> None:
        executor.write(
            "UPDATE accounts SET balance_cents = balance_cents + :delta WHERE id = :id",
            {"delta": delta_cents, "id": account_id},
        )
```

### UseCase に `SqlAlchemyTransactionManager` を配線する

```python
from nene2.database import SqlAlchemyTransactionManager

engine = create_engine(cfg.db_url, connect_args={"check_same_thread": False})
transaction_manager = SqlAlchemyTransactionManager(engine)

transfer_use_case = TransferUseCase(transaction_manager, account_repo, transfer_repo)
```

### InMemory 版でのユニットテスト

InMemory 実装は executor を無視してインメモリストアに直接書き込みます。`InMemoryTransactionManager` はコールバックをノーオペレーションの executor で即座に呼び出します。

```python
from nene2.database import DatabaseQueryExecutorInterface, DatabaseTransactionManagerInterface
from collections.abc import Callable

class InMemoryAccountRepository(AccountRepositoryInterface):
    def find_by_id_in_tx(
        self, executor: DatabaseQueryExecutorInterface, account_id: int
    ) -> Account | None:
        return self._accounts.get(account_id)

    def update_balance_in_tx(
        self, executor: DatabaseQueryExecutorInterface, account_id: int, delta_cents: int
    ) -> None:
        account = self._accounts[account_id]
        self._accounts[account_id] = Account(
            id=account.id, name=account.name, balance_cents=account.balance_cents + delta_cents
        )

class _NoOpExecutor(DatabaseQueryExecutorInterface):
    def fetch_all(self, sql: str, params: dict[str, object] | None = None) -> list[dict[str, object]]:
        return []
    def fetch_one(self, sql: str, params: dict[str, object] | None = None) -> dict[str, object] | None:
        return None
    def write(self, sql: str, params: dict[str, object] | None = None) -> int:
        return 0

class InMemoryTransactionManager(DatabaseTransactionManagerInterface):
    def transactional[T](self, callback: Callable[[DatabaseQueryExecutorInterface], T]) -> T:
        return callback(_NoOpExecutor())
    def begin(self) -> None: pass
    def commit(self) -> None: pass
    def rollback(self) -> None: pass
```

> **例外発生時のロールバック**: `SqlAlchemyTransactionManager.transactional()` は `engine.begin()` を使用します。コールバック内で例外が発生すると自動的にロールバックされます。ドメイン例外（`AccountNotFoundException` 等）はロールバック後に通常どおり伝播します。

---

## 8. MySQL 8 を使う

### 必要なパッケージ

MySQL 8 は、デフォルトで `caching_sha2_password` 認証を使います。
`pymysql` と `cryptography` の**両方**をインストールしてください。`cryptography` がないと、
`Authentication plugin 'caching_sha2_password' is not supported` というエラーで接続に失敗します。

```bash
uv add pymysql cryptography
```

### 接続 URL

```python
url = f"mysql+pymysql://{user}:{password}@{host}:{port}/{name}"
engine = create_engine(url, pool_pre_ping=True)
```

MySQL では `pool_pre_ping=True` を推奨します。使用前に接続を確認するため、
サーバーの `wait_timeout` が過ぎて無効になった接続にも対処できます。

### ヘルスチェック

`DatabaseHealthCheck` に渡すのは engine そのものではなく、**`SqlAlchemyQueryExecutor`** です:

```python
from nene2.database import DatabaseHealthCheck, SqlAlchemyQueryExecutor

executor = SqlAlchemyQueryExecutor(engine)
health = DatabaseHealthCheck(executor)   # ← engine ではなく executor

app.add_api_route("/health", health.check, methods=["GET"])
```

### `CURRENT_TIMESTAMP` の型の違い

`CURRENT_TIMESTAMP` は、SQLite では `str`、MySQL では naive な `datetime` オブジェクトとして返ります。
`_to_entity()` で `parse_db_datetime()` を使うと、どちらも透過的に扱えます:

```python
from nene2.database import parse_db_datetime

def _to_entity(row: dict[str, Any]) -> Product:
    return Product(
        id=int(row["id"]),
        created_at=parse_db_datetime(row["created_at"]),  # SQLite と MySQL の両方で動作
    )
```

### Docker Compose の例

```yaml
services:
  mysql:
    image: mysql:8.0
    environment:
      MYSQL_ROOT_PASSWORD: rootpass
      MYSQL_DATABASE: mydb
      MYSQL_USER: appuser
      MYSQL_PASSWORD: apppass
    ports:
      - "3310:3306"
    healthcheck:
      test: ["CMD", "mysqladmin", "ping", "-h", "localhost", "-uappuser", "-papppass"]
      interval: 5s
      timeout: 5s
      retries: 10

  app:
    build: .
    depends_on:
      mysql:
        condition: service_healthy
```
