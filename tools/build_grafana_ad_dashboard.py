#!/usr/bin/env python3
"""Build Grafana dashboard JSON for the AD host monitored by Zabbix."""

from __future__ import annotations

import json
from pathlib import Path


DS_UID = "ffis3otwq95vka"
DS_TYPE = "alexanderzobnin-zabbix-datasource"
HOST = "AD"
GROUP = "Linux servers"


def datasource() -> dict:
    return {"type": DS_TYPE, "uid": DS_UID}


def zabbix_target(ref_id: str, item: str, *, mode: int = 0, query_type: str = "0", show_problems: str | None = None, count: bool = False, min_severity: int = 0) -> dict:
    target = {
        "application": {"filter": ""},
        "countTriggersBy": "",
        "datasource": datasource(),
        "evaltype": "0",
        "functions": [],
        "group": {"filter": GROUP},
        "host": {"filter": HOST},
        "item": {"filter": item},
        "itemTag": {"filter": ""},
        "macro": {"filter": ""},
        "mode": mode,
        "options": {
            "count": count,
            "disableDataAlignment": False,
            "showDisabledItems": False,
            "skipEmptyValues": False,
            "useTrends": "default",
            "useZabbixValueMapping": False,
        },
        "proxy": {"filter": ""},
        "queryType": query_type,
        "refId": ref_id,
        "resultFormat": "time_series",
        "schema": 12,
        "table": {"skipEmptyValues": False},
        "tags": {"filter": ""},
        "textFilter": "",
        "trigger": {"filter": ""},
    }
    if show_problems:
        target["options"].update(
            {
                "acknowledged": 2,
                "hostProxy": False,
                "hostsInMaintenance": False,
                "limit": 1001,
                "minSeverity": min_severity,
                "sortProblems": "default",
                "useTimeRange": False,
            }
        )
        target["showProblems"] = show_problems
        target["triggers"] = {"acknowledged": 2, "count": count, "minSeverity": min_severity}
    return target


def thresholds(steps: list[tuple[str, float | None]]) -> dict:
    return {"mode": "absolute", "steps": [{"color": color, "value": value} for color, value in steps]}


def base_field(unit: str = "none", *, min_value: float | None = None, max_value: float | None = None, decimals: int | None = None) -> dict:
    data = {
        "color": {"mode": "palette-classic"},
        "custom": {
            "axisBorderShow": False,
            "axisCenteredZero": False,
            "axisColorMode": "text",
            "axisLabel": "",
            "axisPlacement": "auto",
            "barAlignment": 0,
            "barWidthFactor": 0.6,
            "drawStyle": "line",
            "fillOpacity": 15,
            "gradientMode": "none",
            "hideFrom": {"legend": False, "tooltip": False, "viz": False},
            "insertNulls": False,
            "lineInterpolation": "linear",
            "lineWidth": 2,
            "pointSize": 4,
            "scaleDistribution": {"type": "linear"},
            "showPoints": "never",
            "spanNulls": True,
            "stacking": {"group": "A", "mode": "none"},
            "thresholdsStyle": {"mode": "off"},
        },
        "mappings": [],
        "thresholds": thresholds([("green", None), ("red", 80)]),
        "unit": unit,
    }
    if min_value is not None:
        data["min"] = min_value
    if max_value is not None:
        data["max"] = max_value
    if decimals is not None:
        data["decimals"] = decimals
    return data


def stat_field(unit: str = "none", *, mappings: list[dict] | None = None, thresholds_value: dict | None = None, decimals: int | None = None) -> dict:
    data = {
        "mappings": mappings or [],
        "thresholds": thresholds_value or thresholds([("green", None)]),
        "unit": unit,
    }
    if decimals is not None:
        data["decimals"] = decimals
    return data


def panel_common(panel_id: int, title: str, panel_type: str, x: int, y: int, w: int, h: int) -> dict:
    return {
        "datasource": datasource(),
        "gridPos": {"h": h, "w": w, "x": x, "y": y},
        "id": panel_id,
        "pluginVersion": "12.4.2",
        "title": title,
        "type": panel_type,
    }


def stat_panel(panel_id: int, title: str, item: str, x: int, y: int, w: int, h: int, *, unit: str = "none", mappings: list[dict] | None = None, thresholds_value: dict | None = None, decimals: int | None = None) -> dict:
    p = panel_common(panel_id, title, "stat", x, y, w, h)
    p["fieldConfig"] = {"defaults": stat_field(unit, mappings=mappings, thresholds_value=thresholds_value, decimals=decimals), "overrides": []}
    p["options"] = {
        "colorMode": "background",
        "graphMode": "area",
        "justifyMode": "auto",
        "orientation": "auto",
        "percentChangeColorMode": "standard",
        "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
        "showPercentChange": False,
        "textMode": "auto",
        "wideLayout": True,
    }
    p["targets"] = [zabbix_target("A", item)]
    return p


