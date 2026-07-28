from unittest.mock import patch

import pandas as pd
from dagster import materialize

import db
import source
from main import customers_table, raw_customers, valid_email_format

FAKE_USERS = [
    {
        "id": 1,
        "name": "Alice Doe",
        "email": "alice@example.com",
        "address": {"city": "Springfield"},
        "company": {"name": "Acme Corp"},
    },
    {
        "id": 2,
        "name": "Bob Roe",
        "email": "bob@example.com",
        "address": {"city": "Shelbyville"},
        "company": {"name": "Globex"},
    },
]


def test_customers_pipeline_loads_expected_rows_and_check_passes():
    loaded = {}

    def fake_load_table(df: pd.DataFrame, table_name: str) -> int:
        loaded[table_name] = df
        return len(df)

    with patch.object(source, "fetch_customers", return_value=FAKE_USERS), patch.object(
        db, "load_table", side_effect=fake_load_table
    ):
        result = materialize(
            [raw_customers, customers_table, valid_email_format]
        )

    assert result.success
    assert loaded["customers"].shape[0] == 2
    assert loaded["customers"].loc[0, "city"] == "Springfield"

    check_evals = [
        e for e in result.get_asset_check_evaluations() if e.check_name == "valid_email_format"
    ]
    assert check_evals[0].passed


def test_valid_email_format_fails_on_bad_email():
    bad_customers = pd.DataFrame(
        {
            "customer_id": [1, 2],
            "name": ["Alice", "Bob"],
            "email": ["alice@example.com", "not-an-email"],
            "city": ["Springfield", "Shelbyville"],
            "company": ["Acme Corp", "Globex"],
        }
    )

    result = valid_email_format(bad_customers)

    assert result.passed is False
    assert result.metadata["num_invalid_emails"].value == 1