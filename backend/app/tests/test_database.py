from sqlalchemy import text

from app.db.session import create_session_factory


def test_session_factory_connects_to_sqlite() -> None:
    session_factory = create_session_factory("sqlite+pysqlite:///:memory:")

    with session_factory() as session:
        result = session.execute(text("SELECT 1")).scalar_one()

    assert result == 1
