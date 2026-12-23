# MCP セットアップガイド — Claude Desktop 連携

## 概要

`example/mcp.py` は Note・Tag・Comment の全 UseCase（15 ツール）を MCP ツールとして公開します。
Claude Desktop や `claude` CLI から直接 CRUD 操作が可能になります。

## 前提条件

- `uv sync` 完了済み
- Python 3.12+ 環境

## Claude Desktop への設定

`claude_desktop_config.json` のパス:

| OS | パス |
|---|---|
| macOS | `~/Library/Application Support/Claude/claude_desktop_config.json` |
| Windows | `%APPDATA%\Claude\claude_desktop_config.json` |

### macOS / Linux（ネイティブ）

```json
{
  "mcpServers": {
    "nene2-example": {
      "command": "uv",
      "args": [
        "--directory",
        "/path/to/nene2-python",
        "run",
        "python",
        "-m",
        "example.mcp"
      ],
      "env": {
        "DB_ADAPTER": "sqlite",
        "DB_NAME": "/path/to/nene2-python/data/nene2.db"
      }
    }
  }
}
```

`/path/to/nene2-python` をリポジトリの絶対パスに変更してください。

### Windows + WSL2

Claude Desktop は Windows で動作しますが、プロジェクトは WSL2 内にあります。
`wsl` コマンドでブリッジします:

```json
{
  "mcpServers": {
    "nene2-example": {
      "command": "wsl",
      "args": [
        "-e", "bash", "-c",
        "cd /home/<user>/nene2-python && PYTHONPATH=src uv run python -m example.mcp"
      ],
      "env": {
        "DB_ADAPTER": "sqlite",
        "DB_NAME": "/home/<user>/nene2-python/data/nene2.db",
        "WSLENV": "DB_ADAPTER:DB_NAME"
      }
    }
  }
}
```

> パスはすべて、Windows のパスではなく **WSL の Linux パス**（例: `/home/user/...`）で指定します。
> `DB_NAME` も Linux パスにすることで、SQLite ファイルが WSL 内に作成されます。
> `WSLENV` は、`wsl` が WSL 内に渡す変数の一覧です。これがないと、`DB_ADAPTER` と `DB_NAME` はサーバーに届きません。

`uv add git+...` でインストールした外部プロジェクト（nene2-python リポジトリ自体ではないもの）の場合:

```json
{
  "mcpServers": {
    "myapp": {
      "command": "wsl",
      "args": [
        "-e", "bash", "-c",
        "cd /home/<user>/my-project && PYTHONPATH=src uv run python -m mcp_server"
      ]
    }
  }
}
```

## 利用可能なツール

| ツール | 説明 |
|---|---|
| `list_notes` | Note 一覧取得（ページネーション付き） |
| `get_note` | ID 指定で Note を取得 |
| `create_note` | Note を作成 |
| `update_note` | Note を更新 |
| `delete_note` | Note を削除 |
| `list_tags` | Tag 一覧取得 |
| `get_tag` | ID 指定で Tag を取得 |
| `create_tag` | Tag を作成 |
| `update_tag` | Tag を更新 |
| `delete_tag` | Tag を削除 |
| `list_comments` | Note に紐づくコメント一覧 |
| `get_comment` | ID 指定でコメントを取得 |
| `create_comment` | Note にコメントを作成 |
| `update_comment` | コメントを更新 |
| `delete_comment` | コメントを削除 |

## CLI での起動

```bash
uv run python -m example.mcp
```

サーバーは stdin/stdout（stdio トランスポート）で待ち受けます。これは MCP の標準的な方式です。

## カスタムトランスポート

```python
from example.mcp import create_mcp_server

server = create_mcp_server()
server.run(transport="sse")          # Server-Sent Events
server.run(transport="streamable-http")  # HTTP ストリーミング
```

---

## MCP サーバーと HTTP API でデータを共有する

MCP サーバーは HTTP API とは**別プロセス**として起動します。
`InMemoryXxxRepository` はプロセスごとに独立したストアを持つため、
MCP で書き込んだデータは HTTP API からは見えません（逆も同様）。

データを共有するには、両者が同じ永続化 DB ファイルを参照するように設定します。

**HTTP API の `.env`**:

```dotenv
DB_ADAPTER=sqlite
DB_NAME=/absolute/path/to/shared.db
```

**Claude Desktop の `claude_desktop_config.json`**:

```json
"env": {
  "DB_ADAPTER": "sqlite",
  "DB_NAME": "/absolute/path/to/shared.db"
}
```

両プロセスが SQLAlchemy 経由で同じ SQLite ファイルを開きます。
SQLite の WAL モードは、負荷が軽ければ同時読み取りを安全に処理します。

> 高並列のプロダクション環境では MySQL や PostgreSQL を推奨します。
