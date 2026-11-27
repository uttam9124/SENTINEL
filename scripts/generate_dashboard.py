import json
from pathlib import Path

DATASOURCE = {
    "type": "prometheus",
    "uid": "sentinel-prometheus"
}

OUTPUT_FILE = (
    Path(__file__).resolve().parents[1]
    / "monitoring/grafana/dashboards/sentinel-dashboard.json"
)


def create_panel(
    panel_id, title, query, panel_type,
    x, y, w, h, unit="short",
    binary=False, error=False
):
    defaults = {
        "unit": unit,
        "color": {
            "mode": "thresholds" if panel_type == "stat"
            else "palette-classic"
        },
        "thresholds": {
            "mode": "absolute",
            "steps": [
                {"color": "green", "value": None}
            ]
        },
        "mappings": []
    }

    if binary:
        defaults["min"] = 0
        defaults["max"] = 1
        defaults["thresholds"]["steps"] = [
            {"color": "red", "value": None},
            {"color": "green", "value": 1}
        ]

        if panel_type == "stat":
            labels = (
                ("DOWN", "UP")
                if title == "Service Availability"
                else ("UNHEALTHY", "HEALTHY")
            )

            defaults["mappings"] = [
                {
                    "type": "value",
                    "options": {
                        "0": {
                            "text": labels[0],
                            "color": "red"
                        },
                        "1": {
                            "text": labels[1],
                            "color": "green"
                        }
                    }
                }
            ]

    if error:
        defaults["thresholds"]["steps"] = [
            {"color": "green", "value": None},
            {"color": "red", "value": 1}
        ]

    panel = {
        "id": panel_id,
        "title": title,
        "type": panel_type,
        "datasource": DATASOURCE,
        "gridPos": {
            "x": x,
            "y": y,
            "w": w,
            "h": h
        },
        "targets": [
            {
                "refId": "A",
                "expr": query,
                "datasource": DATASOURCE,
                "instant": panel_type == "stat",
                "range": panel_type != "stat"
            }
        ],
        "fieldConfig": {
            "defaults": defaults,
            "overrides": []
        },
        "options": {}
    }

    if panel_type == "stat":
        panel["options"] = {
            "colorMode": "value",
            "graphMode": "none",
            "textMode": "auto",
            "reduceOptions": {
                "calcs": ["lastNotNull"],
                "values": False
            }
        }
    else:
        defaults["custom"] = {
            "drawStyle": "line",
            "lineInterpolation": "stepAfter"
            if binary else "linear",
            "lineWidth": 2,
            "fillOpacity": 12,
            "showPoints": "never",
            "spanNulls": False
        }

        panel["options"] = {
            "legend": {
                "displayMode": "list",
                "placement": "bottom",
                "showLegend": True
            },
            "tooltip": {
                "mode": "multi"
            }
        }

    return panel


panels = [
    create_panel(
        1, "Application Health",
        'sentinel_application_health{job="sentinel-app"}',
        "stat", 0, 0, 8, 4, binary=True
    ),
    create_panel(
        2, "Service Availability",
        'up{job="sentinel-app"}',
        "stat", 8, 0, 8, 4, binary=True
    ),
    create_panel(
        3, "Total Incidents (Current Process)",
        "sum(sentinel_incidents_total)",
        "stat", 16, 0, 8, 4
    ),
    create_panel(
        4, "Total HTTP Requests",
        "sum(sentinel_http_requests_total)",
        "stat", 0, 4, 8, 4
    ),
    create_panel(
        5, "HTTP 5xx Errors",
        'sum(sentinel_http_requests_total{status=~"5.."}) or vector(0)',
        "stat", 8, 4, 8, 4, error=True
    ),
    create_panel(
        6, "Application Uptime",
        "sentinel_application_uptime_seconds",
        "stat", 16, 4, 8, 4, unit="s"
    ),
    create_panel(
        7, "Application Health History",
        "sentinel_application_health",
        "timeseries", 0, 8, 24, 8,
        binary=True
    ),
    create_panel(
        8, "HTTP Request Rate",
        "sum(rate(sentinel_http_requests_total[5m]))",
        "timeseries", 0, 16, 12, 8,
        unit="reqps"
    ),
    create_panel(
        9, "HTTP Error Rate",
        'sum(rate(sentinel_http_requests_total{status=~"5.."}[5m])) or vector(0)',
        "timeseries", 12, 16, 12, 8,
        unit="reqps"
    ),
    create_panel(
        10, "P95 Response Latency",
        "histogram_quantile(0.95, "
        "sum by (le) "
        "(rate(sentinel_http_request_duration_seconds_bucket[5m])))",
        "timeseries", 0, 24, 24, 8,
        unit="s"
    )
]

dashboard = {
    "id": None,
    "uid": "sentinel-operations",
    "title": "SENTINEL Operations Dashboard",
    "description": (
        "Application monitoring, incident detection "
        "and recovery visualization for SENTINEL."
    ),
    "tags": [
        "sentinel",
        "devops",
        "sre",
        "monitoring",
        "incident-response"
    ],
    "timezone": "browser",
    "schemaVersion": 39,
    "version": 1,
    "editable": False,
    "refresh": "15s",
    "time": {
        "from": "now-1h",
        "to": "now"
    },
    "panels": panels
}

OUTPUT_FILE.parent.mkdir(
    parents=True,
    exist_ok=True
)

OUTPUT_FILE.write_text(
    json.dumps(dashboard, indent=2),
    encoding="utf-8"
)

print("SENTINEL dashboard generated successfully!")
print(f"Dashboard file: {OUTPUT_FILE}")
print(f"Dashboard panels: {len(panels)}")
