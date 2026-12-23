# 1 つの UseCase、2 つのサーフェス（HTTP + MCP）

NENE2 の看板である **「LLM delivery ready」** とは、同じドメインロジックを、アプリ
向けの JSON HTTP API としても、LLM エージェント向けの
[MCP](https://modelcontextprotocol.io/) ツールとしても提供できる——サーフェスごとに
重複を書かず、一度書くだけ——という意味です。本ページはそれがリファレンスアプリで
どう実現されているかを示します。

## 共有される中核

ドメインロジックは FastAPI も SQLAlchemy も知らない **UseCase** クラスに置かれる
（[`src/example/note/use_case.py`](https://github.com/hideyukiMORI/nene2-python/blob/main/src/example/note/use_case.py)）。両サーフェス
は *同じ* UseCase を構築し `.execute()` を呼ぶ:

**HTTP** — [`src/example/note/handler.py`](https://github.com/hideyukiMORI/nene2-python/blob/main/src/example/note/handler.py):

```python
@router.post("", status_code=201, response_model=NoteResponse, summary="Create a note")
async def create_note(body: CreateNoteBody) -> NoteResponse:
    note = create_use_case.execute(CreateNoteInput(body.title, body.body))
    return NoteResponse(id=note.id, title=note.title, body=note.body)
```

ハンドラーは純粋に *parse → use-case → response* であり、ドメイン規則を持ちません。
長さ・非空のチェックは `CreateNoteInput`（後述）にあり、どのサーフェスから呼ばれても
成り立ちます。

**MCP** — [`src/example/mcp.py`](https://github.com/hideyukiMORI/nene2-python/blob/main/src/example/mcp.py):

```python
@server.tool("Create a new note.")
def create_note(title: str, body: str) -> dict:
    return asdict(note_create.execute(CreateNoteInput(title=title, body=body)))
```

同じ `CreateNoteUseCase`、同じ `CreateNoteInput`、同じリポジトリ——違うのは **端
（edge）** だけ。UseCase の `Input`/`Output` DTO が両サーフェスの契約そのものであり、
FastMCP は関数シグネチャからツールスキーマを、FastAPI は Pydantic ボディと
`response_model` から OpenAPI スキーマを導出します。

## これで得られるもの

- ドメインを **一度だけ**書いてテストし、アプリ（HTTP）にもエージェント（MCP）にも
  同じコードパスから届ける。
- UseCase で直したバグは **両サーフェスで同時に**直る。
- 新しいドメインは、UseCase をツールとして登録した時点でエージェントから利用できるようになる。`mcp.py`
  は Note / Tag / Comment の 15 ツールを追加の配線なしで公開している。

## 証明（主張ではなくテスト）

[`tests/example/test_http_mcp_parity.py`](https://github.com/hideyukiMORI/nene2-python/blob/main/tests/example/test_http_mcp_parity.py)
は HTTP アプリと MCP サーバーを **同一** の SQLite ストアに配線し、両サーフェスが
相互に置き換え可能であることを検証する:

- MCP の `create_note` ツールで作成したノートが `GET /examples/notes/{id}` で読める。
- HTTP の `POST /examples/notes` で作成したノートが MCP の `get_note` ツールで読める。
- どちらの書き込みも同じ 1 つのストアに保存される。

このリグレッションテストがその保証を守る——両サーフェスが乖離すれば CI が
落ちます。

## 共有するもの・しないもの

境界線は **ドメイン規則 か 転送機構 か**。ノートに「どう届いたかにかかわらず」成り立つ
べきことは UseCase の Input DTO に置かれ、両サーフェスで強制されます。プロトコルの
つなぎ込みの処理は端に留めます。

| 関心事 | 置き場所 | MCP と共有？ |
|---|---|---|
| 長さ上限（`max_length`）・非空 | `use_case.py` の `CreateNoteInput.__post_init__` | **する** |
| 作成/取得/更新/削除ロジック・not-found の扱い | UseCase + エンティティ | **する** |
| リクエストパース・引数の形/型 | Pydantic ボディ（HTTP）/ FastMCP シグネチャ（MCP） | 各サーフェス固有 |
| 認証・CORS・スロットリング | `app.py` のミドルウェア | しない |
| ページネーションパース・RFC 9457 エラー整形 | HTTP 層 | しない |

HTTP の `CreateNoteBody` は同じ `MAX_NOTE_TITLE_LENGTH` 定数を使って `max_length` を揃えている
——上限は一度だけ宣言され、OpenAPI に文書化され、*かつ* MCP 経路のためにドメインで
強制されます。

これが **API-first / 薄い HTTP 層** の原則の実践です。端が各プロトコルに適合し、
中核がドメインを保持します。実装者が従うべき実践的なルール:

> **両**サーフェスで成り立つべきルールは、ハンドラーではなく UseCase かエンティティに
> 置くこと。HTTP ハンドラーにしかないチェックは MCP ツールを守りません。（長さ・非空の
> チェックを Input DTO に移したのはまさにこのため——パリティテスト参照。）

## 関連

- [設計思想 → LLM Delivery Ready](design-philosophy.md)
- [アーキテクチャ概要](architecture.md)
- [ADR 0011 — MCP をコア依存とする](../../adr/0011-mcp-as-core-dependency.md)
- [MCP サーバーのセットアップ手順](../howto/mcp-setup.md)
