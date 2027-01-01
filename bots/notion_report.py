"""Saves the daily report card to Notion (Titi, Dec 31 2026). No orders, no Discord.

One page a day under "Belle Reports", which sits inside Titi's Trading page and is made the first time. A day that already has
its page is left alone, so a late or repeated run can never double it. Needs the GitHub secret NOTION_TOKEN (Titi adds it
herself) and that connection added to the Trading page. Without the key nothing is saved and the run carries on.
"""
import os
import re
import sys

import requests

API = "https://api.notion.com/v1"
TRADING = "3bd536eac7cd803f8c3bc0c4320eaae4"   # the Trading page
FOLDER = "Belle Reports"


def call(method, path, **kw):
    h = {"Authorization": f"Bearer {os.environ['NOTION_TOKEN'].strip()}", "Notion-Version": "2022-06-28"}
    r = requests.request(method, API + path, headers=h, timeout=20, **kw)
    if r.status_code >= 400:
        sys.exit(f"Notion said no ({r.status_code}): {r.json().get('message', '')[:300]}")
    return r.json()


def child(parent, title):
    """The id of the page with this title directly under parent, or None."""
    cur = None
    while True:
        j = call("GET", f"/blocks/{parent}/children", params={"page_size": 100, **({"start_cursor": cur} if cur else {})})
        for b in j["results"]:
            if b["type"] == "child_page" and b["child_page"]["title"] == title:
                return b["id"]
        if not j.get("has_more"):
            return None
        cur = j["next_cursor"]


def rich(text):
    """**bold** becomes bold. Notion takes up to 2,000 letters in one piece."""
    out = []
    for i, part in enumerate(re.split(r"\*\*", text)):
        for k in range(0, len(part), 2000):
            out.append({"type": "text", "text": {"content": part[k:k + 2000]}, "annotations": {"bold": i % 2 == 1}})
    return out


def blocks(sections):
    out = []
    for head, text in sections:
        if not text:
            continue
        out.append({"type": "heading_2", "heading_2": {"rich_text": rich(head)}})
        out += [{"type": "paragraph", "paragraph": {"rich_text": rich(p.strip("\n"))}} for p in re.split(r"\n{2,}", text) if p.strip()]
    return out


def create(parent, title, kids):
    return call("POST", "/pages", json={"parent": {"page_id": parent}, "children": kids[:100],
                                        "properties": {"title": {"title": [{"text": {"content": title}}]}}})["id"]


def save(title, sections):
    if not os.environ.get("NOTION_TOKEN", "").strip():
        print("NOTION_TOKEN is not set, report not saved to Notion")
        return
    folder = child(TRADING, FOLDER) or create(TRADING, FOLDER, [])
    if child(folder, title):
        print(f"{title} is already in Notion, nothing added")
        return
    kids = blocks(sections)
    page = create(folder, title, kids)
    for k in range(100, len(kids), 100):   # Notion takes 100 blocks at a time
        call("PATCH", f"/blocks/{page}/children", json={"children": kids[k:k + 100]})
    print(f"{title} saved to Notion")
