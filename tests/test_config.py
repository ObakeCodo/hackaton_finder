from pathlib import Path

from hackfind import config


def test_constants_match_global_constraints():
    assert config.CITY_RADIUS_KM == 15.0
    assert config.REGION_RADIUS_KM == 100.0
    assert config.CLOSING_SOON_DAYS == 7
    assert config.DEFAULT_PORT == 8765
    assert config.HOST == "127.0.0.1"
    assert "hackfind" in config.USER_AGENT.lower()


def test_data_dir_is_named_hackfind_and_created(tmp_path: Path):
    target = config.data_dir(base=tmp_path)
    assert target.name == "hackfind"
    assert target.parent == tmp_path
    assert target.is_dir()


def test_data_dir_default_ends_in_hackfind():
    assert config.data_dir(base=None).name == "hackfind"
