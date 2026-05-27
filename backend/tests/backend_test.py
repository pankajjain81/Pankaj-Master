"""Backend tests for Gap-Up Scanner API"""
import os
import pytest
import requests

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://bse-nse-scanner.preview.emergentagent.com').rstrip('/')


@pytest.fixture(scope="module")
def client():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


# Health check
def test_root(client):
    r = client.get(f"{BASE_URL}/api/", timeout=15)
    assert r.status_code == 200
    assert "message" in r.json()


# Scanner scan endpoint (real AI + fallback)
def test_scan_success(client):
    r = client.post(f"{BASE_URL}/api/scanner/scan",
                    json={"date": "2026-01-15", "market": "both"}, timeout=60)
    assert r.status_code == 200
    data = r.json()
    assert data["scan_date"] == "2026-01-15"
    assert isinstance(data["candidates"], list)
    assert data["total_candidates"] == len(data["candidates"])
    assert data["total_candidates"] >= 10
    c = data["candidates"][0]
    for k in ("rank", "company", "symbol", "key_catalyst", "estimated_gap_up", "signals", "sector"):
        assert k in c
    sig_keys = {"peer_beats", "sector_momentum", "analyst_upgrades", "volume_buildup",
                "order_wins", "fii_dii_flows", "technical_setup", "macro_tailwind"}
    assert sig_keys.issubset(set(c["signals"].keys()))
    assert all(isinstance(v, bool) for v in c["signals"].values())


def test_scan_bse_only(client):
    r = client.post(f"{BASE_URL}/api/scanner/scan",
                    json={"date": "2026-01-15", "market": "bse"}, timeout=60)
    assert r.status_code == 200
    assert r.json()["total_candidates"] >= 1


def test_scan_missing_date(client):
    r = client.post(f"{BASE_URL}/api/scanner/scan", json={"market": "both"}, timeout=15)
    assert r.status_code == 422


# History endpoint (persistence verification)
def test_history(client):
    r = client.get(f"{BASE_URL}/api/scanner/history?limit=5", timeout=15)
    assert r.status_code == 200
    data = r.json()
    assert "scans" in data
    assert isinstance(data["scans"], list)
    # After test_scan_success ran, history should have at least one entry
    if data["scans"]:
        s = data["scans"][0]
        assert "scan_date" in s
        assert "_id" not in s  # _id must be excluded
