def check_late_rule(is_late):
    assert is_late(30) is True
    assert is_late(1) is False
    assert is_late(7) is False
