"""
Google Trends adapter — uses pytrends (unofficial API, no auth required).

Config shape:
{
    "keywords":  ["startup funding", "B2B SaaS"],   # 1-5 keywords
    "timeframe": "today 3-m",                        # pytrends timeframe string
    "geo":       ""                                  # "" = worldwide, "US" = United States, etc.
}
"""

from pytrends.request import TrendReq


def fetch(config: dict) -> dict:
    keywords  = config.get("keywords", [])
    timeframe = config.get("timeframe", "today 3-m")
    geo       = config.get("geo", "")

    if not keywords:
        raise ValueError("google_trends adapter requires at least one keyword")

    pt = TrendReq(hl="en-US", tz=0)
    pt.build_payload(keywords, timeframe=timeframe, geo=geo)

    # Interest over time — list of {date, <kw1>, <kw2>, ..., isPartial}
    iot_df = pt.interest_over_time()
    if not iot_df.empty:
        iot_df = iot_df.drop(columns=["isPartial"], errors="ignore")
        iot_df.index = iot_df.index.astype(str)
        interest_over_time = iot_df.reset_index().rename(columns={"date": "date"}).to_dict("records")
    else:
        interest_over_time = []

    # Related queries per keyword — {keyword: {top: [...], rising: [...]}}
    related: dict = {}
    try:
        rq = pt.related_queries()
        for kw in keywords:
            kw_data = rq.get(kw, {})
            related[kw] = {
                "top":    kw_data["top"].head(10).to_dict("records") if kw_data.get("top") is not None else [],
                "rising": kw_data["rising"].head(10).to_dict("records") if kw_data.get("rising") is not None else [],
            }
    except Exception:
        pass

    return {
        "keywords":           keywords,
        "timeframe":          timeframe,
        "geo":                geo or "worldwide",
        "interest_over_time": interest_over_time,
        "related_queries":    related,
    }
