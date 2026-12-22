# 設定リファレンス（環境変数）

すべての設定は `AppSettings`（`pydantic-settings`）で管理されており、環境変数または `.env` ファイルで指定できます。

## 基本設定

| 変数 | デフォルト | 説明 |
|---|---|---|
| `APP_ENV` | `local` | 実行環境。`local` / `test` / `production` |
| `APP_DEBUG` | `false` | `true` の場合、500 エラーに例外メッセージを含める |
| `APP_NAME` | `nene2-python` | アプリケーション名 |

## セキュリティ設定

| 変数 | デフォルト | 説明 |
|---|---|---|
| `SECURITY_HEADERS_ENABLED` | `true` | セキュリティヘッダー付与を有効化 |
| `MAX_BODY_SIZE` | `1048576` | リクエストボディの最大バイト数（デフォルト 1 MiB） |

セキュリティヘッダーの内容:

| ヘッダー | 値 |
|---|---|
| `X-Content-Type-Options` | `nosniff` |
| `X-Frame-Options` | `DENY` |
| `Referrer-Policy` | `strict-origin-when-cross-origin` |
| `Content-Security-Policy` | `default-src 'self'` |
| `Permissions-Policy` | `geolocation=(), microphone=()` |

## レートリミット

| 変数 | デフォルト | 説明 |
|---|---|---|
| `THROTTLE_ENABLED` | `true` | レートリミットを有効化 |
| `THROTTLE_LIMIT` | `60` | ウィンドウ内の最大リクエスト数 |
| `THROTTLE_WINDOW` | `60` | ウィンドウの秒数 |

クライアント IP をキーとする固定ウィンドウ方式です。制限を超えると、`Retry-After` ヘッダー付きの `429 Too Many Requests` を返します。

## CORS 設定

| 変数 | デフォルト | 説明 |
|---|---|---|
| `CORS_ENABLED` | `false` | CORS ミドルウェアを有効化 |
| `CORS_ORIGINS` | `[]` | 許可オリジンのリスト — JSON 配列形式: `["https://a.com","https://b.com"]` |
| `CORS_ALLOW_CREDENTIALS` | `false` | クレデンシャルを許可するか |
| `CORS_ALLOW_METHODS` | `["GET","POST","PUT","DELETE","OPTIONS"]` | 許可メソッド |
| `CORS_ALLOW_HEADERS` | `["Content-Type","Authorization","X-Api-Key","X-Request-Id"]` | 許可ヘッダー |

> `CORS_ORIGINS=*` は禁止です。許可オリジンを明示してください。

## 認証設定

| 変数 | デフォルト | 説明 |
|---|---|---|
| `BEARER_TOKEN_ENABLED` | `false` | Bearer Token 認証を有効化 |
| `BEARER_TOKENS` | `[]` | 有効なトークンのリスト — JSON 配列形式: `["tok-1","tok-2"]` |
| `API_KEY_ENABLED` | `false` | API Key 認証を有効化 |
| `API_KEYS` | `[]` | 有効な API キーのリスト — JSON 配列形式: `["key-1","key-2"]` |

> **リスト型フィールドは、`.env` では JSON 配列形式で書く必要があります。**
> `BEARER_TOKENS=token-1`（プレーン文字列）と書くと起動時に `JSONDecodeError` になります。
> `BEARER_TOKENS=["token-1","token-2"]` のように書いてください。
> `API_KEYS` / `CORS_ORIGINS` / `CORS_ALLOW_METHODS` / `CORS_ALLOW_HEADERS` も同様です。

## データベース設定

| 変数 | デフォルト | 説明 |
|---|---|---|
| `DB_ADAPTER` | `sqlite` | `sqlite` / `mysql` / `pgsql` |
| `DB_NAME` | `:memory:` | SQLite のファイルパスまたは DB 名 |
| `DB_HOST` | `localhost` | DB ホスト（SQLite では無視） |
| `DB_PORT` | `3306` | DB ポート（SQLite では無視。`pgsql` では `5432` に設定する） |
| `DB_USER` | `""` | DB ユーザー名（SQLite では無視） |
| `DB_PASSWORD` | `""` | DB パスワード — `SecretStr` 型（ログに出力されない） |

### 生成される `db_url`

`AppSettings.db_url` は各変数から自動生成されるプロパティです。
アダプターと代表的な `DB_NAME` の組み合わせごとに生成される URL を示します。

| `DB_ADAPTER` | `DB_NAME` | 生成される `db_url` |
|---|---|---|
| `sqlite` | `:memory:` | `sqlite:///:memory:` |
| `sqlite` | `./data/app.db` | `sqlite:///./data/app.db` |
| `sqlite` | `/var/lib/app.db` | `sqlite:////var/lib/app.db` |
| `mysql` | `mydb` | `mysql+pymysql://user:pass@localhost:3306/mydb` |
| `pgsql` | `mydb` | `postgresql+psycopg2://user:pass@localhost:5432/mydb` |

> SQLite インメモリ DB（`DB_NAME=:memory:`）を使う場合は `create_engine()` に
> `poolclass=StaticPool` を渡し、すべての接続が同じ DB を共有するようにしてください。詳細は
> [SQLAlchemy リポジトリのハウツー](../how-to/sqlalchemy-repository.md) を参照してください。

## .env ファイル例

```dotenv
APP_ENV=production
APP_DEBUG=false
APP_NAME=my-api

THROTTLE_ENABLED=true
THROTTLE_LIMIT=100
THROTTLE_WINDOW=60

CORS_ENABLED=true
CORS_ORIGINS=["https://example.com","https://app.example.com"]

BEARER_TOKEN_ENABLED=true
BEARER_TOKENS=["secret-token-1","secret-token-2"]

DB_ADAPTER=mysql
DB_HOST=db.example.com
DB_PORT=3306
DB_NAME=myapp
DB_USER=myuser
DB_PASSWORD=supersecret
```

> 実際の `.env` ファイルは `.gitignore` で除外し、代わりに値を空にした `.env.example` をコミットしてください。
