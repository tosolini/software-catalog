#!/usr/bin/env python3
"""Genera catalog.json a partire da manual.json + metadati GitHub.

Campi curati a mano (manuale.json):
  name, tagline, status, category, featured, order, icon, accent,
  screenshot, highlights, badges, license_override, link_override, hide

Campi automatici (GitHub API): description, language, license, topics,
homepage, repo_url, version/release, stars, archived, pushed_at.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANUAL_PATH = ROOT / "manual.json"
CATALOG_PATH = ROOT / "catalog.json"
API = "https://api.github.com"
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")

LICENSE_LABELS = {
    "AGPL-3.0": "AGPL-3.0",
    "GPL-3.0": "GPL-3.0",
    "GPL-2.0": "GPL-2.0",
    "LGPL-3.0": "LGPL-3.0",
    "MIT": "MIT",
    "Apache-2.0": "Apache-2.0",
    "BSD-3-Clause": "BSD-3-Clause",
    "MPL-2.0": "MPL-2.0",
    "OPL-1": "OPL-1",
}
INVALID_LICENSES = {None, "", "NOASSERTION", "OTHER"}


def api_get(url: str, optional: bool = False):
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "tosolini-software-catalog",
        "X-GitHub-Api-Version": "2022-11-28",
    })
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as exc:
        if optional and exc.code in (403, 404, 422):
            return None
        raise


def clean(value):
    if isinstance(value, str):
        value = value.strip()
        return value or None
    return value


def build_item(item: dict, manual: dict) -> dict:
    owner = manual["owner"]
    repo = item["repo"]
    repo_data = api_get(f"{API}/repos/{owner}/{repo}")
    release = api_get(f"{API}/repos/{owner}/{repo}/releases/latest", optional=True)

    license_raw = (repo_data.get("license") or {}).get("spdx_id")
    if license_raw in INVALID_LICENSES:
        license_raw = None
    license_label = (
        clean(item.get("license_override"))
        or LICENSE_LABELS.get(license_raw, license_raw)
        or manual.get("default_license")
    )

    homepage = clean(repo_data.get("homepage"))
    repo_url = repo_data.get("html_url") or f"https://github.com/{owner}/{repo}"
    link_override = clean(item.get("link_override"))
    primary_url = link_override or homepage or repo_url

    status_key = item.get("status") or "available"
    status_meta = manual["statuses"].get(status_key, manual["statuses"]["available"])
    category_key = item.get("category") or ""
    category_label = manual["categories"].get(category_key, category_key)

    version = clean((release or {}).get("tag_name"))
    release_url = clean((release or {}).get("html_url"))
    pushed = clean(repo_data.get("pushed_at"))

    return {
        "repo": repo,
        "name": item["name"],
        "tagline": item.get("tagline") or clean(repo_data.get("description")) or "",
        "description": clean(repo_data.get("description")),
        "status": status_key,
        "status_label": status_meta["label"],
        "status_tone": status_meta.get("tone", "ok"),
        "category": category_key,
        "category_label": category_label,
        "featured": bool(item.get("featured")),
        "order": int(item.get("order") or 1000),
        "icon": item.get("icon") or "📦",
        "accent": item.get("accent") or "#34d399",
        "screenshot": clean(item.get("screenshot")),
        "highlights": [h for h in (item.get("highlights") or []) if clean(h)],
        "badges": [b for b in (item.get("badges") or []) if clean(b)],
        "language": clean(repo_data.get("language")),
        "license": license_label,
        "version": version,
        "topics": list(repo_data.get("topics") or []),
        "repo_url": repo_url,
        "homepage": homepage,
        "link_override": link_override,
        "primary_url": primary_url,
        "release_url": release_url,
        "stars": int(repo_data.get("stargazers_count") or 0),
        "archived": bool(repo_data.get("archived")),
        "pushed_at": pushed,
        "updated_at": pushed[:10] if pushed else None,
    }


def main() -> int:
    manual = json.loads(MANUAL_PATH.read_text(encoding="utf-8"))
    items = [build_item(item, manual) for item in manual["items"] if not item.get("hide")]
    items.sort(key=lambda x: (not x["featured"], x["order"], x["name"].lower()))

    present_categories = {i["category"] for i in items}
    categories = [
        {"id": key, "label": label}
        for key, label in manual["categories"].items()
        if key in present_categories
    ]
    statuses = [
        {"id": key, "label": meta["label"], "tone": meta.get("tone", "ok")}
        for key, meta in manual["statuses"].items()
        if any(i["status"] == key for i in items)
    ]

    retired_manual = manual.get("retired") if isinstance(manual.get("retired"), dict) else {}
    retired_items = [str(name).strip() for name in (retired_manual.get("items") or []) if str(name).strip()]
    retired = {
        "title": retired_manual.get("title") or "Software dismessi",
        "note": retired_manual.get("note") or "",
        "items": retired_items,
    }

    payload = {"owner": manual["owner"], "categories": categories, "statuses": statuses, "retired": retired, "items": items}

    previous = None
    if CATALOG_PATH.exists():
        try:
            previous = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            previous = None

    if previous is not None and all(previous.get(k) == v for k, v in payload.items()):
        print("catalog.json invariato")
        return 0

    payload = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        **payload,
    }
    CATALOG_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"catalog.json aggiornato: {len(items)} software, {len(categories)} categorie")
    return 0


if __name__ == "__main__":
    sys.exit(main())
