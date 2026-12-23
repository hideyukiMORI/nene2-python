# 認証を設定する

nene2-python は Bearer Token 認証と API Key 認証の 2 種類をサポートしています。
どちらもミドルウェアとして実装されており、環境変数で有効化できます。

## Bearer Token 認証

### 有効化する

`.env` ファイルに以下を追加します:

```dotenv
BEARER_TOKEN_ENABLED=true
BEARER_TOKENS=["token1","token2","token3"]
```

### 動作

- `Authorization: Bearer <token>` ヘッダーが必須になります
- トークンは `secrets.compare_digest` でタイミング安全に比較されます
- 無効なトークンには `401 Unauthorized`（RFC 9457 Problem Details）を返します

### curl での利用

```bash
curl -H "Authorization: Bearer token1" http://localhost:8080/examples/notes
```

## API Key 認証

### 有効化する

```dotenv
API_KEY_ENABLED=true
API_KEYS=["key1","key2"]
```

### 動作

- `X-Api-Key: <key>` ヘッダーが必須になります
- 無効なキーには `401 Unauthorized` を返します

### curl での利用

```bash
curl -H "X-Api-Key: key1" http://localhost:8080/examples/notes
```

## 両方を有効化する場合

両方のミドルウェアを `add_middleware` で追加すると、リクエストは**両方**の認証を通過する必要があります（AND 条件）。
Bearer Token だけ、または API Key だけを送信したリクエストは 401 になります。

## どちらか一方で認証する（Bearer Token または API Key）

組み込みのミドルウェアを組み合わせても、Bearer Token と API Key の**どちらか一方**があればよいという構成にはできません。既存の verifier を再利用するカスタムミドルウェアを実装してください:

```python
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from nene2.auth import LocalTokenVerifier
from nene2.auth.exceptions import TokenVerificationException
from nene2.http.problem_details import problem_details_response

class EitherOrAuthMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, *, bearer_tokens: list[str], api_keys: list[str],
                 exclude_paths: list[str] | None = None) -> None:
        super().__init__(app)
        self._bearer = LocalTokenVerifier(bearer_tokens)
        self._api_key = LocalTokenVerifier(api_keys)
        self._exclude_paths = set(exclude_paths or [])

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if request.url.path in self._exclude_paths:
            return await call_next(request)

        auth = request.headers.get("Authorization", "")
        if auth.startswith("Bearer "):
            try:
                if self._bearer.verify(auth[len("Bearer "):]):
                    return await call_next(request)
            except TokenVerificationException:
                pass

        api_key = request.headers.get("X-Api-Key", "")
        if api_key:
            try:
                if self._api_key.verify(api_key):
                    return await call_next(request)
            except TokenVerificationException:
                pass

        return problem_details_response(
            "unauthorized", "Unauthorized", 401,
            "A valid Bearer token or X-Api-Key header is required.",
        )
```

## テスト時に認証を無効化する

```python
from nene2.config import AppSettings
from fastapi.testclient import TestClient
from example.app import create_app

client = TestClient(create_app(AppSettings(bearer_token_enabled=False)))
```

## カスタム TokenVerifier を実装する

`TokenVerifierProtocol` を実装することで、JWT や外部サービスによる検証を追加できます。

```python
from nene2.auth import TokenVerificationException, TokenVerifierProtocol
import jwt

class JwtTokenVerifier:
    def __init__(self, secret: str) -> None:
        self._secret = secret

    def verify(self, token: str) -> bool:
        try:
            jwt.decode(token, self._secret, algorithms=["HS256"])
            return True
        except jwt.InvalidTokenError as exc:
            raise TokenVerificationException(str(exc)) from exc
```

`TokenVerificationException` を raise すると、`BearerTokenMiddleware` が自動的に `401 Unauthorized` を返します。実装した verifier は `BearerTokenMiddleware` に直接渡してください。

## 環境変数からトークンを読み込む

`LocalTokenVerifier.from_env()` を使うと、分割と空白除去の定型コードを毎回書かずに済みます。読み込むのはカンマ区切りのリストで、`AppSettings` が期待する JSON 配列ではありません:

```bash
export API_TOKENS=token-a,token-b,token-c
```

`from_env()` が読むのはプロセスの環境変数だけで、`.env` は読み込みません。`AppSettings` は `BEARER_TOKENS` が JSON 配列であることを期待するため、それとは別の変数名を使ってください。

```python
from nene2.auth import BearerTokenMiddleware, LocalTokenVerifier

app.add_middleware(
    BearerTokenMiddleware,
    verifier=LocalTokenVerifier.from_env("API_TOKENS"),
)
```

変数が未設定または空の場合、許可リストは空になり、すべてのリクエストが拒否されます。

## 特定のパスを認証から除外する

ヘルスチェックや API ドキュメントで認証を省くには、`exclude_paths` を使います:

```python
app.add_middleware(
    BearerTokenMiddleware,
    verifier=LocalTokenVerifier.from_env("API_TOKENS"),
    exclude_paths=["/docs", "/openapi.json", "/redoc", "/health"],
)
```

`ApiKeyAuthMiddleware` でも同じ引数を使えます。

## MCP サーバー — トークンがなければ起動時に失敗させる

MCP サーバーが `HttpxMcpClient` 経由で Bearer 認証の API を呼び出す場合は、呼び出し時になってトークンがないことに気付くのではなく、起動時にトークンが設定されていることを確認してください:

```python
import os
from nene2.mcp.http_client import HttpxMcpClient

token = os.getenv("MCP_BEARER_TOKEN")
if not token:
    raise RuntimeError("MCP_BEARER_TOKEN is not set — cannot call the authenticated API.")
client = HttpxMcpClient(token)
```

## カスタム TokenIssuer を実装する

`TokenIssuerProtocol` を実装すると、JWT などのトークンを発行できます（ログインエンドポイントなどで使います）。

```python
from nene2.auth import TokenIssuerProtocol
import jwt

class JwtTokenIssuer:
    def __init__(self, secret: str) -> None:
        self._secret = secret

    def issue(self, claims: dict[str, object]) -> str:
        return jwt.encode(claims, self._secret, algorithm="HS256")
```
