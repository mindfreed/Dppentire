import os
import json
from datetime import datetime
from typing import Dict, Any, List

# Google Trends
from pytrends.request import TrendReq

# Google Analytics GA4
from google.analytics.data_v1beta import BetaAnalyticsDataClient
from google.analytics.data_v1beta.types import RunReportRequest

# -------------------------------------------------------------------
# CONFIG
# -------------------------------------------------------------------

GA_PROPERTY_ID = os.getenv("GA_PROPERTY_ID")  # GA4 Property ID
RESEARCH_LOG = "dpp_research_log.jsonl"

# -------------------------------------------------------------------
# GOOGLE TRENDS
# -------------------------------------------------------------------

def fetch_google_trends(keywords: List[str], geo="US", timeframe="now 7-d") -> Dict[str, Any]:
    pytrends = TrendReq(hl="en-US", tz=360)
    pytrends.build_payload(keywords, timeframe=timeframe, geo=geo)

    data = pytrends.interest_over_time()
    if not data.empty:
        data = data.drop(columns=["isPartial"], errors="ignore")

    return {
        "source": "google_trends",
        "keywords": keywords,
        "geo": geo,
        "timeframe": timeframe,
        "data": data.to_dict()
    }

# -------------------------------------------------------------------
# GOOGLE ANALYTICS (GA4)
# -------------------------------------------------------------------

def fetch_google_analytics() -> Dict[str, Any]:
    if not GA_PROPERTY_ID:
        return {"error": "GA_PROPERTY_ID not set"}

    client = BetaAnalyticsDataClient()

    request = RunReportRequest(
        property=f"properties/{GA_PROPERTY_ID}",
        dimensions=[{"name": "pageTitle"}],
        metrics=[{"name": "screenPageViews"}],
        date_ranges=[{"start_date": "7daysAgo", "end_date": "today"}],
        limit=5
    )

    response = client.run_report(request)

    rows = []
    for row in response.rows:
        rows.append({
            "page": row.dimension_values[0].value,
            "views": row.metric_values[0].value
        })

    return {
        "source": "google_analytics",
        "top_pages": rows
    }

# -------------------------------------------------------------------
# DPP FOUNDATION OVAL (THE SEED)
# -------------------------------------------------------------------

def dpp_foundation_oval(
    seed_topic: str,
    constraints: Dict[str, Any],
    trend_keywords: List[str]
) -> Dict[str, Any]:
    """
    This is the ONLY place ideas are born.
    """

    trends = fetch_google_trends(trend_keywords)
    analytics = fetch_google_analytics()

    idea = {
        "seed_topic": seed_topic,
        "constraints": constraints,
        "signals": {
            "trends": trends,
            "analytics": analytics
        },
        "generated_at": datetime.utcnow().isoformat(),
        "status": "validated_seed"
    }

    # Log everything (observer-friendly)
    with open(RESEARCH_LOG, "a") as f:
        f.write(json.dumps(idea) + "\n")

    return idea

# -------------------------------------------------------------------
# EXAMPLE RUN
# -------------------------------------------------------------------

if __name__ == "__main__":
    result = dpp_foundation_oval(
        seed_topic="AI productivity tools",
        constraints={
            "platform": "Gumroad",
            "budget": "low",
            "format": "digital"
        },
        trend_keywords=["AI tools", "digital products", "side hustle"]
    )

    print(json.dumps(result, indent=2))