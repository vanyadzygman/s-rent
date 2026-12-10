from helpers import scalar


def test_tests_use_separate_database():
    assert scalar("select current_database()") == "srent_test"


def test_test_database_has_schema_without_seed_data():
    assert scalar("select count(*) from information_schema.tables where table_schema = 'public'") == 7
    assert scalar("select count(*) from users") == 0
