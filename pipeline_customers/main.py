import pandas as pd
from dagster import (
    AssetCheckResult,
    Definitions,
    ScheduleDefinition,
    asset,
    asset_check,
    define_asset_job,
)

import db
import source


@asset
def raw_customers() -> pd.DataFrame:
    users = source.fetch_customers()
    rows = []
    for user in users:
        rows.append(
            {
                "customer_id": user["id"],
                "name": user["name"],
                "email": user["email"],
                "city": user["address"]["city"],
                "company": user["company"]["name"],
            }
        )
    return pd.DataFrame(rows)


@asset
def customers_table(raw_customers: pd.DataFrame) -> int:
    return db.load_table(raw_customers, "customers")


@asset_check(asset=raw_customers)
def valid_email_format(raw_customers: pd.DataFrame) -> AssetCheckResult:
    bad_rows = raw_customers[~raw_customers["email"].str.contains("@", na=False)]
    return AssetCheckResult(
        passed=bad_rows.empty,
        metadata={"num_invalid_emails": len(bad_rows)},
    )


refresh_customers_job = define_asset_job(name="refresh_customers_job")

# Customer profile data changes far less often than daily order/price data,
# so this refreshes weekly (every Monday at 06:00) rather than daily.
refresh_customers_weekly = ScheduleDefinition(
    name="refresh_customers_weekly",
    job=refresh_customers_job,
    cron_schedule="0 6 * * 1",
)

defs = Definitions(
    assets=[raw_customers, customers_table],
    asset_checks=[valid_email_format],
    jobs=[refresh_customers_job],
    schedules=[refresh_customers_weekly],
)