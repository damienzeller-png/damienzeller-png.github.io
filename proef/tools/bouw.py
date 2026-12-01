#!/usr/bin/env python3
"""Maakt van de inhoud in proef/data echte pagina's, zodat elk stuk een eigen adres heeft.

Gebruik: python proef/tools/bouw.py   (vanuit de map van de website-repo, na importeer.py)

- Elk stuk krijgt een pagina op hetzelfde adres als op hartvoordenhaag.nl (bijvoorbeeld proef/motie/<naam>/index.html),
  met titel, omschrijving en foto voor zoekmachines en voor het voorbeeld als iemand de link deelt in WhatsApp of op Facebook.
  De tekst staat er al in; app.js maakt er daarna de volledige pagina van.
- De vaste pagina's (nieuws/, raadswerk/vragen/, fractie/<naam>/ ...) krijgen een eigen index.html.
- Oude adressen van hartvoordenhaag.nl die anders heten (fractieleden/, kandidaat/, stadsdeel/, expats/ ...) sturen door.
- sitemap.xml, feed.xml (RSS) en 404.html (voor adressen die niet bestaan) komen erbij.
Schrijft alleen bestanden die echt veranderen, en ruimt pagina's op van stukken die er niet meer zijn.

Na de overstap naar hartvoordenhaag.nl: zet BASE op "/", SITE op "https://www.hartvoordenhaag.nl" en PROEF op False,
en zet in kader.js HVDH.BASE op "/".
"""
import datetime
import html
import json
import os
import re
import sys
import unicodedata
import urllib.request

BASE = "/proef/"
API = "https://hvdh-proef.damienzeller.workers.dev"  # de Worker met wat de redactie zelf plaatst
SITE = "https://damienzeller.nl"
PROEF = True
NAAM = "Hart voor Den Haag"
STANDAARD_BEELD = SITE + BASE + "beeld/groep.jpg"

MAP = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))  # proef/
REPO = os.path.dirname(MAP)
DATA = os.path.join(MAP, "data")
LIJST = os.path.join(MAP, "tools", "gegenereerd.txt")  # welke pagina's dit script maakte, om op te ruimen

STADSDELEN = ["Centrum", "Escamp", "Haagse Hout", "Laak", "Leidschenveen-Ypenburg", "Loosduinen", "Scheveningen", "Segbroek"]
ONDERWERPEN = ["Veiligheid", "Wonen en bouwen", "Verkeer en parkeren", "Zorg en welzijn", "Onderwijs en jeugd", "Economie en ondernemers",
               "Groen en leefbaarheid", "Cultuur en sport", "Geld en bestuur", "Asiel en opvang"]
SOORT = {
    "nieuws": ("Nieuws", "nieuws/", "Nieuws"), "succes": ("Succes", "successen/", "Successen"),
    "motie": ("Motie", "raadswerk/", "Moties"), "amendement": ("Amendement", "raadswerk/amendementen/", "Amendementen"),
    "raadsvraag": ("Schriftelijke vragen", "raadswerk/vragen/", "Schriftelijke vragen"),
    "spreektekst": ("Spreektekst", "raadswerk/spreekteksten/", "Spreekteksten"), "petitie": ("Petitie", "petities/", "Petities"),
    "vacature": ("Vacature", "vacatures/", "Vacatures"),
}
MAAND = ["januari", "februari", "maart", "april", "mei", "juni", "juli", "augustus", "september", "oktober", "november", "december"]

