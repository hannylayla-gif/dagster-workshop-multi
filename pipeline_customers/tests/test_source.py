from unittest.mock import Mock, patch

import pytest
import requests

import source


def test_fetch_customers_returns_parsed_json():
    fake_response = Mock()
    fake_response.json.return_value = [{"id": 1, "name": "Alice"}]
    fake_response.raise_for_status.return_value = None

    with patch("source.requests.get", return_value=fake_response) as mock_get:
        result = source.fetch_customers()

    assert result == [{"id": 1, "name": "Alice"}]
    mock_get.assert_called_once_with(
        "https://jsonplaceholder.typicode.com/users", timeout=10
    )


def test_fetch_customers_raises_source_unavailable_on_network_error():
    with patch("source.requests.get", side_effect=requests.ConnectionError("boom")):
        with pytest.raises(source.SourceUnavailableError):
            source.fetch_customers()