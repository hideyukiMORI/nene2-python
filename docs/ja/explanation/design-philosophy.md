# 設計思想と PHP NENE2 との対応

## NENE2 の設計原則

nene2-python は PHP 版 NENE2 と同一の設計思想を持ちます。

### API First

JSON API の契約と OpenAPI スキーマを、DB スキーマより先に定義します。静的な `openapi.yaml` は `uv run python src/scripts/export_openapi.py` でいつでも書き出せます。

### 薄い HTTP 層

HTTP Handler はビジネスロジックを持ちません。**parse → use-case → response** の 3 ステップだけです。ドメインルールは UseCase に集約されます。

### AI-readable

明示的なディレクトリ構造、小さなクラス（150 行以下）、型付きの境界により、LLM がコードベースを迷わずたどり、安心して変更できます。

### Security First

セキュリティは後付けではなく、設計上の制約です。
- Pydantic による HTTP 境界の全入力バリデーション
- パラメーター化クエリのみ（SQL インジェクション防止）
- `secrets.compare_digest` によるタイミング安全なトークン比較
- すべてのレスポンスにミドルウェアでセキュリティヘッダーを付与

### LLM Delivery Ready

UseCase は HTTP・DB から独立しているため、MCP ツールとして直接再利用できます。`src/example/mcp.py` はその実証で、追加の配線なしで 15 個のツールを公開しています。両者を並べたコードと、両者の一致を保証するパリティテストについては [1 つの UseCase、2 つのサーフェス（HTTP + MCP）](one-usecase-two-surfaces.md) を参照してください。

## PHP NENE2 との対応表

| PHP 版 | Python 版 | 備考 |
|---|---|---|
| `readonly class` | `@dataclass(frozen=True, slots=True)` | 不変 Value Object |
| `ValidationException` + `ValidationError` | 同名クラス（`nene2.validation`） | 422 + Problem Details |
| `PaginationQueryParser` | `nene2.http.PaginationQueryParser` | クエリパラメーターパース |
| `PaginationResponse` | `nene2.http.PaginationResponse` | ページネーションレスポンス |
| `ProblemDetailsResponseFactory` | `nene2.http.problem_details_response()` | RFC 9457 |
| `ErrorHandlerMiddleware` | `nene2.middleware.ErrorHandlerMiddleware` | 全例外をキャッチ |
| `PHPStan level 8` | `mypy --strict` | 最高レベルの型チェック |
| `PHP-CS-Fixer` | `ruff format` | コードフォーマット |
| `UseCaseInterface` | `nene2.use_case.UseCaseProtocol[I, O]` | 構造的サブタイピング |

## Python 版だけの機能

| 機能 | Python が優れている理由 |
|---|---|
| `AsyncUseCaseProtocol[I, O]` | PHP に相当するものがない — ネイティブなコルーチンのプロトコル |
| OpenAPI の自動生成 | FastAPI が設定なしで Swagger UI / ReDoc を生成する |
| ネイティブの async/await | FastAPI + uvicorn — 全体を通してノンブロッキング I/O |
| MCP SDK | Anthropic の Python SDK が参照実装である |
| `mypy --strict` | 実用上、PHPStan level 8 より厳格 |

## ADR 一覧

個々の設計判断は ADR（Architecture Decision Record）に記録されています:

- [ADR-0001: ツールチェーン](../../adr/0001-toolchain.md)
- [ADR-0002: クリーンアーキテクチャ](../../adr/0002-clean-architecture.md)
- [ADR-0003: セキュリティファースト](../../adr/0003-security-first.md)
- [ADR-0004: AI ファースト設計](../../adr/0004-ai-first-design.md)
- [ADR-0005: ロギング](../../adr/0005-logging.md)
- [ADR-0006: レート制限](../../adr/0006-rate-limiting.md)
- [ADR-0009: MCP 設計](../../adr/0009-mcp-design.md)
- [ADR-0010: AsyncUseCase パターン](../../adr/0010-async-use-case.md)
