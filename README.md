# pipeline_customers

A Dagster pipeline that ingests customer profile data from a free public API
and loads it into the shared analytics warehouse, guarded by a data-quality
check on email formatting.

Built on top of [dagster-workshop-multi](https://github.com/<original-org>/dagster-workshop-multi),
a multi-container Dagster workshop — see that repo's README for the base
architecture (`pipeline_products`, `pipeline_fx`, `pipeline_ml`).

## What I built

- **Track:** A — new source pipeline
- **Data source:** [JSONPlaceholder](https://jsonplaceholder.typicode.com/users) — a free, no-auth-required fake REST API commonly used for prototyping, returning 10 realistic customer profiles (name, email, address, company).
- **Key assets:**
  - `raw_customers` — fetches user profiles from JSONPlaceholder and reshapes them into a flat DataFrame (`customer_id`, `name`, `email`, `city`, `company`).
  - `customers_table` — loads `raw_customers` into the `customers` table in the shared warehouse Postgres, so it can be joined against `orders`/`products` (from `pipeline_products`) or forex-adjusted revenue (from `pipeline_fx`) for future cross-pipeline analytics.
- **Quality gate:** `valid_email_format` — an `@asset_check` on `raw_customers` that flags any row whose `email` field doesn't contain an `@`. Email format was chosen because it's the join key most likely to be used to link customers to marketing/CRM data downstream — a malformed email silently breaks that join without ever raising an error, so it's worth failing loudly here instead.

## Architecture

\`\`\`
                    fakestoreapi.com          api.frankfurter.app       jsonplaceholder.typicode.com
                          |                          |                            |
                          v                          v                            v
                 pipeline_products             pipeline_fx                pipeline_customers
                 (raw_products,                (raw_exchange_rates,       (raw_customers,
                  raw_orders,                    exchange_rates_table,     customers_table)
                  top_selling_products)           orders_in_eur)                 |
                          |                          |                           |
                          +--------------------------+---------------------------+
                                                      |
                                                      v
                                        warehouse_postgresql (shared)
                                     tables: products, orders, exchange_rates,
                                             customers
                                                      |
                                                      v
                                                pipeline_ml
                                    (order_features, trained_model,
                                     order_value_predictions)
\`\`\`

`pipeline_customers` writes to the same shared warehouse Postgres as the
other two ingestion pipelines. There's no automatic Dagster-level dependency
across containers — `customers` just becomes available for any future
cross-pipeline asset to `pd.read_sql(...)` once `customers_table` has been
materialized.

## Running it

\`\`\`bash
docker compose up --build
\`\`\`

Open http://localhost:3000, find `pipeline_customers` under Deployment >
Code Locations, and materialize `raw_customers` and `customers_table`.

## Demo

`raw_customers` → Checks tab → `valid_email_format`: **Passed**,
`num_invalid_emails: 0` (verified against the live JSONPlaceholder response).

## What I'd do differently in production

This uses `if_exists="replace"` (full truncate-and-load) on every run, same
as the other pipelines — fine for a workshop, but in production I'd move to
incremental upserts keyed on `customer_id` so history isn't lost. There's
also no retry logic around the JSONPlaceholder call and no secrets manager
(env vars are plaintext in `docker-compose.yml`) — I'd add exponential
backoff on `SourceUnavailableError` and move warehouse credentials to a
secrets store before this touched real PII.
