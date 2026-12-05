#!/usr/bin/env python3
"""Small standard-library validation for the generated static site."""

from __future__ import annotations

import html
import re
import struct
import json
import hashlib
from datetime import date
import site_i18n
from product_pages import RETIRED_MEDIA, BRAND_TEASERS, brand_teaser
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit


SITE = Path(__file__).resolve().parent
PUBLICATION_REFERENCE = SITE / "content/store-publication-reference.json"
PAGES = ["index.html", "studio.html", "apps.html", "convertair.html", "convertair-privacy.html", "doccipher.html", "doccipher-privacy.html", "peaksolo.html", "peaksolo-privacy.html", "hgq.html", "hgq-privacy.html", "hgq-account-deletion.html", "support.html", "contact.html", "privacy.html", "legal.html", "data-deletion.html", "404.html"]
FEEDBACK_PAGES = ("convertair-test.html", "doccipher-test.html")
ASSETS = ["assets/branding/convertair-presentation.png", "assets/branding/doccipher-presentation.png", "assets/apps/convertair-icon-512.png", "assets/apps/doccipher-icon-512.png", "assets/branding/bb16-studio-logo.jpg", "assets/apps/hgq-logo.png", "assets/branding/bb16-studio-logo-dark.png"]
ORIGINAL_LOGOS = {
    "assets/branding/bb16-studio-logo.jpg": "ed2f01e3180471184daa5f6513df0a01c489ccd5f0523bca3ca99512e6c6700d",
    "assets/apps/hgq-logo.png": "531f93ab06abc92be87e4f1aaa102271f57c536f05f1f41bc825096e85fe5a9c",
}
# Privacy-policy statements that were once false or missing (site audit and
# round-2 review of 22 September 2026). Each page is bilingual, so both halves
# are pinned.
# The legal-basis/retention/rights phrases below close the P2 found in round 2:
# RevenueCat is contacted even by installs that never bought anything, but
# those three sections used to cover only buyers.
PRIVACY_COMMON_REQUIRED = ["GPA.", "sous-traitant", "processor", "pseudonyme", "pseudonymous", "le pays de votre compte Google Play", "the country of your Google Play account", "contrat d'utilisation de l'application", "performance of the contract for using the app"]
PRIVACY_REQUIRED = {
    "convertair-privacy.html": PRIVACY_COMMON_REQUIRED + [
        "même si vous n'avez rien acheté",
        "even if you have bought nothing",
        "version Android de ConvertAir disponible sur Google Play",
        "Android version of ConvertAir available on Google Play",
        "troisième résultat réussi réellement affiché",
        "jamais faite au démarrage, pendant un traitement, après une erreur ou après un lot partiellement réussi",
        "séparées d'au moins 60 jours",
        "si le service est indisponible ou échoue, l'application reste silencieuse",
        "services Google Play installés sur l'appareil",
        "ConvertAir ne reçoit ni note ni commentaire",
        "Aucun document, image, texte reconnu ou contenu saisi n'est transmis par cet appel",
        "geste manuel séparé",
        "il n'utilise ni le compteur de succès ni le délai de 60 jours",
        "third successful result actually shown",
        "never makes this request at startup, during processing, after an error or after a partially successful batch",
        "at least 60 days apart",
        "if the service is unavailable or fails, the app stays silent",
        "Google Play services installed on the device",
        "ConvertAir receives neither a rating nor a comment",
        "No document, image, recognised text or user-entered content is sent by this call",
        "separate manual gesture",
        "it uses neither the success counter nor the 60-day delay",
    ],
    "doccipher-privacy.html": PRIVACY_COMMON_REQUIRED + [
        "modèle de votre appareil",
        "model of your device",
        "sans numéro de commande",
        "no order number needed",
        "USE_BIOMETRIC",
        "USE_FINGERPRINT",
        "WebDAV or Nextcloud synchronisation is not available",
        "version Android de DocCipher disponible sur Google Play",
        "Android version of DocCipher available on Google Play",
        "Code de panique et coffre leurre présentés dans l’offre Premium",
        "PIN distinct saisi deux fois, deux consentements",
        "confirmation de l'action irréversible",
        "Seule la saisie exacte du PIN de panique armé déclenche ensuite",
        "suppression logique des fichiers, clés locales, caches et miniatures des coffres choisis",
        "ne garantit pas l'écrasement physique du stockage",
        "Les sauvegardes exportées, copies cloud et autres sauvegardes externes ne sont pas supprimées",
        "coffre local séparé, avec son propre PIN, ses propres clés et son propre contenu",
        "documentée publiquement",
        "API officielle Google Play In-App Review",
        "après la protection réussie d'un document ou la réussite d'une sauvegarde",
        "jamais faite au démarrage, pendant un traitement, après un échec ni depuis les écrans de code de panique ou de coffre leurre",
        "délai local d'au moins 90 jours",
        "DocCipher ne reçoit ni la note, ni le commentaire, ni le score",
        "Aucun document, coffre, PIN ou texte saisi ne passe par ce canal",
        "Panic PIN and decoy vault presented in the Premium offer",
        "distinct PIN entered twice, two consent steps",
        "confirmation of the irreversible action",
        "Only entering the exact armed panic PIN then triggers",
        "logical deletion of the selected vaults' files, local keys, caches and thumbnails",
        "does not guarantee physical overwriting of storage",
        "Exported backups, cloud copies and other external backups are not deleted",
        "separate local vault with its own PIN, keys and content",
        "publicly documented",
        "official Google Play In-App Review API",
        "after a document has been protected successfully or a backup has completed successfully",
        "never requests a review at startup, during processing, after a failure or from the panic-PIN or decoy-vault screens",
        "local delay of at least 90 days",
        "DocCipher receives neither the rating, the comment nor the score",
        "No document, vault, PIN or user-entered text passes through this channel",
    ],
}
# Technical J0 disclosures; no runtime or contractual assurance is inferred.
PRIVACY_J0_TECHNICAL_REQUIRED = {'convertair-privacy.html': ['Lors de ces traitements documentaires locaux',
                             'During this local document processing',
                             "un identifiant d'appareil pour les fonctions fournies par les services Google Play",
                             'des identifiants propres à chaque installation',
                             'la taille des entrées et sorties',
                             'a device identifier for features provided through Google Play services',
                             'per-installation identifiers',
                             'input and output sizes',
                             'ne mentionne pas le contenu des documents',
                             'does not list document, image or recognised-text content',
                             'RevenueCat App User ID',
                             "Si votre version ne permet pas d'afficher cet identifiant",
                             'If your version cannot display this identifier',
                             'peut ne pas savoir avec certitude quelles données RevenueCat vous concernent',
                             'may be unable to determine with certainty which RevenueCat data concerns you',
                             "ne déclarera pas avoir effacé des données qu'il n'a pas pu identifier comme vôtres",
                             'will not claim to have erased data it could not identify as yours',
                             "Le SDK d'achats Android peut demander à Google Block Store",
                             'The Android purchase SDK may ask Google Block Store',
                             "distinct de la sauvegarde des fichiers de l'application",
                             'separate from the disabled backup of app files'],
 'doccipher-privacy.html': ['déclare exactement sept entrées',
                            'declares exactly seven manifest entries',
                            'RECEIVE_BOOT_COMPLETED</code> — reprogrammer les rappels locaux après '
                            'redémarrage',
                            'RECEIVE_BOOT_COMPLETED</code> — reschedule local reminders after a '
                            'restart',
                            'POST_NOTIFICATIONS</code> — afficher les rappels locaux, avec '
                            'autorisation système quand elle est requise',
                            'POST_NOTIFICATIONS</code> — display local reminders, with system '
                            'permission when required',
                            'Rappels locaux et données hors coffre',
                            'Local reminders and data outside the vault',
                            'Il ne contient ni titre de document, ni nom, ni numéro, ni catégorie',
                            'The plan contains no document title, name, number or category',
                            'Aux démarrages suivants, ce repère peut provoquer la configuration du '
                            'SDK',
                            'At later starts, this marker may configure the SDK',
                            'Un repère illisible est traité comme présent',
                            'An unreadable marker is treated as present',
                            'il ne garantit ni une requête à chaque lancement ni une réponse '
                            'réseau',
                            'it guarantees neither a request at every launch nor a network '
                            'response',
                            "Le SDK d'achats Android peut demander à Google Block Store",
                            'The Android purchase SDK may ask Google Block Store',
                            "distinct de la sauvegarde des fichiers de l'application",
                            'separate from the disabled backup of app files']}
