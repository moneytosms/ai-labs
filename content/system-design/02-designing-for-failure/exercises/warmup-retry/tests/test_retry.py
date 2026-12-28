import pytest
from retry import should_retry


@pytest.mark.parametrize("status", [429, 500, 503, 529])
def test_worth_retrying(status):
    assert should_retry(status) is True, f"{status} can pass if you wait."


@pytest.mark.parametrize("status", [400, 401, 404])
def test_not_worth_retrying(status):
    assert should_retry(status) is False, f"{status} fails the same way every time."
