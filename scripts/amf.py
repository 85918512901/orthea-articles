#!/usr/bin/env python3
"""Ajoute dans orthea/articles.json les 5 derniers titres publiés par l'AMF.

Accord de l'AMF du 16/12/2026 (PRADA, réf. E2615616), à respecter :
- titres repris tels quels (jamais modifiés, aucun résumé) ;
- source, date de mise à jour et « ©Autorité des marchés financiers – droits réservés » affichées par l'app ;
- récupération une fois par jour, la nuit (heure de Paris) : voir .github/workflows/amf.yml ;
- seulement les 5 titres les plus récents : rien de plus de 5 ans n'est jamais gardé.

Lancé par GitHub Actions. Aucune dépendance : Python standard seulement.
"""
import email.utils
import hashlib
import html
import json
import pathlib
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

FEEDS = {
    "Actualité": "https://www.amf-france.org/fr/flux-rss/display/30",
    "Alertes et mises en garde": "https://www.amf-france.org/fr/flux-rss/display/28",
}
# 5 titres en tout : les 2 dernières alertes (les plus utiles aux épargnants) sont toujours gardées,
# le reste est pris parmi les actualités les plus récentes.
KEEP = 5
ALERTS = 2
CREDIT = "©Autorité des marchés financiers – droits réservés"
FILE = pathlib.Path(__file__).resolve().parent.parent / "orthea" / "articles.json"
PARIS = timezone(timedelta(hours=1))


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Orthea-articles (nuviacapital.fr) - 1 fois par nuit"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def clean_link(link):
    """Enlève les paramètres de suivi (at_medium, at_campaign…) : la page reste la même."""
    parts = urllib.parse.urlsplit(link.strip())
    query = [(k, v) for k, v in urllib.parse.parse_qsl(parts.query) if not k.startswith("at_")]
    return urllib.parse.urlunsplit(parts._replace(query=urllib.parse.urlencode(query)))


def items(xml_bytes):
    root = ET.fromstring(xml_bytes)
    for it in root.iter():
        if it.tag.split("}")[-1] != "item":
            continue
        fields = {child.tag.split("}")[-1]: (child.text or "").strip() for child in it}
        title = " ".join(html.unescape(fields.get("title", "")).split())  # espaces seulement, le texte reste le même
        link = fields.get("link", "")
        when = fields.get("pubDate", "")
        if not title or not link.startswith("https://www.amf-france.org/"):
            continue
        try:
            date = email.utils.parsedate_to_datetime(when)
        except (TypeError, ValueError):
            continue
        yield {"title": title, "link": clean_link(link), "date": date}


def main():
    by_feed = {}
    for name, url in FEEDS.items():
        try:
            by_feed[name] = sorted(items(fetch(url)), key=lambda i: i["date"], reverse=True)
        except Exception as e:  # un flux injoignable ne casse pas l'autre
            print(f"Flux « {name} » illisible : {e}", file=sys.stderr)
            by_feed[name] = []
    if not any(by_feed.values()):
        print("Aucun titre AMF lu : le fichier ne change pas.")
        return

    # Les 2 dernières alertes d'abord, puis les actualités les plus récentes jusqu'à 5 (sans doublon).
    chosen = {}
    for i in by_feed["Alertes et mises en garde"][:ALERTS]:
        chosen.setdefault(i["link"], i)
    for i in sorted(by_feed["Actualité"] + by_feed["Alertes et mises en garde"], key=lambda i: i["date"], reverse=True):
        if len(chosen) >= KEEP:
            break
        chosen.setdefault(i["link"], i)
    latest = sorted(chosen.values(), key=lambda i: i["date"], reverse=True)
    amf = [{
        "id": "amf-" + hashlib.sha1(i["link"].encode()).hexdigest()[:12],
        "date": i["date"].astimezone(PARIS).strftime("%Y-%m-%d"),
        "rubrique": "amf",
        "titre": i["title"],
        "lien": i["link"],
        "sources": ["AMF"],
        "credit": CREDIT,
    } for i in latest]

    feed = json.loads(FILE.read_text(encoding="utf-8"))
    own = [a for a in feed.get("articles", []) if a.get("rubrique") != "amf"]
    before = [a for a in feed.get("articles", []) if a.get("rubrique") == "amf"]
    if before == amf:
        print("Titres AMF inchangés.")
        return
    feed["articles"] = own + amf
    feed["maj"] = datetime.now(PARIS).replace(microsecond=0).isoformat()
    FILE.write_text(json.dumps(feed, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"{len(amf)} titres AMF à jour.")


if __name__ == "__main__":
    main()
