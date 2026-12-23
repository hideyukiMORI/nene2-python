# How-to: API-Versionierung

So teilen Sie Endpunkte mit FastAPIs `APIRouter` und `prefix` in `/v1` und `/v2` auf.

---

## Grundstruktur

```python
from fastapi import APIRouter, FastAPI

app = FastAPI()

v1_router = APIRouter(prefix="/v1", tags=["v1"])
v2_router = APIRouter(prefix="/v2", tags=["v2"])

@v1_router.get("/users")
def list_users_v1() -> list[UserResponseV1]:
    ...

@v2_router.get("/users")
def list_users_v2() -> list[UserResponseV2]:
    ...

app.include_router(v1_router)
app.include_router(v2_router)
```

Das `prefix` eines `APIRouter` wird den Pfaden innerhalb des Routers **automatisch vorangestellt**. Geben Sie `/v1` in diesen Pfaden nicht an (es würde sonst doppelt erscheinen).

---

## Die Domänenschicht teilen; Versionsunterschiede in der HTTP-Schicht absorbieren

Halten Sie die versionsübergreifend gemeinsame Logik in der Domänenschicht, und drücken Sie die versionsspezifischen Unterschiede in den Pydantic-Modellen aus.

```python
# Domänenschicht (versionsunabhängig)
@dataclass(frozen=True, slots=True)
class User:
    user_id: int
    first_name: str
    last_name: str
    email: str
    age: int

# v1: zu full_name zusammengeführt
class UserResponseV1(BaseModel):
    user_id: int
    full_name: str
    email: str

    @classmethod
    def from_domain(cls, user: User) -> "UserResponseV1":
        return cls(
            user_id=user.user_id,
            full_name=f"{user.first_name} {user.last_name}",
            email=user.email,
        )

# v2: first_name/last_name getrennt + age hinzugefügt + email → contact_email
class UserResponseV2(BaseModel):
    user_id: int
    first_name: str
    last_name: str
    contact_email: str
    age: int

    @classmethod
    def from_domain(cls, user: User) -> "UserResponseV2":
        return cls(
            user_id=user.user_id,
            first_name=user.first_name,
            last_name=user.last_name,
            contact_email=user.email,
            age=user.age,
        )
```

---

## OpenAPI-Schema

Wenn Sie `tags=["v1"]` / `tags=["v2"]` am jeweiligen `APIRouter` setzen, werden die Endpunkte in der Swagger UI nach Version gruppiert. `UserResponseV1` / `UserResponseV2` werden separat im Schema definiert.

---

## Verwandte Themen

- FT109: `docs/field-trials/2026-05-field-trial-109.md`