for _page, _phrases in PRIVACY_J0_TECHNICAL_REQUIRED.items():
    PRIVACY_REQUIRED[_page].extend(_phrases)

CONVERTAIR_REVIEW_ACCESS_REQUIRED = [
    "Accès d'examen en ligne facultatif",
    "Optional online review access",
    "identifiant de requête aléatoire",
    "random request identifier",
    "une empreinte du code",
    "a hash of the code",
    "Cloudflare traite l'adresse IP et les métadonnées réseau",
    "Cloudflare processes the IP address and network metadata",
    "journaux opérationnels et de sécurité",
    "operational and security logs",
    "catégories et durées de conservation varient",
    "categories and retention periods vary",
    "âgées de 13 ans ou plus",
    "aged 13 or older",
    "lorsqu'une personne mineure utilise l'application",
    "when a minor uses the app"
]
PRIVACY_REQUIRED["convertair-privacy.html"].extend(CONVERTAIR_REVIEW_ACCESS_REQUIRED)

PRIVACY_FORBIDDEN = ["rien, de notre côté", "nothing on our side", "pas à vous", "not to you", "identifiant anonyme", "anonymous identifier", "identifiant d'achat anonyme", "anonymous purchase identifier", "leurs propres politiques", "under their own policies", "supprimant le coffre", "deleting the vault"]
CONVERTAIR_PRIVACY_FORBIDDEN = [
    "les composants de diagnostics des bibliothèques ML Kit sont retirés",
    "diagnostic components of the ML Kit libraries are removed",
    "ces éléments et l'identifiant propre à RevenueCat suffisent à retrouver votre fiche",
    "this and RevenueCat's own identifier are enough to find your record",
    "Aucun contenu de document ne passe par ces échanges",
    "No document content travels through these exchanges",
    "ces diagnostics ne comprennent pas le contenu",
    "these diagnostics do not include document",
    "vous pouvez indiquer la date approximative, le modèle de l'appareil",
    "you can give the approximate date, device model",
    "find the plug",
    "deletion of an unidentified file",
    "CAR1_",
    "CONVERTAIR_REVIEW_ACCESS_URL",
    "Cloudflare ne collecte aucune donnée",
    "Cloudflare collects no data",
    "aucun journal Cloudflare",
    "no Cloudflare logs",
    "tous les journaux sont conservés 3 jours",
    "all logs are retained for 3 days",
    "ne collecte sciemment aucune donnée les concernant",
    "does not knowingly collect any data about them"
]
COMING_SOON_PRIVACY_FORBIDDEN = [
    "distribuée sur Google Play",
    "distributed on Google Play",
    "manifeste de la version publiée",
    "published build's manifest",
]


# ---------------------------------------------------------------------------
# Pages produit premium (1er octobre 2026) : notation Store sans parrainage,
# prix décidés, annonce Coming soon bornée, médias légers et différés.
# ---------------------------------------------------------------------------
PRODUCT_PAGES = ["convertair.html", "doccipher.html", "hgq.html"]
HGQ_CANONICAL_BODY_SHA256 = {
    # 2026-10-04 reviewed delta: pseudonymous UID, bounded deletion/retention,
    # Premium-only cash purchases and server reward verification records.
    "hgq-privacy.html": "c55e6757ade4cfa65de5594cccd5ab71a6f3c9032994a621de9e44a9b74771f4",
    "hgq-account-deletion.html": "3639aa532461e5faa41a0fce162b63790fc366f6a93467f36d38c60bd2fb48e7",
}


def validate_brand_teaser(text: str, key: str, base_path: str = "/") -> None:
    import brand_media
    import site_i18n
    try:
        brand_media.validate_media_nodes(list(site_i18n.walk(site_i18n.parse(text))),key,'fr',base_path)
    except ValueError as exc:
        raise SystemExit('HGQ_UNATTESTED_VIDEO=' + key + '.html:' + str(exc)) from exc