# vaste pagina's: adres, titel, omschrijving
VAST = [
    ("", NAAM, "De grootste lokale partij van Den Haag. Ombudspolitiek in alle acht stadsdelen."),
    ("nieuws/", "Nieuws", "Wat Hart voor Den Haag doet in de raad en in de wijk."),
    ("successen/", "Successen", "Wat ombudspolitiek opleverde: besluiten, oplossingen en opgeknapte plekken."),
    ("raadswerk/", "Moties", "Alle moties van Hart voor Den Haag in de Haagse gemeenteraad sinds 2012."),
    ("raadswerk/amendementen/", "Amendementen", "Alle amendementen van Hart voor Den Haag in de Haagse gemeenteraad."),
    ("raadswerk/vragen/", "Schriftelijke vragen", "Alle schriftelijke vragen van Hart voor Den Haag aan het college sinds 2012."),
    ("raadswerk/spreekteksten/", "Spreekteksten", "Wat raadsleden van Hart voor Den Haag zeggen in de raad en in commissies."),
    ("petities/", "Petities", "Petities van Hagenaars. Teken mee."),
    ("stadsdelen/", "Uw stadsdeel", "Uw raadsleden, spreekuren en wat we doen in uw stadsdeel."),
    ("fractie/", "Onze mensen", "De zestien raadsleden van Hart voor Den Haag en waar ze over gaan."),
    ("wethouders/", "Wethouders", "De wethouders van Hart voor Den Haag in het Haagse college."),
    ("bestuur/", "Bestuur", "Het bestuur van Vereniging Groep de Mos, met jaarverslagen en jaarcijfers."),
    ("standpunten/", "Standpunten", "Waar Hart voor Den Haag voor staat, en wat we ervoor doen in de raad."),
    ("onderwerpen/", "Dossiers", "Alles wat Hart voor Den Haag doet per onderwerp."),
    ("agenda/", "Agenda en spreekuren", "Spreekuren, wijkschouwen en bijeenkomsten van Hart voor Den Haag."),
    ("agenda/aanmelden/", "Aanmelden", "Meld u aan voor een spreekuur of bijeenkomst."),
    ("doe-mee/", "Doe mee", "Help mee in uw eigen buurt. Een uur per maand helpt al."),
    ("vacatures/", "Vacatures", "Werken of vrijwilligen voor Hart voor Den Haag."),
    ("contact/", "Contact", "Bel, mail of stuur een bericht aan de fractie van Hart voor Den Haag."),
    ("contact/melding/", "Meld een probleem", "Iets mis in uw buurt? Meld het bij het ombudsteam van Hart voor Den Haag."),
    ("melding-status/", "Hoe staat mijn melding ervoor?", "Bekijk met uw kenmerk hoe het staat met uw melding bij het ombudsteam van Hart voor Den Haag."),
    ("lid/", "Word lid", "Word lid van Hart voor Den Haag, vanaf € 12,50 per jaar."),
    ("doneren/", "Doneren", "Steun Hart voor Den Haag met een gift."),
    ("zoeken/", "Zoeken", "Zoek in al het nieuws en raadswerk van Hart voor Den Haag sinds 2012."),
    ("pers/", "Pers", "Persberichten, contact en beeld voor journalisten."),
    ("podcast/", "Podcast Den Haag Inside", "Den Haag Inside, de podcast van Hart voor Den Haag: alle afleveringen en een vraag voor de volgende."),
    ("english/", "Hart voor Den Haag in English", "The largest local party in The Hague."),
    ("privacy/", "Privacy", "Hoe Hart voor Den Haag met uw gegevens omgaat."),
    ("toegankelijkheid/", "Toegankelijkheid", "Hoe we deze site voor iedereen bruikbaar maken."),
    ("bedankt/lid/", "Dank u wel", "Welkom bij Hart voor Den Haag."),
    ("bedankt/doneren/", "Dank u wel", "Dank voor uw gift."),
]
# oude pagina's van hartvoordenhaag.nl met een ander adres op de nieuwe site
DOOR = {
    "onze-wethouders/": "wethouders/", "onze-fractie/": "fractie/", "ik-word-lid/": "lid/", "kandidaten/": "fractie/",
    "expats/": "english/", "poster-bestellen/": "doe-mee/", "hartelijk-dank-voor-uw-donatie/": "bedankt/doneren/", "feed/": "feed.xml",
}

e = lambda s: html.escape(str(s or ""), quote=True)