def timeseries_panel(panel_id: int, title: str, items: list[str], x: int, y: int, w: int, h: int, *, unit: str = "none", min_value: float | None = None, max_value: float | None = None, decimals: int | None = None) -> dict:
    p = panel_common(panel_id, title, "timeseries", x, y, w, h)
    p["fieldConfig"] = {"defaults": base_field(unit, min_value=min_value, max_value=max_value, decimals=decimals), "overrides": []}
    p["options"] = {
        "legend": {"calcs": ["lastNotNull", "max"], "displayMode": "table", "placement": "bottom", "showLegend": True},
        "tooltip": {"mode": "multi", "sort": "desc"},
    }
    p["targets"] = [zabbix_target(chr(65 + idx), item) for idx, item in enumerate(items)]
    return p


def table_panel(panel_id: int, title: str, x: int, y: int, w: int, h: int) -> dict:
    p = panel_common(panel_id, title, "table", x, y, w, h)
    p["fieldConfig"] = {
        "defaults": {"custom": {"align": "auto", "cellOptions": {"type": "auto"}, "inspect": False}, "mappings": [], "thresholds": thresholds([("green", None)])},
        "overrides": [],
    }
    p["options"] = {
        "cellHeight": "sm",
        "footer": {"countRows": False, "fields": "", "reducer": ["sum"], "show": False},
        "showHeader": True,
    }
    p["targets"] = [zabbix_target("A", "", mode=4, query_type="4", show_problems="problems", count=False, min_severity=0)]
    return p


def row(panel_id: int, title: str, y: int) -> dict:
    return {"collapsed": False, "gridPos": {"h": 1, "w": 24, "x": 0, "y": y}, "id": panel_id, "panels": [], "title": title, "type": "row"}


def service_mappings() -> list[dict]:
    names = {
        "0": "Running",
        "1": "Paused",
        "2": "Start pending",
        "3": "Pause pending",
        "4": "Continue pending",
        "5": "Stop pending",
        "6": "Stopped",
        "7": "Unknown",
        "255": "No such service",
    }
    return [{"type": "value", "options": {value: {"text": text} for value, text in names.items()}}]


def service_panel(panel_id: int, title: str, item: str, x: int, y: int, w: int, h: int) -> dict:
    return stat_panel(
        panel_id,
        title,
        item,
        x,
        y,
        w,
        h,
        mappings=service_mappings(),
        thresholds_value=thresholds([("green", None), ("orange", 1), ("red", 6)]),
    )