def validate_current_media_and_hgq_legal(texts: dict[str, str]) -> None:
    for page, text in texts.items():
        if any(path in text for path in RETIRED_MEDIA):
            raise SystemExit("RETIRED_MEDIA_REFERENCE=" + page)
    for page, expected in HGQ_CANONICAL_BODY_SHA256.items():
        match = re.search(r"<!-- HGQ_CANONICAL_BEGIN -->(.*?)<!-- HGQ_CANONICAL_END -->", texts[page], re.S)
        if not match or hashlib.sha256(match.group(1).encode("utf-8")).hexdigest() != expected:
            raise SystemExit("HGQ_CANONICAL_BODY_CHANGED=" + page)
    hgq = texts["hgq.html"]
    for link in ("hgq-privacy.html", "hgq-account-deletion.html"):
        if f'href="/{link}"' not in hgq and f'href="{link}"' not in hgq:
            raise SystemExit("HGQ_DEDICATED_LEGAL_LINK_MISSING=" + link)
    validate_brand_teaser(hgq, 'hgq')

PRODUCT_PRICES = {
    "convertair.html": ["19,99 €", "par an", "49,99 €", "au lancement, puis 59,99 €", "Soit environ 1,67 € par mois", "3 opérations par jour"],
    "doccipher.html": ["19,99 €", "paiement unique", "Jusqu'à 15 documents", "Pas d'abonnement"],
    # Offers verified on 2026-12-04 (content/commercial-reference.json).
    "peaksolo.html": ["49,99 €", "TTC par an", "Jusqu'à 5 clients, 5 devis et 5 factures par mois",
                      "« Créé avec PeakSolo »", "Clients, devis et factures sans limite", "PDF sans mention",
                      "Vos données restent toujours accessibles"],
    "hgq.html": ["3,99 € par mois ou 24,99 € par an", "plus aucune pub imposée", "Hegos ×2 en partie classée",
                 "1 joker offert par jour", "126 avatars premium"],
}
# Only these amounts may appear on the two pages above; anything else is an unverified offer.
PUBLISHED_APP_PRICES = {
    "peaksolo.html": {"0 €", "49,99 €"},
    "hgq.html": {"3,99 €", "24,99 €"},
}
# Production apps (Play Console and public listings checked, see the dated reference).
PRODUCTION_APPS = ("convertair", "doccipher", "hgq", "peaksolo")
# Copy that described HGQ or PeakSolo before their production release.
STALE_PRELAUNCH_COPY = (
    "Bientôt sur Android", "Bientôt sur Google Play", "accès anticipé", "Accès anticipé",
    "En test sur Android", "version de test", "Avant la sortie", "en préparation",
    "Quand HGQ sera-t-il disponible", "Quel sera le prix",
)
# Formulation bornée imposée par la décision DocCipher D-0051.
PANIC_REQUIRED = [
    "Offre présentée sur Google Play",
    "La fiche Google Play de DocCipher 1.0.1 présente ces protections",
    "elles ne constituent pas une validation de sécurité sur tous les appareils",
    "Les options proposées dépendent de la version installée",
    "code PIN distinct saisi deux fois, deux consentements",
    "confirmation de l'action irréversible",
    "Seule la saisie exacte du PIN de panique armé déclenche cette action",
    "Vous choisissez certains coffres ou tous les coffres",
    "effacement logique des fichiers, clés locales, caches et miniatures",
    "Effacer les coffres présents sur cet appareil. Vos sauvegardes externes ne sont pas supprimées.",
    "ne promet pas un effacement physique",
    "coffre local séparé, avec son propre PIN, ses propres clés et son propre contenu",
    "La fonction est documentée publiquement",
    "ne garantit pas qu'un observateur ignore son existence",
    "droit Premium à vie inclut ces deux fonctions sans supplément",
]
CONVERTAIR_REVIEW_REQUIRED = [
    "Des services Store bornés",
    "Après un résultat réussi affiché",
    "l'API officielle Google Play peut proposer un avis",
    "Aucun contenu de document ne passe par ces chemins",
]
OVERCLAIM_FORBIDDEN = ["militaire", "military", "déni plausible", "plausible deniability", "effacement définitif", "irrécupérable", "indétectable", "undetectable"]
OVERCLAIM_NEGATIVE_RESERVATIONS = (
    "ne garantit pas que son existence soit indétectable",
    "does not guarantee that its existence is undetectable",
)


def validate_security_claims(texts: dict[str, str]) -> None:
    # Only these complete reservations, on the attributed product page, are
    # allowed. Positive promises containing the same words remain forbidden.
    checked = []
    for page, text in texts.items():
        if page == "doccipher.html":
            for reservation in OVERCLAIM_NEGATIVE_RESERVATIONS:
                text = text.replace(reservation, "[bounded reservation]")
        checked.append(text)
    lowered = "\n".join(checked).lower()
    for token in OVERCLAIM_FORBIDDEN:
        if token.lower() in lowered:
            raise SystemExit("OVERCLAIM=" + token)
    doccipher = texts["doccipher.html"]
    protection = re.search(r'<section class="section" id="bientot">.*?</section>', doccipher, re.S)
    if not protection or any(phrase not in protection.group(0) for phrase in PANIC_REQUIRED):
        raise SystemExit("MISSING_PANIC_SOON_BLOCK")
    outside = doccipher.replace(protection.group(0), "")
    for node in site_i18n.walk(site_i18n.parse(outside)):
        if node.tag not in {"p", "li", "summary", "h1", "h2", "h3", "h4"}:
            continue
        descendants = [x for child in node.children for x in site_i18n.walk(child)]
        if any(x.tag in site_i18n.BLOCK for x in descendants):
            continue
        unit = html.unescape(re.sub(r"<[^>]+>", "", node.inner()))
        if re.search(r"panique|leurre", unit, re.I) and "Google Play" not in unit:
            raise SystemExit("PANIC_WITHOUT_STORE_ATTRIBUTION=" + unit[:120])


