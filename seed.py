"""
One-time seed script — migrates all hardcoded mock data into Supabase.
Safe to re-run (all operations are upserts).

Usage:
    python seed.py
"""

import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from dotenv import load_dotenv
load_dotenv()

from ingest import ingest_document, ingest_data, register_source


# ── Vector documents ─────────────────────────────────────────────────────────

DOCS = {
    "doc_001": {
        "title": "Employee Onboarding Guide",
        "content": """EMPLOYEE ONBOARDING GUIDE
=========================

Welcome to the company. Here is everything you need to know for your first week.

WEEK 1 SCHEDULE
- Day 1: IT setup, badge collection, laptop provisioning. Report to reception at 9am.
- Day 2-3: Team introductions and department orientation sessions.
- Day 4-5: Role-specific training with your direct manager.

BENEFITS
- Health insurance: Coverage begins Day 1. Plan options are PPO and HMO.
  PPO allows out-of-network visits; HMO requires referrals.
- 401k: Company matches up to 4% of salary after 90-day probation period.
- PTO: 20 days per calendar year, accrued monthly (1.67 days/month).
  Unused PTO rolls over up to a maximum of 10 days.
- Sick leave: 10 days per year, separate from PTO, non-accruing.
- Remote work policy: Up to 3 days/week from home after probation period.
  Core hours are 10am–3pm local time regardless of work location.

EQUIPMENT
- All employees receive a MacBook Pro (M-series) and a $500 home office stipend.
- Mobile phone plan reimbursement: up to $50/month upon submission of receipts.

CONTACTS
- HR questions: hr@company.internal or Slack #hr-help
- IT issues: it@company.internal or Slack #it-support
- Payroll: payroll@company.internal (payroll runs bi-weekly on Fridays)""",
        "domain": "hr",
        "keywords": ["onboarding", "new hire", "benefits", "policy", "remote", "pto"],
        "description": "Employee onboarding guide and benefits overview",
        "access_scope": ["all"],
    },
    "doc_002": {
        "title": "System Architecture — Internal Runbook",
        "content": """SYSTEM ARCHITECTURE — INTERNAL RUNBOOK
=======================================

Last updated: 2025-03-01 | Owner: Platform Engineering

OVERVIEW
Our backend runs on a microservices architecture deployed on GCP (Google Cloud Platform).
All services communicate over internal gRPC with mTLS. External traffic enters through
a single API gateway.

CORE SERVICES
- api-gateway (port 8080): Routes external requests, handles auth via JWT validation,
  enforces rate limits (1000 req/min per user, 10000 req/min per org).
- user-service (port 8081): Manages user accounts, sessions, and permissions.
- data-service (port 8082): Single source of truth for all read/write to primary DB.
  Uses Postgres 15 with read replicas in us-east1 and eu-west1.
- notification-service (port 8083): Sends emails (via SendGrid) and push notifications.
  Processes async events from Pub/Sub; guaranteed at-least-once delivery.

DEPLOYMENT
- All services run on Cloud Run (autoscaling, min 2 instances per service in prod).
- CI/CD: GitHub Actions → Artifact Registry → Cloud Run.
- Staging environment: staging.company.internal (mirrors prod, separate GCP project).
- Production deploys require 2 approvals and pass all tests + security scans.

MONITORING
- Metrics: Grafana + Cloud Monitoring. SLO dashboard at grafana.internal/d/platform-slo.
- Alerts: PagerDuty. P1 pages on-call immediately; P2 alerts within 15 min.
- Logs: Cloud Logging, retained 90 days. Structured JSON format.

ON-CALL
- Rotation: Weekly, Mon 9am → Mon 9am.
- Primary on-call is responsible for P1/P2 incidents.
- Escalation path: On-call → Tech Lead → VP Engineering.
- Incident response runbook: wiki.internal/runbooks/incident-response

DATABASE BACKUPS
- Full backup: Daily at 2am UTC.
- Incremental: Every 6 hours.
- Retention: 30 days for daily, 7 days for incremental.
- Restore procedure: wiki.internal/runbooks/db-restore""",
        "domain": "engineering",
        "keywords": ["architecture", "microservices", "deployment", "infrastructure", "services", "oncall"],
        "description": "System architecture and deployment runbook",
        "access_scope": ["engineering", "all"],
    },
}


# ── SQL / tabular data ────────────────────────────────────────────────────────

SQL_DATA = {
    "sql_001": {
        "table_name": "quarterly_revenue",
        "schema_def": {
            "quarter": "string",
            "revenue": "integer (USD)",
            "target": "integer (USD)",
            "region": "string",
        },
        "rows": [
            {"quarter": "Q1 2025", "revenue": 4200000, "target": 4000000, "region": "North America"},
            {"quarter": "Q1 2025", "revenue": 1800000, "target": 2000000, "region": "EMEA"},
            {"quarter": "Q1 2025", "revenue": 950000,  "target": 800000,  "region": "APAC"},
            {"quarter": "Q2 2025", "revenue": 4800000, "target": 4500000, "region": "North America"},
            {"quarter": "Q2 2025", "revenue": 2100000, "target": 2200000, "region": "EMEA"},
            {"quarter": "Q2 2025", "revenue": 1200000, "target": 1000000, "region": "APAC"},
            {"quarter": "Q3 2025", "revenue": 5100000, "target": 5000000, "region": "North America"},
            {"quarter": "Q3 2025", "revenue": 2400000, "target": 2500000, "region": "EMEA"},
            {"quarter": "Q3 2025", "revenue": 1450000, "target": 1200000, "region": "APAC"},
        ],
        "domain": "finance",
        "keywords": ["revenue", "sales", "quarterly", "budget", "forecast", "target", "region"],
        "description": "Quarterly sales and revenue data by region",
        "access_scope": ["finance", "leadership"],
    },
    "sql_002": {
        "table_name": "system_incidents",
        "schema_def": {
            "date": "string",
            "service": "string",
            "severity": "string (P1-P3)",
            "duration_mins": "integer",
            "resolved": "boolean",
        },
        "rows": [
            {"date": "2025-01-15", "service": "api-gateway",      "severity": "P2", "duration_mins": 23,  "resolved": True},
            {"date": "2025-02-03", "service": "data-service",     "severity": "P1", "duration_mins": 87,  "resolved": True},
            {"date": "2025-02-28", "service": "notification-svc", "severity": "P3", "duration_mins": 8,   "resolved": True},
            {"date": "2025-03-10", "service": "user-service",     "severity": "P3", "duration_mins": 12,  "resolved": True},
            {"date": "2025-03-20", "service": "api-gateway",      "severity": "P2", "duration_mins": 45,  "resolved": True},
            {"date": "2025-03-22", "service": "data-service",     "severity": "P2", "duration_mins": 31,  "resolved": True},
        ],
        "domain": "engineering",
        "keywords": ["incidents", "uptime", "errors", "performance", "p1", "p2", "outage"],
        "description": "System incident and performance metrics log",
        "access_scope": ["engineering", "all"],
    },
}


