from sqlalchemy import text

from src.db import engine


def test_tests_use_separate_database():
    with engine.connect() as conn:
        database_name = conn.execute(text("select current_database()")).scalar_one()

    assert database_name == "srent_test"


def test_test_database_has_schema_without_seed_data():
    with engine.connect() as conn:
        table_count = conn.execute(
            text(
                "select count(*) from information_schema.tables "
                "where table_schema = 'public'"
            )
        ).scalar_one()
        user_count = conn.execute(text("select count(*) from users")).scalar_one()

    assert table_count == 7
    assert user_count == 0
