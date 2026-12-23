"""INSERT into a table without an auto-generated key, on real PostgreSQL / MySQL.

PostgreSQL exposes no ``lastrowid``, so ``write()`` asks ``lastval()`` for the new
PK. On a table with no sequence that query fails, and a failed statement aborts
the surrounding PostgreSQL transaction: unless the lookup is isolated, the INSERT
is rolled back although ``write()`` returns normally.
"""

from sqlalchemy import text

from nene2.database import SqlAlchemyQueryExecutor, SqlAlchemyTransactionManager
from nene2.database.interfaces import DatabaseQueryExecutorInterface

_INSERT_LABEL = "INSERT INTO labels (code, name) VALUES (:code, :name)"
_INSERT_NOTE = "INSERT INTO notes (title, body) VALUES (:title, :body)"


def _label_count(executor: SqlAlchemyQueryExecutor) -> int:
    row = executor.fetch_one("SELECT COUNT(*) AS n FROM labels")
    assert row is not None
    return int(row["n"])


def test_insert_without_auto_key_is_persisted(real_db_executor: SqlAlchemyQueryExecutor) -> None:
    # First statement on a fresh engine: no sequence has been used in this session.
    real_db_executor.write(_INSERT_LABEL, {"code": "a", "name": "Alpha"})
    assert _label_count(real_db_executor) == 1


def test_transaction_survives_insert_without_auto_key(
    real_db_executor: SqlAlchemyQueryExecutor,
) -> None:
    manager = SqlAlchemyTransactionManager(real_db_executor._engine)

    def work(tx: DatabaseQueryExecutorInterface) -> int:
        tx.write(_INSERT_LABEL, {"code": "b", "name": "Beta"})
        # Must still work: the failed lastval() lookup must not abort the transaction.
        return tx.write(_INSERT_NOTE, {"title": "T", "body": "B"})

    note_id = manager.transactional(work)
    assert note_id == 1
    assert _label_count(real_db_executor) == 1
    with real_db_executor._engine.connect() as conn:
        assert conn.execute(text("SELECT COUNT(*) FROM notes")).scalar() == 1