def build_dashboard() -> dict:
    agent_mapping = [{"type": "value", "options": {"1": {"text": "Online"}}}]
    yes_ok = thresholds([("red", None), ("green", 1)])
    problem_threshold = thresholds([("green", None), ("yellow", 1), ("red", 3)])

    panels = [
        row(1, "Visao geral do AD", 0),
        stat_panel(2, "Agente Zabbix", "Zabbix agent ping", 0, 1, 4, 4, mappings=agent_mapping, thresholds_value=yes_ok),
        stat_panel(3, "Problemas abertos", "", 4, 1, 4, 4, thresholds_value=problem_threshold),
        stat_panel(4, "Uptime", "Uptime", 8, 1, 4, 4, unit="s"),
        stat_panel(5, "CPU atual", "CPU utilization", 12, 1, 4, 4, unit="percent", decimals=1, thresholds_value=thresholds([("green", None), ("yellow", 70), ("red", 90)])),
        stat_panel(6, "Memoria atual", "Memory utilization", 16, 1, 4, 4, unit="percent", decimals=1, thresholds_value=thresholds([("green", None), ("yellow", 75), ("red", 90)])),
        stat_panel(7, "Memoria total", "Total memory", 20, 1, 4, 4, unit="bytes"),
        row(8, "Performance", 5),
        timeseries_panel(9, "CPU - utilizacao e filas", ["CPU utilization", "CPU queue length"], 0, 6, 12, 8, unit="percent", min_value=0, max_value=100, decimals=1),
        timeseries_panel(10, "Memoria", ["Memory utilization", "Memory pages per second", "Memory page faults per second"], 12, 6, 12, 8, decimals=1),
        timeseries_panel(11, "Disco - leitura e escrita", ["0 C: E:: Disk read rate", "0 C: E:: Disk write rate"], 0, 14, 12, 8, unit="iops"),
        timeseries_panel(12, "Disco - latencia", ["0 C: E:: Disk read request avg waiting time", "0 C: E:: Disk write request avg waiting time"], 12, 14, 12, 8, unit="s", decimals=4),
        timeseries_panel(13, "Rede - trafego", ["Interface Intel(R) PRO/1000 MT Network Connection(Ethernet): Bits received", "Interface Intel(R) PRO/1000 MT Network Connection(Ethernet): Bits sent"], 0, 22, 12, 8, unit="bps"),
        timeseries_panel(14, "Rede - erros e descartes", ["Interface Intel(R) PRO/1000 MT Network Connection(Ethernet): Inbound packets with errors", "Interface Intel(R) PRO/1000 MT Network Connection(Ethernet): Outbound packets with errors", "Interface Intel(R) PRO/1000 MT Network Connection(Ethernet): Inbound packets discarded", "Interface Intel(R) PRO/1000 MT Network Connection(Ethernet): Outbound packets discarded"], 12, 22, 12, 8, unit="pps"),
        row(15, "Servicos criticos de Active Directory", 30),
        service_panel(16, "AD DS - NTDS", "State of service \"NTDS\" (Active Directory Domain Services)", 0, 31, 4, 4),
        service_panel(17, "DNS Server", "State of service \"DNS\" (DNS Server)", 4, 31, 4, 4),
        service_panel(18, "Kerberos - KDC", "State of service \"Kdc\" (Kerberos Key Distribution Center)", 8, 31, 4, 4),
        service_panel(19, "Netlogon", "State of service \"Netlogon\" (Netlogon)", 12, 31, 4, 4),
        service_panel(20, "DFSR", "State of service \"DFSR\" (DFS Replication)", 16, 31, 4, 4),
        service_panel(21, "AD Web Services", "State of service \"ADWS\" (Active Directory Web Services)", 20, 31, 4, 4),
        service_panel(22, "Windows Time", "State of service \"W32Time\" (Windows Time)", 0, 35, 4, 4),
        service_panel(23, "DHCP Server", "State of service \"DHCPServer\" (DHCP Server)", 4, 35, 4, 4),
        service_panel(24, "Firewall", "State of service \"mpssvc\" (Windows Defender Firewall)", 8, 35, 4, 4),
        service_panel(25, "WinRM", "State of service \"WinRM\" (Windows Remote Management (WS-Management))", 12, 35, 4, 4),
        service_panel(26, "Zabbix Agent 2", "State of service \"Zabbix Agent 2\" (Zabbix Agent 2)", 16, 35, 4, 4),
        service_panel(27, "Event Log", "State of service \"EventLog\" (Windows Event Log)", 20, 35, 4, 4),
        row(28, "Problemas e alertas", 39),
        table_panel(29, "Problemas ativos no AD", 0, 40, 24, 9),
    ]
    panels[2]["targets"] = [zabbix_target("A", "", mode=4, query_type="4", show_problems="problems", count=True, min_severity=0)]

    return {
        "annotations": {
            "list": [
                {
                    "builtIn": 1,
                    "datasource": {"type": "grafana", "uid": "-- Grafana --"},
                    "enable": True,
                    "hide": True,
                    "iconColor": "rgba(0, 211, 255, 1)",
                    "name": "Annotations & Alerts",
                    "type": "dashboard",
                }
            ]
        },
        "editable": True,
        "fiscalYearStartMonth": 0,
        "graphTooltip": 1,
        "id": None,
        "links": [
            {"asDropdown": False, "icon": "external link", "includeVars": False, "keepTime": False, "tags": [], "targetBlank": True, "title": "Zabbix Web", "tooltip": "Abrir Zabbix", "type": "link", "url": "http://172.19.0.4:8080/"},
        ],
        "liveNow": False,
        "panels": panels,
        "refresh": "1m",
        "schemaVersion": 41,
        "tags": ["zabbix", "active-directory", "lab", "ansible-lab"],
        "templating": {"list": []},
        "time": {"from": "now-6h", "to": "now"},
        "timepicker": {"refresh_intervals": ["30s", "1m", "5m", "15m"]},
        "timezone": "browser",
        "title": "AD - Active Directory via Zabbix",
        "uid": "ad-zabbix-lab",
        "version": 1,
        "weekStart": "",
    }


def main() -> None:
    output = Path("docs/grafana_ad_zabbix_dashboard.json")
    output.write_text(json.dumps(build_dashboard(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