# ── API sources (mock data pre-populated as cached_data) ─────────────────────

API_SOURCES = {
    "api_001": {
        "source_name": "Google Trends (mock)",
        "url": None,
        "domain": "marketing",
        "keywords": ["trends", "startup", "business", "market", "growth", "consumer", "interest"],
        "description": "Google Trends data for business and startup keywords",
        "access_scope": ["all"],
        "retrieved_at": "2025-03-25T09:00:00+00:00",
        "cached_data": {
            "keyword_trends": [
                {"keyword": "startup funding",     "interest_score": 78, "trend": "rising",  "peak_month": "March 2025"},
                {"keyword": "business automation", "interest_score": 91, "trend": "rising",  "peak_month": "February 2025"},
                {"keyword": "remote startup",      "interest_score": 62, "trend": "stable",  "peak_month": "January 2025"},
                {"keyword": "B2B SaaS",            "interest_score": 85, "trend": "rising",  "peak_month": "March 2025"},
                {"keyword": "bootstrapped startup","interest_score": 44, "trend": "falling", "peak_month": "November 2024"},
            ],
            "top_related_queries": [
                "how to start a business 2025",
                "startup tools list",
                "best B2B SaaS 2025",
                "business automation software",
            ],
            "geographic_breakdown": {
                "top_regions": ["United States", "United Kingdom", "India", "Canada", "Australia"],
            },
        },
    },
    "api_002": {
        "source_name": "CRM API — Campaign Performance (mock)",
        "url": None,
        "domain": "marketing",
        "keywords": ["campaign", "email", "conversion", "leads", "funnel", "crm", "linkedin"],
        "description": "Marketing campaign performance metrics from CRM API",
        "access_scope": ["marketing", "all"],
        "retrieved_at": "2025-03-25T09:00:00+00:00",
        "cached_data": {
            "reporting_period": "Q1 2025",
            "campaigns": [
                {"name": "Q1 Product Launch",    "leads": 1240, "conversions": 187, "conversion_rate": "15.1%", "channel": "email",    "cost_usd": 8400,  "cost_per_conversion_usd": 44.9},
                {"name": "Spring Webinar Series","leads": 890,  "conversions": 134, "conversion_rate": "15.1%", "channel": "webinar",  "cost_usd": 5200,  "cost_per_conversion_usd": 38.8},
                {"name": "LinkedIn Outbound",    "leads": 2100, "conversions": 189, "conversion_rate": "9.0%",  "channel": "linkedin", "cost_usd": 14700, "cost_per_conversion_usd": 77.8},
                {"name": "SEO / Organic",        "leads": 3800, "conversions": 456, "conversion_rate": "12.0%", "channel": "organic",  "cost_usd": 0,     "cost_per_conversion_usd": 0},
            ],
            "totals": {
                "total_leads": 8030,
                "total_conversions": 966,
                "overall_conversion_rate": "12.0%",
                "total_spend_usd": 28300,
            },
        },
    },
}


# ── Seed ─────────────────────────────────────────────────────────────────────

def seed():
    print("Seeding vector documents...")
    for id, doc in DOCS.items():
        ingest_document(
            id=id,
            title=doc["title"],
            content=doc["content"],
            domain=doc["domain"],
            keywords=doc["keywords"],
            description=doc["description"],
            access_scope=doc["access_scope"],
        )
        print(f"  ✓ {id}: {doc['title']}")

    print("\nSeeding SQL data...")
    for id, entry in SQL_DATA.items():
        ingest_data(
            id=id,
            table_name=entry["table_name"],
            rows=entry["rows"],
            domain=entry["domain"],
            keywords=entry["keywords"],
            description=entry["description"],
            schema_def=entry["schema_def"],
            access_scope=entry["access_scope"],
        )
        print(f"  ✓ {id}: {entry['table_name']}")

    print("\nSeeding API sources...")
    for id, entry in API_SOURCES.items():
        register_source(
            id=id,
            source_name=entry["source_name"],
            url=entry["url"],
            domain=entry["domain"],
            keywords=entry["keywords"],
            description=entry["description"],
            access_scope=entry["access_scope"],
            cached_data=entry["cached_data"],
            retrieved_at=entry["retrieved_at"],
        )
        print(f"  ✓ {id}: {entry['source_name']}")

    print("\nDone. 6 entries seeded into Supabase.")


if __name__ == "__main__":
    seed()