def slug(s):
    s = "".join(c for c in unicodedata.normalize("NFD", str(s).lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def datum_nl(iso):
    j, m, d = iso[:10].split("-")
    return f"{int(d)} {MAAND[int(m) - 1]} {j}"


def lees(naam, standaard=None):
    pad = os.path.join(DATA, naam)
    if not os.path.exists(pad):
        return standaard
    with open(pad, encoding="utf-8") as f:
        return json.load(f)


def kort(t, n=158):
    t = re.sub(r"\s+", " ", str(t or "")).strip()
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def pagina(pad, titel, beschrijving, inhoud="", beeld="", stuk_id="", ld=None, soort_og="website", extra="", kaal=False):
    url = SITE + BASE + pad
    volle_titel = f"{titel} | {NAAM}" if titel != NAAM else NAAM
    if PROEF:
        volle_titel += " (proef)"
    kop = [
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">',
        '<meta name="robots" content="noindex, nofollow">' if PROEF else "",
        f"<title>{e(volle_titel)}</title>",
        f'<meta name="description" content="{e(beschrijving)}">',
        f'<link rel="canonical" href="{e(url)}">',
        f'<meta property="og:site_name" content="{NAAM}">',
        f'<meta property="og:type" content="{soort_og}">',
        f'<meta property="og:title" content="{e(titel)}">',
        f'<meta property="og:description" content="{e(beschrijving)}">',
        f'<meta property="og:url" content="{e(url)}">',
        f'<meta property="og:image" content="{e(beeld or STANDAARD_BEELD)}">',
        '<meta property="og:locale" content="nl_NL">',
        '<meta name="twitter:card" content="summary_large_image">',
        '<meta name="theme-color" content="#FFFFFF">',
        '<meta name="color-scheme" content="light only">',
        f'<link rel="icon" href="{BASE}beeld/favicon.png">',
        f'<link rel="alternate" type="application/rss+xml" title="Nieuws van {NAAM}" href="{BASE}feed.xml">',
        f'<link rel="preload" href="{BASE}lettertype/lexend-latin.woff2" as="font" type="font/woff2" crossorigin>',
        f'<link rel="preload" href="{BASE}lettertype/archivo-latin.woff2" as="font" type="font/woff2" crossorigin>',
        f'<link rel="stylesheet" href="{BASE}app.css">',
        f'<script src="{BASE}kader.js"></script>',
        extra,
    ]
    if ld:
        kop.append('<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace("</", "<\\/") + "</script>")
    data = f' data-stuk="{e(stuk_id)}"' if stuk_id else ""
    return ("<!doctype html>\n<html lang=\"nl\">\n<head>\n" + "\n".join(k for k in kop if k) + "\n</head>\n<body>\n<hvdh-kop></hvdh-kop>\n"
            f'<main id="inhoud" tabindex="-1"><noscript><p class="wrap" style="padding-block:16px">Deze site werkt het best met JavaScript aan. '
            'Bel de fractie op <a href="tel:+31623462139">06 234 621 39</a> of mail <a href="mailto:hartvoordenhaag@denhaag.nl">hartvoordenhaag@denhaag.nl</a>.</p></noscript>'
            f'<div id="app"{data}>{inhoud or (LADEN if kaal else kop_html(e(titel), onder=f"<p>{e(beschrijving)}</p>") + LADEN)}</div></main>\n'
            f'<hvdh-voet></hvdh-voet>\n<script src="{BASE}app.js" defer></script>\n</body>\n</html>\n')


LADEN = '<p class="wrap laden-tekst">Even laden…</p>'


def kop_html(titel, kruimel="", onder=""):
    return (f'<div class="pagina-kop"><svg class="kop-lijnen" aria-hidden="true"></svg><div class="wrap">'
            f'{f"<p class=\"kruimel\">{kruimel}</p>" if kruimel else ""}<h1 tabindex="-1">{titel}</h1>{onder}</div></div>')


def stuk_html(d):
    naam, lijst, lijst_naam = SOORT[d["soort"]]
    kruimel = f'<a href="{BASE}">Home</a> / <a href="{BASE}{lijst}">{e(lijst_naam)}</a>'
    delen = []
    if d.get("stadsdelen"):
        delen.append(f'<span class="plek">{e(" en ".join(d["stadsdelen"]))}</span>')
    if d["soort"] not in ("nieuws", "succes", "petitie"):
        delen.append(f"<span>{e(naam)}</span>")
    if d.get("indiener"):
        delen.append(f"<span>{e(d['indiener'])}</span>")
    if d.get("status"):
        delen.append(f'<span class="status">{e(d["status"])}</span>')
    delen.append(f'<time datetime="{e(d["datum"])}">{datum_nl(d["datum"])}</time>')
    titel = re.sub(r"(?i)^petitie:\s*", "", d["titel"]) if d["soort"] == "petitie" else d["titel"]
    titel = titel[:1].upper() + titel[1:]
    beeld = f'<span class="poster-lijst artikel-beeld"><img src="{e(d["beeld"])}" alt="" decoding="async"></span>' if d.get("beeld") else ""
    tekst = d.get("html") or f"<p>{e(d.get('samenvatting'))}</p>"
    return (kop_html(e(titel), kruimel, f'<p class="bijschrift">{"".join(delen)}</p>') +
            f'<section class="wit"><div class="wrap"><article class="artikel">{beeld}<div class="artikel-tekst" style="margin-top:18px">{tekst}</div></article></div></section>')


# Lijsten en de voorpagina staan vooraf in de HTML (de eerste twintig stukken), zodat er meteen iets te lezen is,
# ook zonder JavaScript of met een trage verbinding. app.js bouwt de pagina daarna opnieuw op, met filters en Meer laden.
LIJSTEN = {"nieuws/": ("nieuws", "nieuws.json"), "successen/": ("succes", "successen.json"), "raadswerk/": ("motie", "moties.json"),
           "raadswerk/amendementen/": ("amendement", "amendementen.json"), "raadswerk/vragen/": ("raadsvraag", "raadsvragen.json"),
           "raadswerk/spreekteksten/": ("spreektekst", "spreekteksten.json")}


def bijschrift_html(d, met_soort=False):
    delen = []
    if d.get("stadsdelen"):
        delen.append(f'<span class="plek">{e(" en ".join(d["stadsdelen"]))}</span>')
    if met_soort:
        delen.append(f"<span>{e(SOORT[d['soort']][0])}</span>")
    if d.get("indiener"):
        delen.append(f"<span>{e(d['indiener'])}</span>")
    if d.get("status"):
        delen.append(f'<span class="status">{e(d["status"])}</span>')
    delen.append(f'<time datetime="{e(d["datum"])}">{datum_nl(d["datum"])}</time>')
    return f'<p class="bijschrift">{"".join(delen)}</p>'


def vooraf_lijst(pad, titel, beschrijving, n=20):
    soort, bestand = LIJSTEN[pad]
    items = sorted(lees(bestand, []) or [], key=lambda d: d.get("datum", ""), reverse=True)[:n]
    if not items:
        return ""
    rijen = "".join(f'<li class="log-item zonder-beeld"><div class="log-tekst"><h3><a href="{BASE}{e(d.get("p") or "s/" + d["id"] + "/")}" data-stuk="{e(d["id"])}">{e(d["titel"])}</a></h3>'
                    f'{bijschrift_html(d)}{f"<p class=\"sam\">{e(kort(d.get('samenvatting'), 220))}</p>" if d.get("samenvatting") else ""}</div></li>' for d in items)
    return (kop_html(e(titel), "", f"<p>{e(beschrijving)}</p>") +
            f'<section class="wit"><div class="wrap"><h2 class="verborgen">Berichten</h2><ol class="log vooraf">{rijen}</ol>'
            f'<p class="leeg" style="margin-top:22px">De twintig nieuwste stukken. Filteren en ouder werk: even geduld, de pagina laadt.</p></div></section>')


def eerste_foto(pad):
    """De bovenste foto van een lijst is het grootste beeld (LCP). Die laten we meteen laden, met de verbinding naar
    hartvoordenhaag.nl al open, in plaats van pas als app.js de lijst getekend heeft."""
    soort, bestand = LIJSTEN[pad]
    items = sorted(lees(bestand, []) or [], key=lambda d: d.get("datum", ""), reverse=True)
    d = next((d for d in items[:1] if d.get("beeld")), None)
    if not d:
        return ""
    groot, klein = d["beeld"], d.get("beeld_klein") or d["beeld"]
    bron = re.match(r"https?://[^/]+", groot)
    return ((f'<link rel="preconnect" href="{e(bron.group(0))}">\n' if bron else "") +
            f'<link rel="preload" as="image" href="{e(klein)}" media="(max-width: 760px)" fetchpriority="high">\n'
            f'<link rel="preload" as="image" href="{e(groot)}" media="(min-width: 761px)" fetchpriority="high">')


def vooraf_voorpagina():
    nieuws = sorted(lees("nieuws.json", []) or [], key=lambda d: d.get("datum", ""), reverse=True)[:6]
    vandaag = datetime.date.today().isoformat()
    agenda = sorted((a for a in (lees("agenda.json", []) or []) if a.get("datum", "") >= vandaag), key=lambda a: a.get("datum", "") + (a.get("tijd") or ""))[:3]
    # dezelfde opbouw als pagina.home in app.js, zodat de opening niet verspringt als het script het overneemt
    held = (f'<section class="held held-vol" aria-labelledby="titel"><div class="held-bg"><picture><source media="(max-width: 760px)" srcset="{BASE}beeld/groep-film-800.webp">'
            f'<img src="{BASE}beeld/groep-film.webp" alt="" width="1200" height="801" fetchpriority="high"></picture></div>'
            '<div class="wrap held-in"><h1 id="titel" tabindex="-1">Hart voor <span>Den Haag</span></h1>'
            '<p class="held-rol">De grootste lokale partij van Den Haag</p><p class="intro">Zestien raadsleden zetten zich elke dag in voor een veilige, schone en leefbare stad.</p>'
            f'<div class="knoppen"><a class="knop geel" href="{BASE}lid/">Word lid vanaf € 12,50 per jaar</a><a class="knop rand" href="{BASE}contact/melding/">Meld een probleem</a></div></div></section>')
    ag = "".join(f'<li><h3>{e(a["titel"])}</h3><p class="bijschrift"><time datetime="{e(a["datum"])}">{datum_nl(a["datum"])}</time>'
                 f'{f"<span>{e(a.get('tijd'))} uur</span>" if a.get("tijd") else ""}<span>{e(a.get("plek", ""))}</span></p></li>' for a in agenda)
    rijen = "".join(f'<li class="log-item zonder-beeld"><div class="log-tekst"><h3><a href="{BASE}{e(d.get("p") or "s/" + d["id"] + "/")}" data-stuk="{e(d["id"])}">{e(d["titel"])}</a></h3>{bijschrift_html(d)}</div></li>' for d in nieuws)
    return (held + (f'<section class="binnenkort"><div class="wrap"><h2>Binnenkort</h2><ul class="stukken">{ag}</ul></div></section>' if ag else "") +
            f'<section><div class="wrap"><h2>De afgelopen weken</h2><ol class="log vooraf">{rijen}</ol></div></section>')


def tellingen(index, aanpassingen=None):
    """Aantallen per soort, stadsdeel en onderwerp voor de filters op de site (sleutel "stadsdeel|onderwerp", leeg = alles)."""
    uit = {}
    for i in index:
        s = uit.setdefault(i["s"], {})
        sds = [""] + list(i.get("sd") or [])
        os_ = [""] + list(i.get("o") or [])
        for sd in sds:
            for o in os_:
                k = f"{sd}|{o}"
                s[k] = s.get(k, 0) + 1
    return uit


def schrijf(pad_rel, inhoud, gemaakt):
    """pad_rel is relatief aan proef/ (bijvoorbeeld 'motie/x/index.html'). Schrijft alleen als het anders is."""
    pad = os.path.join(MAP, pad_rel)
    gemaakt.add(pad_rel)
    if os.path.exists(pad):
        with open(pad, encoding="utf-8") as f:
            if f.read() == inhoud:
                return 0
    os.makedirs(os.path.dirname(pad), exist_ok=True)
    with open(pad, "w", encoding="utf-8") as f:
        f.write(inhoud)
    return 1


def doorsturen(naar, titel="Deze pagina is verhuisd"):
    doel = BASE + naar
    return ("<!doctype html>\n<html lang=\"nl\">\n<head>\n<meta charset=\"utf-8\">\n" + ('<meta name="robots" content="noindex">\n' if PROEF else "") +
            f'<title>{e(titel)}</title>\n<link rel="canonical" href="{e(SITE + doel)}">\n<meta http-equiv="refresh" content="0; url={e(doel)}">\n'
            f'<script>location.replace({json.dumps(doel)} + location.search + location.hash)</script>\n</head>\n<body>\n'
            f'<p>Deze pagina staat nu op <a href="{e(doel)}">{e(SITE + doel)}</a>.</p>\n</body>\n</html>\n')


def deel_doorsturen(d, titel, beschrijving, beeld):
    """Kort adres s/<id>/ (zoeken en de app gebruiken het): deelkaart met titel, tekst en foto van het stuk zelf,
    canonical naar het gewone adres, en de bezoeker gaat meteen door. Zo geeft s/<id>/ geen 404 meer bij delen of in Google."""
    doel = BASE + d["p"]
    url = SITE + doel
    return ("<!doctype html>\n<html lang=\"nl\">\n<head>\n<meta charset=\"utf-8\">\n<meta name=\"robots\" content=\"noindex\">\n"
            f"<title>{e(titel)} | {NAAM}</title>\n"
            f'<meta name="description" content="{e(beschrijving)}">\n<link rel="canonical" href="{e(url)}">\n'
            f'<meta property="og:site_name" content="{NAAM}">\n<meta property="og:type" content="article">\n'
            f'<meta property="og:title" content="{e(titel)}">\n<meta property="og:description" content="{e(beschrijving)}">\n'
            f'<meta property="og:url" content="{e(url)}">\n<meta property="og:image" content="{e(beeld or STANDAARD_BEELD)}">\n'
            '<meta property="og:locale" content="nl_NL">\n<meta name="twitter:card" content="summary_large_image">\n'
            f'<meta http-equiv="refresh" content="0; url={e(doel)}">\n'
            f'<script>location.replace({json.dumps(doel)} + location.search + location.hash)</script>\n</head>\n<body>\n'
            f'<p><a href="{e(doel)}">{e(titel)}</a></p>\n</body>\n</html>\n')


def eigen_berichten():
    """Wat de redactie in de beheeromgeving plaatste (nieuws, succes, petitie, vacature). Geeft None als de Worker
    niet antwoordt; dan blijven de eerder gemaakte pagina's staan.
    Start de Worker deze bouw zelf na publiceren, dan staat in VERWACHT bijvoorbeeld "w123:publiceer" of "w123:weg".
    De Worker houdt zijn lijst tot 30 seconden vast, dus dan wachten we tot het bericht er is (of weg is)."""
    verwacht = os.environ.get("VERWACHT", "").strip()
    vid, _, actie = verwacht.partition(":")
    items = None
    for poging in range(8 if vid else 1):
        try:
            with urllib.request.urlopen(urllib.request.Request(API + "/inhoud", headers={"User-Agent": "hvdh-bouw", "Cache-Control": "no-cache"}), timeout=20) as r:
                items = json.load(r).get("items") or []
        except Exception as fout:
            print(f"Eigen berichten niet opgehaald ({fout})")
            items = None
        if not vid or items is None:
            break
        aanwezig = any("w" + str(i.get("id")) == vid for i in items)
        if aanwezig == (actie == "publiceer"):
            break
        print(f"{vid} nog niet {'zichtbaar' if actie == 'publiceer' else 'weg'} bij de Worker, even wachten")
        import time
        time.sleep(8)
    if items is None:
        print("Bestaande pagina's blijven staan")
        return None
    uit = []
    for i in items:
        if not i.get("id") or not i.get("titel") or i.get("soort") not in SOORT:
            continue
        tekst = i.get("html") or "".join(f"<p>{e(p)}</p>" for p in re.split(r"\n{2,}", i.get("tekst") or "") if p.strip())
        kaal = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", tekst)).strip()
        sd = i.get("stadsdelen") or ([i["stadsdeel"]] if i.get("stadsdeel") else [])
        uit.append({"id": "w" + str(i["id"]), "soort": i["soort"], "titel": i["titel"], "datum": (i.get("datum") or datetime.date.today().isoformat())[:10],
                    "samenvatting": i.get("samenvatting") or kaal[:240], "html": tekst, "stadsdelen": sd,
                    "beeld": f"{API}/foto/{i['foto']}" if i.get("foto") else "", "p": f"s/w{i['id']}/"})
    return uit


def main():
    index = lees("zoekindex.json", [])
    levend = {i["id"] for i in index}
    fractie = lees("fractie.json", [])
    kandidaten = lees("archief/kandidaten.json", [])
    gemaakt, nieuw = set(), 0

    # vaste pagina's
    # voorpagina: de foto onder de film is het grootste beeld, dus die laden we meteen
    film = (f'<link rel="preload" as="image" href="{BASE}beeld/groep-film-800.webp" media="(max-width: 760px)">\n'
            f'<link rel="preload" as="image" href="{BASE}beeld/groep-film.webp" media="(min-width: 761px)">')
    for pad, titel, beschrijving in VAST:
        inhoud = vooraf_voorpagina() if pad == "" else vooraf_lijst(pad, titel, beschrijving) if pad in LIJSTEN else ""
        extra = film if pad == "" else eerste_foto(pad) if pad in LIJSTEN else ""
        nieuw += schrijf(pad + "index.html", pagina(pad, titel, beschrijving, inhoud, extra=extra), gemaakt)
    # lichte zoekindex zonder tekstknipsel: daarmee staan de eerste zoekresultaten er op een trage verbinding veel eerder
    licht = [{k: v for k, v in i.items() if k != "x"} for i in index]
    nieuw += schrijf("data/zoektitels.json", json.dumps(licht, ensure_ascii=False, separators=(",", ":")), set())
    nieuw += schrijf("data/tellingen.json", json.dumps(tellingen(index), ensure_ascii=False, separators=(",", ":"), sort_keys=True), set())
    for sd in STADSDELEN:
        pad = f"stadsdelen/{slug(sd)}/"
        nieuw += schrijf(pad + "index.html", pagina(pad, f"Hart voor Den Haag in {sd}", f"Raadsleden, spreekuren en wat Hart voor Den Haag doet in {sd}."), gemaakt)
        nieuw += schrijf(f"stadsdeel/{slug(sd)}/index.html", doorsturen(pad), gemaakt)
    for o in ONDERWERPEN:
        pad = f"onderwerpen/{slug(o)}/"
        nieuw += schrijf(pad + "index.html", pagina(pad, f"Dossier {o.lower()}", f"Wat Hart voor Den Haag vindt en doet op het gebied van {o.lower()}."), gemaakt)
    for f in fractie:
        pad = f"fractie/{slug(f['naam'])}/"
        pf = ", ".join(f.get("portefeuilles", [])[:4])
        nieuw += schrijf(pad + "index.html", pagina(pad, f["naam"], kort(f"{f.get('functie') or 'Raadslid'} voor Hart voor Den Haag." + (f" Portefeuilles: {pf}." if pf else "")), beeld=f.get("beeld", ""), soort_og="profile"), gemaakt)
        oud = re.sub(r"^https?://[^/]+/", "", f.get("link", ""))
        if oud.startswith("fractieleden/"):
            nieuw += schrijf(oud.rstrip("/") + "/index.html", doorsturen(pad), gemaakt)
    leden = {slug(f["naam"]) for f in fractie}
    for k in kandidaten:
        oud = re.sub(r"^https?://[^/]+/", "", k.get("link", ""))
        if oud.startswith("kandidaat/"):
            s = slug(re.sub(r"^\s*\d+[.)]?\s*", "", k.get("naam", "")))
            nieuw += schrijf(oud.rstrip("/") + "/index.html", doorsturen(f"fractie/{s}/" if s in leden else "fractie/"), gemaakt)
    for oud, naar in DOOR.items():
        nieuw += schrijf(oud + "index.html", doorsturen(naar), gemaakt)

    # één pagina per stuk, op het oude adres
    stukken = []
    stukmap = os.path.join(DATA, "stuk")
    for naam in sorted(os.listdir(stukmap)):
        if not naam.endswith(".json"):
            continue
        with open(os.path.join(stukmap, naam), encoding="utf-8") as f:
            d = json.load(f)
        if d["id"] not in levend or not d.get("p") or d["soort"] not in SOORT:
            continue
        stukken.append(d)
        titel = re.sub(r"(?i)^petitie:\s*", "", d["titel"]) if d["soort"] == "petitie" else d["titel"]
        titel = titel[:1].upper() + titel[1:]
        # rommeltitels uit het oude archief (zoals "1 / 2Voorzitter,") niet in de sitemap en niet in zoekmachines
        d["rommel"] = bool(re.match(r"^\s*\d+\s*/\s*\d+", titel) or re.match(r"^[\W\d_]*$", titel) or (len(titel) < 25 and titel.rstrip().endswith(",")))
        ld = {"@context": "https://schema.org", "@type": "NewsArticle", "headline": kort(titel, 110), "datePublished": d["datum"],
              "inLanguage": "nl", "mainEntityOfPage": SITE + BASE + d["p"], "publisher": {"@type": "Organization", "name": NAAM, "logo": {"@type": "ImageObject", "url": SITE + BASE + "beeld/logo.svg"}}}
        if d.get("beeld"):
            ld["image"] = [d["beeld"]]
        if d.get("indiener"):
            ld["author"] = [{"@type": "Person", "name": n.strip()} for n in d["indiener"].split(" en ")]
        nieuw += schrijf(d["p"] + "index.html", pagina(d["p"], titel, kort(d.get("samenvatting")), stuk_html(d), d.get("beeld_klein") or d.get("beeld", ""), d["id"], ld, "article",
                                                       extra='<meta name="robots" content="noindex">' if d["rommel"] and not PROEF else ""), gemaakt)
        if "/" not in d["id"] and not d["p"].startswith("s/"):
            nieuw += schrijf(f"s/{d['id']}/index.html", deel_doorsturen(d, titel, kort(d.get("samenvatting")), d.get("beeld_klein") or d.get("beeld", "")), gemaakt)

    # pagina's voor eigen berichten (s/w<nummer>/), zodat delen in WhatsApp en op Facebook titel, tekst en foto toont
    eigen = eigen_berichten()
    if eigen is None and os.path.exists(LIJST):
        with open(LIJST, encoding="utf-8") as f:
            gemaakt.update(r.strip() for r in f if r.startswith("s/w"))
    for d in eigen or []:
        ld = {"@context": "https://schema.org", "@type": "NewsArticle", "headline": kort(d["titel"], 110), "datePublished": d["datum"],
              "inLanguage": "nl", "mainEntityOfPage": SITE + BASE + d["p"], "publisher": {"@type": "Organization", "name": NAAM}}
        nieuw += schrijf(d["p"] + "index.html", pagina(d["p"], d["titel"], kort(d["samenvatting"]), stuk_html(d), d["beeld"], d["id"], ld, "article"), gemaakt)

    # opruimen: pagina's die dit script eerder maakte maar die er niet meer horen
    weg = 0
    if os.path.exists(LIJST):
        with open(LIJST, encoding="utf-8") as f:
            for regel in f.read().split("\n"):
                regel = regel.strip()
                if regel and regel not in gemaakt and regel.endswith("index.html") and ".." not in regel:
                    pad = os.path.join(MAP, regel)
                    if os.path.exists(pad):
                        os.remove(pad)
                        weg += 1
                        try:
                            os.removedirs(os.path.dirname(pad))
                        except OSError:
                            pass
    with open(LIJST, "w", encoding="utf-8") as f:
        f.write("\n".join(sorted(gemaakt)) + "\n")

    # sitemap en RSS
    vandaag = datetime.date.today().isoformat()
    urls = [(BASE + p, vandaag) for p, _, _ in VAST if not p.startswith("bedankt")] + [(BASE + f"fractie/{slug(f['naam'])}/", vandaag) for f in fractie]
    urls += [(BASE + d["p"], d["datum"]) for d in stukken if not d.get("rommel")]
    sitemap = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(
        f"<url><loc>{e(SITE + u)}</loc><lastmod>{l}</lastmod></url>\n" for u, l in urls) + "</urlset>\n"
    nieuw += schrijf("sitemap.xml", sitemap, set())
    rss_items = sorted((d for d in stukken if d["soort"] in ("nieuws", "succes", "motie", "raadsvraag", "amendement")), key=lambda d: (d["datum"], d.get("geplaatst", "")), reverse=True)[:50]

    def rss_datum(iso):
        dt = datetime.datetime.strptime(iso[:10], "%Y-%m-%d")
        return dt.strftime("%a, %d %b %Y 08:00:00 +0100")
    feed = ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>\n'
            f"<title>{NAAM}</title><link>{SITE + BASE}</link><description>Nieuws en raadswerk van {NAAM}</description><language>nl</language>\n"
            f'<atom:link href="{SITE + BASE}feed.xml" rel="self" type="application/rss+xml"/>\n' +
            "".join(f"<item><title>{e(d['titel'])}</title><link>{e(SITE + BASE + d['p'])}</link><guid>{e(SITE + BASE + d['p'])}</guid>"
                    f"<pubDate>{rss_datum(d['datum'])}</pubDate><category>{e(SOORT[d['soort']][0])}</category><description>{e(d.get('samenvatting'))}</description></item>\n" for d in rss_items) +
            "</channel></rss>\n")
    nieuw += schrijf("feed.xml", feed, set())

    # 404 voor de hele website (GitHub Pages gebruikt de 404.html in de hoofdmap). Onder BASE wordt het de app,
    # die het adres zelf leest (zo werken ook s/<id>/ en oude adressen); daarbuiten een eenvoudige melding.
    # Ook adressen die de app zelf opbouwt (s/<id>/, een eigen bericht vóór zijn deelpagina klaar is) komen hier binnen.
    # Daarom een algemene deelkaart van de partij in plaats van "Niet gevonden"; de app zet de echte titel in beeld.
    vier = pagina("", NAAM, "De grootste lokale partij van Den Haag. Ombudspolitiek in alle acht stadsdelen.", kaal=True).replace("<title>", '<script>if (!location.pathname.startsWith("' + BASE + '")) document.documentElement.dataset.buiten = "1";</script>\n<title>', 1)
    vier = vier.replace(f'<link rel="canonical" href="{e(SITE + BASE)}">\n', "")
    vier = vier.replace("<hvdh-kop></hvdh-kop>", '<div id="buiten" hidden style="min-height:100vh;background:#137345;color:#fff;font:400 17px/1.6 system-ui,sans-serif"><div style="max-width:640px;margin:0 auto;padding:56px 24px"><p style="margin:0 0 40px"><a href="/" style="color:#fff;font-weight:700;text-decoration:none">Damiën Zeller</a></p><h1 style="font:800 2.6rem/1 system-ui,sans-serif;margin:0 0 14px;color:#fff">Deze pagina bestaat niet</h1><p style="margin:0 0 26px">Het adres klopt niet, of de pagina is verhuisd. Hier vindt u wat u zoekt:</p><p style="display:flex;flex-wrap:wrap;gap:10px;margin:0"><a href="/" style="display:inline-flex;align-items:center;min-height:48px;padding:0 20px;border-radius:999px;background:#FFD237;color:#10251A;font-weight:700;text-decoration:none">Naar de voorpagina</a><a href="/nieuws.html" style="display:inline-flex;align-items:center;min-height:48px;padding:0 20px;border-radius:999px;border:2px solid #fff;color:#fff;font-weight:700;text-decoration:none">Nieuws</a><a href="/#spreekuur" style="display:inline-flex;align-items:center;min-height:48px;padding:0 20px;border-radius:999px;border:2px solid #fff;color:#fff;font-weight:700;text-decoration:none">Spreekuur</a><a href="/#melden" style="display:inline-flex;align-items:center;min-height:48px;padding:0 20px;border-radius:999px;border:2px solid #fff;color:#fff;font-weight:700;text-decoration:none">Meld iets</a></p></div></div>\n<script>if (document.documentElement.dataset.buiten) { document.title = "Pagina niet gevonden | Damiën Zeller"; document.getElementById("buiten").hidden = false; document.write("<style>hvdh-kop,main,hvdh-voet{display:none}body{margin:0}</style>"); }</script>\n<hvdh-kop></hvdh-kop>')
    # Zonder JavaScript weet de pagina niet of het adres bij de proef of bij damienzeller.nl hoort: dan een neutrale titel en tekst.
    vier = re.sub(r"<title>.*?</title>", "<title>Pagina niet gevonden</title>", vier, count=1)
    vier = re.sub(r"<noscript>.*?</noscript>", '<noscript><p class="wrap" style="padding-block:16px">Deze pagina bestaat niet. Ga naar <a href="/">damienzeller.nl</a> of naar de <a href="' + BASE + '">proefsite van Hart voor Den Haag</a>.</p></noscript>', vier, count=1, flags=re.S)
    pad404 = os.path.join(REPO, "404.html")
    oud404 = open(pad404, encoding="utf-8").read() if os.path.exists(pad404) else ""
    if oud404 != vier:
        with open(pad404, "w", encoding="utf-8") as f:
            f.write(vier)
        nieuw += 1
    print(f"Pagina's: {len(gemaakt)} ({len(stukken)} stukken), {nieuw} nieuw of gewijzigd, {weg} opgeruimd")


if __name__ == "__main__":
    sys.exit(main())
