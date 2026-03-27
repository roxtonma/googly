"""
Google Analytics 4 adapter — queries the GA4 Data API.
Uses the service account from GOOGLE_APPLICATION_CREDENTIALS_B64 env var.

The service account must be added as a viewer on the GA4 property.

Config shape:
{
    "property_id":    "properties/123456789",
    "metrics":        ["sessions", "activeUsers", "screenPageViews"],
    "dimensions":     ["date"],
    "date_range_days": 30
}
"""

import base64
import json
import os
from datetime import date, timedelta

from google.oauth2 import service_account
from google.analytics.data_v1beta import BetaAnalyticsDataClient
from google.analytics.data_v1beta.types import (
    DateRange,
    Dimension,
    Metric,
    RunReportRequest,
)


def _get_credentials() -> service_account.Credentials:
    b64 = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS_B64")
    if not b64:
        raise RuntimeError("GOOGLE_APPLICATION_CREDENTIALS_B64 is not set in the environment")
    info = json.loads(base64.b64decode(b64))
    return service_account.Credentials.from_service_account_info(
        info,
        scopes=["https://www.googleapis.com/auth/analytics.readonly"],
    )


def fetch(config: dict) -> dict:
    property_id    = config.get("property_id")
    metric_names   = config.get("metrics", ["sessions", "activeUsers"])
    dimension_names = config.get("dimensions", ["date"])
    days           = int(config.get("date_range_days", 30))

    if not property_id:
        raise ValueError("ga4 adapter requires 'property_id' in config (e.g. 'properties/123456789')")

    creds  = _get_credentials()
    client = BetaAnalyticsDataClient(credentials=creds)

    end   = date.today()
    start = end - timedelta(days=days)

    request = RunReportRequest(
        property=property_id,
        date_ranges=[DateRange(start_date=str(start), end_date=str(end))],
        dimensions=[Dimension(name=d) for d in dimension_names],
        metrics=[Metric(name=m) for m in metric_names],
    )
    response = client.run_report(request)

    dim_headers    = [h.name for h in response.dimension_headers]
    metric_headers = [h.name for h in response.metric_headers]
    all_headers    = dim_headers + metric_headers

    rows = []
    for row in response.rows:
        dim_vals    = [v.value for v in row.dimension_values]
        metric_vals = [v.value for v in row.metric_values]
        rows.append(dict(zip(all_headers, dim_vals + metric_vals)))

    return {
        "property_id":  property_id,
        "date_range":   {"start": str(start), "end": str(end)},
        "dimensions":   dimension_names,
        "metrics":      metric_names,
        "row_count":    len(rows),
        "rows":         rows,
    }
