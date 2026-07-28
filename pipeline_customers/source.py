import requests

BASE_URL = "https://jsonplaceholder.typicode.com"


class SourceUnavailableError(Exception):
    """Raised when jsonplaceholder.typicode.com cannot be reached."""


def fetch_customers() -> list:
    try:
        response = requests.get(f"{BASE_URL}/users", timeout=10)
        response.raise_for_status()
    except requests.RequestException as exc:
        raise SourceUnavailableError(
            "Could not reach jsonplaceholder.typicode.com — check your internet connection"
        ) from exc
    return response.json()