REFERRAL_FORBIDDEN = ["code parrain", "parrainez", "referral", "?ref=", "&ref=", "utm_", "invitez vos amis", "récompense contre"]
TRACKER_FORBIDDEN = ["googletagmanager", "google-analytics", "gtag(", "fbq(", "plausible.io", "matomo", "hotjar", "clarity.ms", "<iframe"]
CSS_URL = re.compile(r'''url\(\s*["']?([^"')]+)''', re.IGNORECASE)
CSS_IMPORT = re.compile(
    r'''@import\s+(?:url\(\s*)?["']?([^"')\s;]+)''', re.IGNORECASE
)
# Budgets en octets ; le budget initial inclut les logos des pages produit.
VIDEO_MAX = 250_000
PAGE_VIDEOS_MAX = 1_300_000
PAGE_IMAGES_MAX = 600_000
PAGE_INITIAL_MAX = 350_000
HEADER_LOGOS = {"assets/branding/bb16-studio-logo.jpg", "assets/branding/bb16-studio-logo-dark.png",
                "assets/branding/bb16-studio-logo-light-256.webp", "assets/branding/bb16-studio-logo-dark-256.webp"}


def _local(base_path: str, link: str) -> Path:
    return SITE / link[len(base_path):].split("?", 1)[0]


def validate_css_resources(css: str) -> None:
    for link in sorted(set(CSS_URL.findall(css) + CSS_IMPORT.findall(css))):
        parsed = urlsplit(html.unescape(link.strip()))
        if parsed.scheme or parsed.netloc or link.startswith("//"):
            raise SystemExit("EXTERNAL_CSS_RESOURCE=" + link)
        if "\\" in parsed.path:
            raise SystemExit("BAD_CSS_RESOURCE_PATH=" + link)


def validate_published_app_pages(texts: dict[str, str], listings: dict) -> None:
    """HGQ and PeakSolo pages: own Play link, verified amounts only, no pre-release copy."""
    for page in ('peaksolo.html', 'hgq.html'):
        text = texts[page]
        url = f"https://play.google.com/store/apps/details?id={listings[page[:-5]]['package']}"
        links = re.findall(r'https://play\.google\.com/store/apps/details\?id=[^"\s<]+', text)
        if not links or any(link != url for link in links):
            raise SystemExit('UNEXPECTED_STORE_LINK=' + page)
        for amount in re.findall(r'\d[\d.,]*\s*€', text):
            if re.sub(r'\s+', ' ', amount) not in PUBLISHED_APP_PRICES[page]:
                raise SystemExit('UNVERIFIED_OFFER=' + page + ':' + amount)
        for phrase in STALE_PRELAUNCH_COPY:
            if phrase in text:
                raise SystemExit('STALE_PRELAUNCH_COPY=' + page + ':' + phrase)
    if re.search(r'\d[\d.,\s]*[€$£]|[€$£]\s*\d|play\.google\.com/store/apps/details', texts['peaksolo-privacy.html']):
        raise SystemExit('UNVERIFIED_POLICY_OFFER=peaksolo-privacy.html')
    policy = texts['peaksolo-privacy.html']
    for phrase in (
        'BB16 Studio',
        'bb16studio@gmail.com',
        'SQLCipher',
        'ML Kit',
        'sur votre appareil',
        'sauvegarde portable',
        'pas de connexion Google Drive intégrée ni de synchronisation automatique',
        'Lorsque les achats sont activés dans la version distribuée',
        'RevenueCat',
        "historique d'achat",
        'États-Unis',
        'ne résilie pas un abonnement',
        'Conservation et suppression',
        'Vos droits',
        'CNIL',
    ):
        if phrase not in policy:
            raise SystemExit('PEAKSOLO_MISSING_BOUNDARY=' + phrase)


def validate_publication_reference(config: dict, reference: dict) -> None:
    """Check the maintained publication record, never infer live availability."""
    if reference.get("schema_version") != 1:
        raise SystemExit("BAD_PUBLICATION_REFERENCE_SCHEMA")
    facts = reference.get("applications") or {}
    listings = config.get("store_listings") or {}
    for key in PRODUCTION_APPS:
        record = facts.get(key) or {}
        listing = listings.get(key) or {}
        if not record or record.get("published") is not True:
            raise SystemExit("PUBLICATION_REFERENCE_MISSING=" + key)
        # A production record no longer describes an early-access state.
        if "early_access" in record:
            raise SystemExit("PUBLICATION_REFERENCE_MISMATCH=" + key)
        package = listing.get("package")
        expected_url = f"https://play.google.com/store/apps/details?id={package}"
        if (record.get("package") != package or record.get("public_url") != expected_url
                or not re.fullmatch(r"\d+\.\d+\.\d+(?:[.+-][A-Za-z0-9.-]+)?", str(record.get("public_version", "")))):
            raise SystemExit("PUBLICATION_REFERENCE_MISMATCH=" + key)
        try:
            public = date.fromisoformat(record["public_checked_on"])
            console = date.fromisoformat(record["console_checked_on"])
            published = date.fromisoformat(record["last_publication_on"])
        except (KeyError, TypeError, ValueError):
            raise SystemExit("BAD_PUBLICATION_REFERENCE_DATE=" + key)
        if public < published or console < published:
            raise SystemExit("BAD_PUBLICATION_REFERENCE_DATE=" + key)
        if (not record.get("evidence") or record.get("runtime_qualification") != "NOT_CERTIFIED_BY_THIS_REFERENCE"):
            raise SystemExit("BAD_PUBLICATION_REFERENCE_SCOPE=" + key)
        if listing.get("published") is not True:
            raise SystemExit("PUBLICATION_STATE_MISMATCH=" + key)
    for key, listing in listings.items():
        if key not in PRODUCTION_APPS and listing.get("published") is True:
            raise SystemExit("COMING_SOON_MARKED_PUBLISHED=" + key)
        if "early_access" in listing:
            raise SystemExit("UNVERIFIED_EARLY_ACCESS=" + key)


