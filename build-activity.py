#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Refresh the GitHub activity strip inside index.html.

Fetches the public repos of github.com/lo69t, keeps the ones this page is
allowed to show, and bakes a small strip into index.html between the
gh-strip markers. The page makes no request to github.com at runtime, so
re-run this and re-deploy to refresh the numbers:

    python3 build-activity.py

If the fetch fails, the markers are left empty and the strip does not render.
"""
import datetime
import json
import re
import sys
import urllib.request
from zoneinfo import ZoneInfo

API     = "https://api.github.com/users/lo69t/repos?per_page=100&sort=pushed"
PROFILE = "https://github.com/lo69t"
PAGE    = "index.html"
LIMIT   = 4
TZ      = ZoneInfo("Africa/Cairo")

# Public repos allowed on the page: a project card, or the projects hub.
# Left out on purpose: 3m / lo69t / lo69t.github.io (old branding), the two
# -guide repos, and the kit/library repos.
SHOW = {"projects", "axir", "invexa", "tafqeet",
        "store-demo", "restaurant-demo", "clinic-demo"}

AR = str.maketrans("0123456789", "\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669")

GH_ICON = ('<svg viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M8 0C3.58 0 0 '
           '3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94'
           '-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52'
           '.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 '
           '2.2.82a7.4 7.4 0 0 1 2-.27c.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56'
           '.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46'
           '.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8Z"/></svg>')

ARROW = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" '
         'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
         '<path d="M7 17 17 7"/><path d="M8 7h9v9"/></svg>')


def ar(n):
    return str(n).translate(AR)


def rel(dt, now):
    secs = (now - dt).total_seconds()
    if secs < 0:
        secs = 0
    mins = int(secs // 60)
    if mins < 60:
        if mins <= 1:
            return "دلوقتي"
        if mins <= 10:
            return "قبل %s دقايق" % ar(mins)
        return "قبل %s دقيقة" % ar(mins)
    hours = int(secs // 3600)
    if hours < 6:
        return {1: "قبل ساعة", 2: "قبل ساعتين"}.get(hours, "قبل %s ساعات" % ar(hours))
    days = (now.date() - dt.date()).days
    if days == 0:
        return "النهاردة"
    if days == 1:
        return "امبارح"
    if days <= 10:
        return "قبل %s أيام" % ar(days)
    if days <= 34:
        w = max(days // 7, 1)
        return {1: "قبل أسبوع", 2: "قبل أسبوعين"}.get(w, "قبل %s أسابيع" % ar(w))
    months = days // 30
    if months <= 11:
        return {1: "قبل شهر", 2: "قبل شهرين"}.get(months, "قبل %s شهور" % ar(months))
    years = max(days // 365, 1)
    return {1: "قبل سنة", 2: "قبل سنتين"}.get(years, "قبل %s سنين" % ar(years))


def fetch():
    req = urllib.request.Request(API, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "lo69t-site-build",
    })
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode("utf-8"))


def build_strip(repos, now):
    picked = [r for r in repos
              if not r.get("private") and r.get("name") in SHOW and r.get("pushed_at")]
    picked.sort(key=lambda r: r["pushed_at"], reverse=True)
    picked = picked[:LIMIT]
    if not picked:
        return ""

    items = []
    for r in picked:
        dt = datetime.datetime.fromisoformat(r["pushed_at"].replace("Z", "+00:00"))
        items.append(
            '        <li><a href="%s" target="_blank" rel="noopener">'
            '<b dir="ltr">%s</b><span>%s</span></a></li>'
            % (r["html_url"], r["name"], rel(dt.astimezone(TZ), now))
        )

    return (
        '    <div class="ghstrip r">\n'
        '      <span class="gh-lab">' + GH_ICON + 'آخر نشاط على GitHub</span>\n'
        '      <ul class="gh-list">\n' + "\n".join(items) + '\n      </ul>\n'
        '      <a class="gh-all" href="' + PROFILE + '" target="_blank" rel="noopener">الملف الشخصي' + ARROW + '</a>\n'
        '    </div>\n'
    )


def main():
    now = datetime.datetime.now(TZ)
    try:
        repos = fetch()
        block = build_strip(repos, now)
    except Exception as exc:                                  # noqa: BLE001
        print("fetch failed (%s); leaving the strip empty" % exc, file=sys.stderr)
        block = ""

    src = open(PAGE, encoding="utf-8").read()
    pattern = re.compile(r"<!-- gh-strip:start -->.*?<!-- gh-strip:end -->", re.S)
    if not pattern.search(src):
        print("gh-strip markers not found in %s" % PAGE, file=sys.stderr)
        return 1
    out = pattern.sub(lambda _m: "<!-- gh-strip:start -->\n" + block + "    <!-- gh-strip:end -->", src, count=1)
    open(PAGE, "w", encoding="utf-8").write(out)
    print("strip written: %d item(s)" % block.count("<li>"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