def validate_availability_markup(texts: dict[str, str], listings: dict) -> None:
    """Bind each status to its own product, not an earlier neighbouring card."""
    for key in PRODUCTION_APPS:
        published = listings[key]["published"]
        expected = "Disponible sur Google Play" if published else "Bientôt sur Android"
        # HGQ is presented by its own catalogue panel, not by a suite card.
        for page in (("index.html", "apps.html") if key != "hgq" else ()):
            cards = []
            for node in site_i18n.walk(site_i18n.parse(texts[page])):
                if node.tag != "article" or "card" not in node.get("class", "").split():
                    continue
                links = [n.get("href", "") for n in site_i18n.walk(node) if n.tag == "a"]
                if any(not urlsplit(link).netloc and urlsplit(link).path.rsplit("/", 1)[-1] == key + ".html" for link in links):
                    cards.append(node)
            if len(cards) != 1:
                raise SystemExit(f"PRODUCT_CARD_IDENTITY={page}:{key}")
            labels = [html.unescape(n.inner()).strip() for n in site_i18n.walk(cards[0])
                      if n.tag == "p" and "meta" in n.get("class", "").split()]
            if labels != [expected]:
                raise SystemExit(f"MISSING_PRODUCT_AVAILABILITY={page}:{key}")
        hero = [n for n in site_i18n.walk(site_i18n.parse(texts[key + ".html"]))
                if n.tag == "p" and "hero-status" in n.get("class", "").split()]
        statuses = [n for p in hero for n in site_i18n.walk(p)
                    if n.tag == "span" and "status" in n.get("class", "").split()]
        if (len(statuses) != 1 or html.unescape(statuses[0].inner()).strip() != expected
                or ("pending" in statuses[0].get("class", "").split()) == published):
            raise SystemExit("MISSING_PRODUCT_AVAILABILITY=" + key + ".html")


def validate_products(config: dict, base_path: str) -> None:
    import app_runtime_media
    import hgq_runtime_media
    listings = config.get("store_listings") or {}
    for key in PRODUCTION_APPS:
        listing = listings.get(key) or {}
        if not re.fullmatch(r"[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+", str(listing.get("package", ""))) or not isinstance(listing.get("published"), bool):
            raise SystemExit(f"BAD_STORE_LISTING={key}")
    validate_publication_reference(config, json.loads(PUBLICATION_REFERENCE.read_text(encoding="utf-8")))
    # Texte décodé : l'apostrophe échappée (&#x27;) ne doit pas masquer un contrôle.
    texts = {page: html.unescape((SITE / page).read_text(encoding="utf-8")) for page in PAGES}
    validate_published_app_pages(texts, listings)
    validate_brand_teaser(texts['peaksolo.html'], 'peaksolo', base_path)
    all_text = "\n".join(texts.values())
    lowered = all_text.lower()
    for token in REFERRAL_FORBIDDEN + TRACKER_FORBIDDEN:
        if token.lower() in lowered:
            raise SystemExit("FORBIDDEN_REFERRAL_OR_TRACKER=" + token)
    for page, text in texts.items():
        external = re.findall(r'''(?:src|data-src|poster)="(https?:[^"]+)"''', text) + re.findall(r'''<link[^>]+rel="(?:stylesheet|preload|modulepreload)"[^>]+href="(https?:[^"]+)"''', text)
        if external:
            raise SystemExit(f"EXTERNAL_RESOURCE={page}:" + ",".join(external))
    for page in PRODUCT_PAGES + ["index.html"]:
        text = texts[page]
        if 'id="noter"' not in text or "Notez-nous sur le Store" not in text or "pas de parrainage" not in text:
            raise SystemExit(f"MISSING_STORE_RATING={page}")
    for key, listing in listings.items():
        url = f"https://play.google.com/store/apps/details?id={listing['package']}"
        pages_for_key = [f"{key}.html", "index.html"]
        if listing["published"]:
            missing = [p for p in pages_for_key if f'href="{url}"' not in texts[p]]
            if missing:
                raise SystemExit(f"MISSING_STORE_LINK={key}:" + ",".join(missing))
        else:
            if url in all_text:
                raise SystemExit(f"UNPUBLISHED_STORE_LINK={key}")
            if "Bientôt sur Google Play" not in texts[f"{key}.html"]:
                raise SystemExit(f"MISSING_STORE_PENDING={key}")
    validate_availability_markup(texts, listings)
    if "play.google.com/store/apps/details" in all_text and not any(l["published"] for l in listings.values()):
        raise SystemExit("STORE_LINK_WITHOUT_PUBLICATION")
    for page, required in PRODUCT_PRICES.items():
        missing = [phrase for phrase in required if phrase not in texts[page]]
        if missing:
            raise SystemExit(f"MISSING_PRICE={page}:" + "|".join(missing))
    missing_convertair_review = [
        phrase
        for phrase in CONVERTAIR_REVIEW_REQUIRED
        if phrase not in texts["convertair.html"]
    ]
    if missing_convertair_review:
        raise SystemExit(
            "MISSING_CONVERTAIR_REVIEW_CLAIM=" + "|".join(missing_convertair_review)
        )
    validate_security_claims(texts)
    for page, text in texts.items():
        if page not in {"doccipher.html", "doccipher-privacy.html"} and re.search(r"panique|coffre leurre", text, re.I):
            raise SystemExit("PANIC_OUTSIDE_DOCCIPHER=" + page)
    css = (SITE / "styles.css").read_text(encoding="utf-8")
    validate_css_resources(css)
    script = (SITE / "product.js").read_text(encoding="utf-8")
    if "prefers-reduced-motion" not in css or "prefers-reduced-motion" not in script:
        raise SystemExit("MISSING_REDUCED_MOTION")
    shared = sum((SITE / name).stat().st_size for name in ("styles.css", "theme.js", "product.js"))
    shared += sum((SITE / name.lstrip('/')).stat().st_size for name in set(CSS_URL.findall(css)))
    for page in PRODUCT_PAGES:
        text = texts[page]
        if 'class="product-page"' not in text or 'class="product-nav"' not in text:
            raise SystemExit(f"MISSING_PRODUCT_LAYOUT={page}")
        frames = re.findall(r'<div class="phone[^"]*" data-phone><div class="screen">', text)
        all_frames = re.findall(r'<div\b[^>]*\bclass="phone(?:\s[^"]*)?"[^>]*>', text)
        if len(frames) != len(all_frames) or (page != "hgq.html" and not frames):
            raise SystemExit(f"UNSHARED_PHONE_FRAME={page}")
        if "--screen-ratio" in text:
            raise SystemExit(f"APP_DEPENDENT_PHONE_GEOMETRY={page}")
        if f'src="{base_path}product.js?' not in text:
            raise SystemExit(f"MISSING_PRODUCT_SCRIPT={page}")
        videos = re.findall(r"<video[^>]*>", text)
        if page == "hgq.html":
            validate_brand_teaser(text, 'hgq', base_path)
        if page in {'convertair.html','doccipher.html'}:
            nodes=list(site_i18n.walk(site_i18n.parse(text)))
            app=page[:-5]
            try:
                app_runtime_media.validate(nodes,app,base_path)
            except ValueError as error:
                raise SystemExit(f'BAD_APP_RUNTIME={page}:{error}') from error
            expected=len(app_runtime_media.load(app))
            if len(videos)!=expected or any('data-app-runtime' not in tag for tag in videos):
                raise SystemExit(f'UNATTESTED_APP_VIDEO={page}')
        for tag in videos:
            if page == 'hgq.html' or 'data-app-runtime' in tag:
                continue  # Exact branded figure, controls, caption and hashes checked above.
            if re.search(r"\ssrc=|autoplay|poster=", tag) or not all(a in tag for a in ('preload="none"', " muted", " playsinline", 'aria-hidden="true"', "data-src=")):
                raise SystemExit(f"BAD_VIDEO_TAG={page}:{tag}")
        video_files = sorted(set(re.findall(r'data-src="([^"]+\.mp4)"', text)))
        if page == 'hgq.html' and videos:
            video_files.extend(re.findall(r'<video\b[^>]*\bsrc="([^"]+\.mp4)"', text))
        if page == 'convertair.html':
            video_files.extend(re.findall(r'<video\b[^>]*\bdata-app-runtime[^>]*\bsrc="([^"]+\.mp4)"',text))
            if not video_files:
                video_files.extend(re.findall(r'<video\b[^>]*\bsrc="([^"]+\.mp4)"[^>]*\bdata-app-runtime',text))
        video_bytes = 0
        for link in video_files:
            raw = _local(base_path, link).read_bytes()
            if raw[4:8] != b"ftyp":
                raise SystemExit(f"BAD_MP4={link}")
            video_limit = hgq_runtime_media.VIDEO_MAX if page == 'hgq.html' else VIDEO_MAX
            if len(raw) > video_limit:
                raise SystemExit(f"VIDEO_TOO_HEAVY={link}:{len(raw)}")
            video_bytes += len(raw)
        image_bytes = 0
        eager_bytes = 0
        header_bytes = 0
        seen = set()
        for tag in re.findall(r"<img[^>]+>", text):
            link = re.search(r'src="([^"]+)"', tag).group(1)
            rel = link[len(base_path):]
            if link in seen:
                continue
            seen.add(link)
            size = _local(base_path, link).stat().st_size
            if rel.endswith(".webp") and _local(base_path, link).read_bytes()[8:12] != b"WEBP":
                raise SystemExit(f"BAD_WEBP={link}")
            if rel in HEADER_LOGOS:
                header_bytes += size
                continue
            image_bytes += size
            if 'loading="lazy"' not in tag:
                eager_bytes += size
        if (page == 'hgq.html' or page == 'convertair.html') and videos:
            poster_bytes = sum(_local(base_path,link).stat().st_size for link in set(re.findall(r'<video\b[^>]*\bposter="([^"]+)"',text)))
            image_bytes += poster_bytes
            eager_bytes += poster_bytes  # Poster fetch is conservatively included in initial weight.
        # Product pages count both local header derivatives in their initial budget.
        initial = len(text.encode("utf-8")) + shared + eager_bytes + header_bytes
        video_limit = hgq_runtime_media.PAGE_VIDEOS_MAX if page == 'hgq.html' else PAGE_VIDEOS_MAX
        if video_bytes > video_limit or image_bytes > PAGE_IMAGES_MAX or initial > PAGE_INITIAL_MAX:
            raise SystemExit(f"PAGE_TOO_HEAVY={page}:initial={initial},images={image_bytes},videos={video_bytes}")
        print(f"WEIGHT {page}: initial={initial} images={image_bytes} videos={video_bytes} ({len(video_files)}) header_logos={header_bytes}")
    print("PRODUCT_PAGES_OK")


class FeedbackMarkup(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.elements: list[tuple[str, dict]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.elements.append((tag, dict(attrs)))


def validate_feedback_markup(text: str, page: str) -> None:
    markup = FeedbackMarkup()
    markup.feed(text)
    robots = [attrs.get("content", "") for tag, attrs in markup.elements
              if tag == "meta" and attrs.get("name") == "robots"]
    if not any(set(value.lower().split(",")) >= {"noindex", "nofollow"}
               for value in robots):
        raise SystemExit(f"FEEDBACK_INDEXING_NOT_DISABLED={page}")
    ids = [attrs["id"] for _, attrs in markup.elements if attrs.get("id")]
    if len(ids) != len(set(ids)):
        raise SystemExit(f"FEEDBACK_DUPLICATE_IDS={page}")
    if not any(tag == "form" for tag, _ in markup.elements):
        raise SystemExit(f"FEEDBACK_FORM_MISSING={page}")
    for tag, attrs in markup.elements:
        if (tag == "form" and attrs.get("action")) or tag == "iframe":
            raise SystemExit(f"FEEDBACK_COLLECTION_FORBIDDEN={page}")
        if tag == "input" and attrs.get("type", "").lower() in {"file", "password"}:
            raise SystemExit(f"FEEDBACK_SENSITIVE_INPUT_FORBIDDEN={page}")
        if (tag == "script" and attrs.get("src")) or (tag == "img" and attrs.get("src")):
            raise SystemExit(f"FEEDBACK_EXTERNAL_RESOURCE_FORBIDDEN={page}")
    if re.search(r"\b(?:fetch\s*\(|XMLHttpRequest|WebSocket|sendBeacon\s*\(|eval\s*\()", text):
        raise SystemExit(f"FEEDBACK_NETWORK_OR_EVAL_FORBIDDEN={page}")
    for css in re.findall(r"<style[^>]*>(.*?)</style>", text, re.DOTALL):
        validate_css_resources(css)


def validate_custom_domain(config: dict) -> None:
    domain = config.get("custom_domain")
    if domain is None:
        return
    if not isinstance(domain, str) or not re.fullmatch(
        r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}", domain
    ):
        raise SystemExit("BAD_CUSTOM_DOMAIN")
    if config.get("site_url") != "https://" + domain or config.get("base_path") != "/":
        raise SystemExit("CUSTOM_DOMAIN_ORIGIN_OR_BASE_MISMATCH")
    try:
        cname = (SITE / "CNAME").read_text(encoding="utf-8")
    except OSError:
        raise SystemExit("CUSTOM_DOMAIN_CNAME_MISSING") from None
    if cname != domain + "\n":
        raise SystemExit("CUSTOM_DOMAIN_CNAME_MISMATCH")


# Per-app press sheets (static sources, like presse.html). Each one must keep
# the verified offer wording of its product page, its Store link, the studio
# contact and its link from the press hub; promises stay bounded.
PRESS_PAGES = {
    "presse-convertair.html": ("com.bb16studio.convertair", [
        "3 opérations par jour", "19,99 € par an", "49,99 € à vie au lancement, puis 59,99 €",
        "« Créé avec ConvertAir »", "Google Play affiche le prix applicable avant l'achat"]),
    "presse-doccipher.html": ("com.bb16studio.doccipher", [
        "jusqu'à 15 documents", "19,99 €, paiement unique, pas d'abonnement", "AES-256-GCM",
        "Argon2id", "24 mots", "n'est pas open source", "ne constitue pas un audit de sécurité indépendant",
        "présentés sur la fiche Google Play"]),
    "presse-peaksolo.html": ("com.bb16studio.peaksolo", [
        "5 clients, 5 devis et 5 factures par mois", "« Créé avec PeakSolo »", "49,99 € TTC par an",
        "Vos données restent toujours accessibles",
        "ne transmet pas les factures à une plateforme agréée"]),
}
PRESS_FORBIDDEN = ("illimité", "unlimited", "linkedin.com/in/")


def validate_press_pages(texts: dict[str, str], hub: str, site_url: str | None, base_path: str = "/") -> None:
    for page, (package, required) in PRESS_PAGES.items():
        text = texts.get(page)
        if text is None:
            raise SystemExit("PRESS_PAGE_MISSING=" + page)
        if site_url:
            canonical = re.search(r'<link rel="canonical" href="([^"]+)"', text)
            if not canonical or canonical.group(1) != site_url.rstrip("/") + base_path + page:
                raise SystemExit("PRESS_BAD_CANONICAL=" + page)
        if f"https://play.google.com/store/apps/details?id={package}" not in text:
            raise SystemExit("PRESS_STORE_LINK_MISSING=" + page)
        if "mailto:bb16studio@gmail.com" not in text:
            raise SystemExit("PRESS_CONTACT_MISSING=" + page)
        if f'href="{base_path}{page}"' not in hub:
            raise SystemExit("PRESS_HUB_LINK_MISSING=" + page)
        plain = html.unescape(text)
        missing = [phrase for phrase in required if phrase not in plain]
        if missing:
            raise SystemExit(f"PRESS_REQUIRED_TEXT_MISSING={page}:" + "|".join(missing))
        lowered = plain.lower()
        for token in OVERCLAIM_FORBIDDEN + REFERRAL_FORBIDDEN + TRACKER_FORBIDDEN + list(PRESS_FORBIDDEN):
            if token.lower() in lowered:
                raise SystemExit(f"PRESS_FORBIDDEN_TEXT={page}:" + token)
        for phrase in STALE_PRELAUNCH_COPY:
            if phrase in plain:
                raise SystemExit(f"PRESS_STALE_PRELAUNCH_COPY={page}:" + phrase)
        for link in re.findall(r'''(?:href|src|poster)="([^"#]+)"''', text):
            if link.startswith(("mailto:", "https://", "http://")):
                continue
            relative = link[len(base_path):].split("?", 1)[0] or "index.html"
            if not link.startswith(base_path) or not (SITE / relative).is_file():
                raise SystemExit(f"PRESS_BAD_LOCAL_LINK={page}:" + link)


def main() -> None:
    config = json.loads((SITE / "site.config.json").read_text(encoding="utf-8"))
    validate_custom_domain(config)
    site_url = config.get("site_url")
    base_path = config.get("base_path", "/")
    if not base_path.startswith("/") or not base_path.endswith("/"):
        raise SystemExit("BAD_BASE_PATH=" + str(base_path))
    if site_url:
        parsed = urlsplit(site_url)
        if parsed.scheme != "https" or not parsed.netloc or parsed.path not in ("", "/"):
            raise SystemExit("BAD_SITE_URL=" + str(site_url))
    missing = [p for p in PAGES + ASSETS + ["styles.css", "theme.js", "product.js", "sitemap.xml", "robots.txt"] if not (SITE / p).is_file()]
    if missing:
        raise SystemExit("MISSING=" + ",".join(missing))
    validate_current_media_and_hgq_legal({page: (SITE / page).read_text(encoding="utf-8") for page in PAGES})
    bad_links = []
    duplicate_ids = []
    for page in PAGES:
        text = (SITE / page).read_text(encoding="utf-8")
        ids = re.findall(r'\sid="([^"]+)"', text)
        duplicate_ids.extend(f"{page}#{name}" for name in sorted(set(ids)) if ids.count(name) > 1)
        for link in re.findall(r'''(?:href|src|data-src|data-dark|data-light)="([^"#]+)"''', text):
            if link.startswith(("mailto:", "https://", "http://")):
                continue
            if not link.startswith(base_path):
                bad_links.append(f"{page}->unprefixed:{link}")
                continue
            relative = link[len(base_path):].split("?", 1)[0]
            if "\\" in relative:
                bad_links.append(f"{page}->backslash:{link}")
                continue
            target = (SITE / relative).resolve()
            try:
                target.relative_to(SITE.resolve())
            except ValueError:
                bad_links.append(f"{page}->outside:{link}")
                continue
            if not target.is_file():
                bad_links.append(f"{page}->{link}")
        if "styles.css" not in text:
            bad_links.append(f"{page}->styles.css missing")
    if bad_links:
        raise SystemExit("BAD_LINKS=" + ",".join(bad_links))
    if duplicate_ids:
        raise SystemExit("DUPLICATE_IDS=" + ",".join(duplicate_ids))
    doccipher = (SITE / "doccipher.html").read_text(encoding="utf-8")
    doccipher_privacy = (SITE / "doccipher-privacy.html").read_text(encoding="utf-8")
    if f'href="{base_path}doccipher-privacy.html"' not in doccipher:
        raise SystemExit("MISSING_DOCCIPHER_PRIVACY_LINK")
    if "bb16studio@gmail.com" not in doccipher_privacy or "mailto:bb16studio@gmail.com" not in doccipher_privacy:
        raise SystemExit("BAD_DOCCIPHER_PRIVACY_CONTACT")
    if "WebDAV or Nextcloud synchronisation is not available" not in doccipher_privacy:
        raise SystemExit("MISSING_DOCCIPHER_CURRENT_SCOPE")
    for page, required in PRIVACY_REQUIRED.items():
        text = (SITE / page).read_text(encoding="utf-8")
        missing_text = [phrase for phrase in required if phrase not in text]
        if missing_text:
            raise SystemExit(f"MISSING_PRIVACY_TEXT={page}:" + "|".join(missing_text))
        forbidden = PRIVACY_FORBIDDEN + (CONVERTAIR_PRIVACY_FORBIDDEN if page == "convertair-privacy.html" else [])
        stale_text = [phrase for phrase in forbidden if phrase in text]
        if stale_text:
            raise SystemExit(f"FORBIDDEN_PRIVACY_TEXT={page}:" + "|".join(stale_text))
        availability_overclaims = [
            phrase for phrase in COMING_SOON_PRIVACY_FORBIDDEN if phrase in text
        ]
        if availability_overclaims:
            raise SystemExit(
                f"PRIVACY_STORE_AVAILABILITY_OVERCLAIM={page}:"
                + "|".join(availability_overclaims)
            )
    if site_url:
        for page in PAGES:
            text = (SITE / page).read_text(encoding="utf-8")
            expected = site_url.rstrip("/") + base_path + ("" if page == "index.html" else page)
            canonical = re.search(r'<link rel="canonical" href="([^"]+)"', text)
            if not canonical or canonical.group(1) != expected:
                raise SystemExit(f"BAD_CANONICAL={page}:{canonical.group(1) if canonical else 'missing'}")
        if not all(f"<loc>{site_url.rstrip('/')}{base_path}" in (SITE / "sitemap.xml").read_text(encoding="utf-8") for _ in [0]):
            raise SystemExit("BAD_SITEMAP_CANONICAL")
    nested_404 = (SITE / "404.html").read_text(encoding="utf-8")
    if f'href="{base_path}index.html"' not in nested_404 or not re.search(r'href="' + re.escape(base_path + 'styles.css') + r'(?:\?[^\"]*)?"', nested_404):
        raise SystemExit("BAD_NESTED_404_LINKS")
    for asset in ASSETS:
        raw = (SITE / asset).read_bytes()
        if asset in ORIGINAL_LOGOS and hashlib.sha256(raw).hexdigest() != ORIGINAL_LOGOS[asset]:
            raise SystemExit(f"ORIGINAL_LOGO_CHANGED={asset}")
        if asset.endswith(".jpg"):
            if not raw.startswith(b"\xff\xd8\xff"):
                raise SystemExit(f"BAD_JPEG={asset}")
            continue
        if raw[:8] != b"\x89PNG\r\n\x1a\n" or raw[12:16] != b"IHDR":
            raise SystemExit(f"BAD_PNG={asset}")
        width, height = struct.unpack(">II", raw[16:24])
        expected = (709, 784) if asset.endswith("hgq-logo.png") else (1254, 1254) if asset.endswith(("presentation.png", "logo-dark.png")) else (512, 512)
        if (width, height) != expected:
            raise SystemExit(f"BAD_DIMENSIONS={asset}:{width}x{height}")
        if asset.endswith("logo-dark.png") and raw[25] != 6:
            raise SystemExit(f"MISSING_RGBA={asset}")
    css = (SITE / "styles.css").read_text(encoding="utf-8")
    if "overflow-x" in css and "overflow-x: hidden" in css:
        raise SystemExit("UNSAFE_HORIZONTAL_CLIP=styles.css")
    all_text = "\n".join((SITE / p).read_text(encoding="utf-8") for p in PAGES)
    unresolved = sorted(set(re.findall(r"\{[A-Za-z_][A-Za-z0-9_]*\}", all_text)))
    if unresolved:
        raise SystemExit("UNRESOLVED_PLACEHOLDERS=" + ",".join(unresolved))
    forbidden = ["BEGIN " + "PRIVATE KEY", "AI" + "za", "service" + "Account", "google-services" + ".json", "key" + ".properties", "shriverfx" + "@gmail.com", "support" + "@hgq.app", "legal" + "@hgq.app", "preuves de release", "phase courante reste ouverte", "URL publique non configurée", "non prouvé"]
    leaked = [token for token in forbidden if token in all_text]
    if leaked:
        raise SystemExit("FORBIDDEN_PUBLIC_TEXT=" + ",".join(leaked))
    validate_products(config, base_path)
    validate_press_pages(
        {page: (SITE / page).read_text(encoding="utf-8") for page in PRESS_PAGES if (SITE / page).is_file()},
        (SITE / "presse.html").read_text(encoding="utf-8"),
        site_url,
        base_path,
    )
    for page in FEEDBACK_PAGES:
        validate_feedback_markup((SITE / page).read_text(encoding="utf-8"), page)
    print("SITE_VALIDATION_OK")
    print(f"PAGES={len(PAGES)}")
    print(f"ASSETS={len(ASSETS)}")
    print("CANONICAL_OK")
    print("NESTED_404_LINKS_OK")
    print("UNIQUE_IDS_OK")
    print("PRIVACY_TEXT_OK")
    print(f"LOCAL_FEEDBACK_PAGES_OK={len(FEEDBACK_PAGES)}")
    print(f"PRESS_PAGES_OK={len(PRESS_PAGES)}")


if __name__ == "__main__":
    main()
