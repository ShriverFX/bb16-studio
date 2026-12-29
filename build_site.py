#!/usr/bin/env python3
"""Build the dependency-free BB16 Studio static site."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import re
from urllib.parse import urlsplit
from pathlib import Path
from html import escape

import product_pages
import site_i18n
import suite_pages


SITE = Path(__file__).resolve().parent
BB16 = SITE.parents[1]
CONFIG_PATH = SITE / "site.config.json"
CSS_PATH = SITE / "styles.css"

ASSETS = {
    "assets/apps/peaksolo-icon-192.webp": None,
    "assets/branding/convertair-presentation.png": BB16 / "10_STUDIO/ConvertAir/assets/branding/convertair_presentation.png",
    "assets/branding/doccipher-presentation.png": BB16 / "10_STUDIO/DocCipher/assets/branding/doccipher_presentation.png",
    "assets/apps/convertair-icon-512.png": BB16 / "10_STUDIO/ConvertAir/assets/store/icon-512.png",
    "assets/apps/doccipher-icon-512.png": BB16 / "10_STUDIO/DocCipher/docs/store/assets/icon-512.png",
    "assets/apps/hgq-logo.png": BB16 / "10_STUDIO/HGQ/hgq/assets/images/Logo_hgq_fond_transparent.png",
    "assets/branding/bb16-studio-logo.jpg": None,  # Original supplied by the owner, versioned here.
    "assets/branding/bb16-studio-logo-dark.png": None,  # Display derivative supplied for the black site background.
}

NAV = [
    ("index.html", "Accueil"),
    ("studio.html", "Studio"),
    ("apps.html", "Apps"),
    ("support.html", "Support"),
]


def read_config() -> dict:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def normalise_base(value: str) -> str:
    value = value.strip()
    if not value or value == "/":
        return "/"
    return "/" + value.strip("/") + "/"


def page_url(filename: str, site_url: str | None, base_path: str) -> str | None:
    if not site_url:
        return None
    site_url = site_url.rstrip("/")
    if filename == "index.html":
        return f"{site_url}{base_path}"
    return f"{site_url}{base_path}{filename}"


def validate_site_url(site_url: str | None) -> str | None:
    if not site_url:
        return None
    parsed = urlsplit(site_url)
    if parsed.scheme != "https" or not parsed.netloc or parsed.path not in ("", "/") or parsed.query or parsed.fragment:
        raise ValueError("--site-url doit être une origine HTTPS, par exemple https://shriverfx.github.io ; le chemin est fourni par --base-path.")
    return site_url.rstrip("/")


def prefix_internal_links(markup: str, base_path: str) -> str:
    """Prefix local links/media values so nested preview and Pages URLs work."""
    def replace(match: re.Match[str]) -> str:
        attribute, value, closing = match.groups()
        return f'{attribute}{base_path}{value}{closing}'

    pattern = r'((?:href|src|poster)=["\'])(?![A-Za-z][A-Za-z0-9+.-]*:|/|#)([^"\']+)(["\'])'
    return re.sub(pattern, replace, markup)


def header(active: str, compact: bool = False) -> str:
    dark_logo = "assets/branding/bb16-studio-logo-dark-256.webp" if compact else "assets/branding/bb16-studio-logo-dark.png"
    light_logo = "assets/branding/bb16-studio-logo-light-256.webp" if compact else "assets/branding/bb16-studio-logo.jpg"
    dark_size, light_size = (256, 256) if compact else (1254, 1280)
    links = []
    for href, label in NAV:
        current = ' aria-current="page"' if href == active else ""
        links.append(f'<a href="{href}"{current}>{label}</a>')
    return f'''<a class="skip-link" href="#main">Aller au contenu</a>
<header class="site-header">
  <nav class="nav" aria-label="Navigation principale">
    <a class="wordmark" href="index.html" aria-label="BB16 Studio — Accueil"><img class="wordmark-logo logo-dark" src="{dark_logo}" alt="" width="{dark_size}" height="{dark_size}"><img class="wordmark-logo logo-light" src="{light_logo}" alt="" width="{light_size}" height="{light_size}"><span class="wordmark-name">BB16 Studio</span></a>
    <div class="nav-links">{"".join(links)}</div>
    <div class="theme-switch" role="group" aria-label="Apparence" hidden><button class="theme-option" type="button" data-set-theme="light" aria-pressed="false">Clair</button><button class="theme-option" type="button" data-set-theme="dark" aria-pressed="false">Sombre</button></div>
  </nav>
</header>'''


def footer(config: dict) -> str:
    platforms = {
        "x": ("X", {"x.com", "www.x.com"}),
        "instagram": ("Instagram", {"www.instagram.com", "instagram.com"}),
        "tiktok": ("TikTok", {"www.tiktok.com", "tiktok.com"}),
        "linkedin": ("LinkedIn · fondateur", {"www.linkedin.com", "linkedin.com"}),
        "discord": ("Discord", {"discord.gg", "discord.com"}),
        "youtube": ("YouTube", {"www.youtube.com", "youtube.com"}),
    }
    links = []
    for key, (label, hosts) in platforms.items():
        url = config.get("social_profiles", {}).get(key)
        if not url:
            continue
        parsed = urlsplit(url)
        if parsed.scheme != "https" or parsed.hostname not in hosts or parsed.username or parsed.password or parsed.port:
            raise ValueError(f"URL de réseau social non autorisée : {key}")
        links.append(f'<a href="{escape(url)}" target="_blank" rel="noopener noreferrer">{label}</a>')
    socials = f'<nav class="footer-socials" aria-label="Réseaux du studio">{"".join(links)}</nav>' if links else ""
    return f'''<footer class="footer"><div class="container footer-grid">
  <span>© 2026 BB16 Studio · projets numériques indépendants</span>
  <div class="footer-links"><span><a href="support.html">Support</a><a href="privacy.html">Confidentialité</a><a href="legal.html">Mentions légales</a><a href="contact.html">Contact</a></span><a href="presse.html">Kit presse</a></div>
  {socials}
</div></footer>'''


def document(title: str, description: str, active: str, body: str, config: dict, filename: str, scripts: tuple[str, ...] = ()) -> str:
    compact = True
    dark_icon = "assets/branding/bb16-studio-logo-dark-256.webp" if compact else "assets/branding/bb16-studio-logo-dark.png"
    light_icon = "assets/branding/bb16-studio-logo-light-256.webp" if compact else "assets/branding/bb16-studio-logo.jpg"
    icon_type = "image/webp" if compact else "image/png"
    site_url = config.get("site_url")
    base_path = normalise_base(config.get("base_path", "/"))
    canonical = page_url(filename, site_url, base_path)
    canonical_tag = f'<link rel="canonical" href="{escape(canonical)}">' if canonical else ""
    og_url = f'<meta property="og:url" content="{escape(canonical)}">' if canonical else ""
    og_asset = {"convertair.html": "assets/branding/convertair-share.jpg", "doccipher.html": "assets/branding/doccipher-presentation.png", "hgq.html": "assets/apps/hgq-logo.png"}.get(filename, "assets/branding/bb16-studio-logo-dark.png")
    og_image = page_url(og_asset, site_url, base_path)
    og_image_tag = f'<meta property="og:image" content="{escape(og_image)}">' if og_image else ""
    if og_image and filename == "convertair.html":
        og_image_tag += ('\n  <meta property="og:image:type" content="image/jpeg">'
                         '\n  <meta property="og:image:width" content="1200">'
                         '\n  <meta property="og:image:height" content="630">'
                         '\n  <meta property="og:image:alt" content="ConvertAir">'
                         '\n  <meta name="twitter:card" content="summary_large_image">')
    email = escape(config["contact_email"])
    asset_version = hashlib.sha256(CSS_PATH.read_bytes() + (SITE / "theme.js").read_bytes() + (SITE / "product.js").read_bytes()).hexdigest()[:12]
    extra_scripts = "".join(f'\n  <script src="{name}?v={asset_version}" defer></script>' for name in scripts)
    body_class = ' class="product-page"' if "product.js" in scripts else ""
    body = suite_pages.enrich_policy(body, filename)
    raw = f'''<!doctype html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#0097D7">
  <meta name="description" content="{escape(description)}">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="BB16 Studio">
  <meta property="og:title" content="{escape(title)} · BB16 Studio">
  <meta property="og:description" content="{escape(description)}">
  {og_url}{og_image_tag}{canonical_tag}
  <link id="site-icon" rel="icon" type="{icon_type}" href="{dark_icon}" data-dark="{base_path}{dark_icon}" data-light="{base_path}{light_icon}">
  <script src="theme.js?v={asset_version}"></script>
  <link rel="stylesheet" href="styles.css?v={asset_version}">{extra_scripts}
  <title>{escape(title)} · BB16 Studio</title>
</head>
<body{body_class}>
  {header(active, compact)}
  <main id="main">{body}</main>
  {footer(config)}
</body>
</html>
'''
    return prefix_internal_links(raw, base_path)


PRODUCT_META = {
    "convertair": ("ConvertAir", "ConvertAir : scanner, convertir, fusionner, signer et reconnaître le texte de vos documents sur votre téléphone Android."),
    "doccipher": ("DocCipher", "DocCipher : un coffre chiffré sur votre téléphone pour vos papiers importants, sans compte ni serveur documentaire."),
    "hgq": ("HGQ", "Hard Gamer Quiz : des duels en temps réel sur la culture jeu vidéo."),
}


def product_page(kind: str, config: dict) -> tuple[str, str]:
    """Page produit premium : contenu et médias décrits dans product_pages.py."""
    title, description = PRODUCT_META[kind]
    body = product_pages.product_body(kind, config)
    return title, document(title, description, "apps.html", body, config, f"{kind}.html", scripts=("product.js",))


# ---------------------------------------------------------------------------
# DÉCISIONS PROPRIÉTAIRE EN ATTENTE — pages de confidentialité (jamais rendu).
# Tant que le propriétaire ne les a pas tranchés, ces points ne sont PAS écrits
# dans les pages. Ne rien inventer à leur place.
#
# 1. Identité du responsable du traitement. Les deux pages nomment « BB16
#    Studio » et bb16studio@gmail.com, rien de plus : site.config.json porte
#    legal_name et public_address à null. L'article 13(1)(a) du RGPD demande
#    l'identité et les coordonnées du responsable, et Google Play attend que
#    l'entité corresponde au nom de développeur de la fiche. À fournir : nom
#    légal (personne physique ou société), adresse postale, numéro
#    d'immatriculation le cas échéant.
# 2. DocCipher, public visé et enfants. Le dépôt DocCipher ne déclare aucun
#    public cible. Pour ConvertAir, docs/store/data-safety.md répond
#    « Families : Non » et le brouillon docs/store/politique-confidentialite.md
#    contient la phrase « Enfants » reprise dans la page. La section
#    « Enfants » de DocCipher s'écrit une fois la tranche d'âge déclarée dans la
#    Play Console.
# 3. Durées de conservation chiffrées. Les pages donnent le critère : tant que
#    la donnée d'achat sert à gérer et restaurer l'achat, et suppression sur
#    demande. Une durée précise, ainsi que la conservation des emails de
#    support, restent à fixer par le propriétaire.
# 4. DocCipher, Premium en 1.0.0 (revue DC-L1-C2 du 22/09). Si la version
#    publiée ne vend rien, la section « Achats facultatifs », la permission
#    BILLING et le formulaire Data Safety sont à revoir avec cette décision.
#    Si Premium est rebranché avec une configuration de RevenueCat au
#    démarrage (entitlementBootstrapProvider, comme ConvertAir), la section
#    doit reprendre la formulation ConvertAir « à chaque lancement… même si
#    vous n'avez rien acheté ».
# 5. Base légale de la vérification Premium sans achat (revue P2 du 22/09 :
#    ConvertAir contacte RevenueCat à chaque lancement connecté et à chaque
#    retour au premier plan ; DocCipher, dès que l'application contacte
#    RevenueCat, y compris pour afficher les offres). Les deux pages retiennent
#    l'exécution du contrat d'utilisation de l'application (article 6,
#    paragraphe 1, point b, du RGPD), au même titre que le traitement d'un
#    achat. Le propriétaire peut préférer y substituer son intérêt légitime
#    (article 6, paragraphe 1, point f, du RGPD) — par exemple si ce contact
#    est jugé accessoire au contrat plutôt que nécessaire à son exécution ;
#    cela changerait aussi le droit d'opposition ouvert pour cette finalité.
#
# À CONFIRMER AVANT PUBLICATION — écrit dans les pages, à retirer si le
# propriétaire ne le confirme pas :
#
# 6. Accord de traitement RevenueCat. Les deux pages affirment que le transfert
#    vers RevenueCat, Inc. est encadré par les clauses contractuelles types de
#    son accord de traitement (DPA), et proposent d'en envoyer une copie. Cela
#    vient du DPA public de RevenueCat, pas d'une acceptation constatée pour le
#    compte BB16. Sans confirmation que ce DPA s'applique au compte, retirer la
#    phrase « Vous pouvez en demander une copie » et la mention des clauses.
# 7. Diagnostics ML Kit (documentation Google consultée le 19/10/2026). Les
#    SDK Android collectent des informations techniques pour le diagnostic et
#    l'analyse d'utilisation, même lorsque le contenu documentaire reste traité
#    sur l'appareil. La politique ConvertAir les décrit donc explicitement et ne
#    prétend plus que le retrait de composants de manifeste supprime toute
#    collecte. Une capture réseau sur appareil reste NOT_OBSERVED.
# ---------------------------------------------------------------------------


def convertair_privacy_body(email: str) -> str:
    """Politique de confidentialité ConvertAir, bilingue sur une seule URL.

    COMPATIBILITÉ DE L'URL HISTORIQUE — la page racine garde le français et
    sa section anglaise balisée `lang="en"`, utilisée par les liens existants.
    `site_i18n` génère désormais les variantes séparées depuis la partie
    française complète, sans répéter cette section anglaise. Les liens de
    langue n'obligent pas l'application à changer sa constante historique.

    D'OÙ VIENT CHAQUE PHRASE — ce qui décrit l'application est adossé à une
    lecture du code de ConvertAir : manifeste release et test
    `expected_permissions_test.dart`, wrapper RevenueCat et
    `entitlementBootstrapProvider` (RevenueCat contacté à chaque lancement),
    caches locaux d'achat (droit Premium, offres, quota), règles de sauvegarde,
    dépendances de `pubspec.yaml`, `FontPackChannel.kt`, services de partage et
    d'impression. Les données jointes à chaque requête RevenueCat viennent des
    en-têtes du SDK embarqué (purchases 10.22.1). Le rôle de sous-traitant de RevenueCat et les clauses
    contractuelles types viennent de l'accord de traitement des données publié
    par RevenueCat (revenuecat.com/dpa, lu le 22 septembre 2026). Ce qui relève
    d'une décision du propriétaire n'est pas écrit : voir le bloc DÉCISIONS
    PROPRIÉTAIRE ci-dessus.
    """
    return f'''<section class="section"><div class="container prose">
<p class="eyebrow">ConvertAir · application mobile</p>
<h1>Politique de confidentialité</h1>
<p class="lede">ConvertAir traite vos documents sur votre appareil. Cette page décrit ce que l'application fait réellement, ce qu'elle ne fait pas, les données d'achat qu'elle envoie et son recours borné aux services Google Play.</p>
<p class="meta">Dernière mise à jour : 3 novembre 2026 · <a href="#english">Read this page in English</a></p>

<h2>Responsable du traitement</h2>
<p>Le responsable du traitement est BB16 Studio, éditeur de ConvertAir. Pour toute question ou demande sur vos données, écrivez à <a href="mailto:{email}">{email}</a>. Cette politique couvre la version Android de ConvertAir disponible sur Google Play.</p>

<h2>Vos documents restent sur votre appareil</h2>
<p>La numérisation, les conversions, l'assemblage, la compression, l'annotation, la signature et la reconnaissance de texte (OCR) s'exécutent sur votre téléphone. Lors de ces traitements documentaires locaux, aucun document, aucune image et aucun texte reconnu n'est transmis à BB16 Studio ni à un tiers.</p>
<p>La reconnaissance de texte utilise des modèles embarqués dans l'application : elle a lieu sur l'appareil, et ConvertAir n'envoie aucune image à un serveur pour cela. La capture de documents est déléguée aux services Google Play installés sur votre téléphone ; ConvertAir ne transmet lui-même aucun document, mais ce traitement se déroule dans un composant Google, régi par la politique de confidentialité de Google et non par la nôtre.</p>

<h2>Partage, enregistrement et impression</h2>
<p>Un fichier ne quitte ConvertAir que lorsque vous le décidez : partage par la feuille de partage d'Android, enregistrement à l'emplacement que vous choisissez, ou impression. Il part alors vers l'application, le dossier ou le service d'impression que vous avez désigné, qui le traite selon ses propres règles. BB16 Studio n'en reçoit aucune copie.</p>

<h2>Accès d'examen en ligne facultatif</h2>
<p>L'accès réservé à l'examen est facultatif et nécessite une connexion. Lorsque vous l'activez, ConvertAir envoie au service de vérification le code d'accès que vous avez saisi et un identifiant de requête aléatoire. Le service conserve dans D1 une empreinte du code et son état d'autorisation. Cloudflare traite l'adresse IP et les métadonnées réseau nécessaires à l'acheminement, à la protection et au fonctionnement de la requête. Aucun document, aucune image ni aucun texte reconnu n'est envoyé à ce service. Vous pouvez retirer cet accès depuis son écran ; son retrait ne modifie pas un achat Google Play.</p>
<p>Cloudflare peut aussi traiter des journaux opérationnels et de sécurité selon sa politique de confidentialité et la configuration appliquée au service. Leurs catégories et durées de conservation varient selon ces règles et cette configuration.</p>

<h2>Connexions réseau : achats et diagnostics techniques Google</h2>
<p>ConvertAir ouvre directement une connexion réseau pour les achats. À chaque lancement, si l'appareil est connecté, et à nouveau lorsque l'application revient au premier plan, ConvertAir vérifie l'état de votre accès Premium auprès de RevenueCat, même si vous n'avez rien acheté. L'affichage des offres, l'achat et la restauration d'un achat passent par le même chemin. Le paiement est réalisé par Google Play. La vérification de l'achat et de votre accès Premium est confiée à RevenueCat, un prestataire qui agit pour le compte de BB16 Studio et sur ses instructions (sous-traitant au sens du RGPD). Les SDK Android ML Kit intégrés peuvent par ailleurs transmettre à Google les données techniques de diagnostic et d'analyse d'utilisation décrites ci-dessous.</p>
<p>À chacun de ces échanges, RevenueCat reçoit :</p>
<ul>
<li>un identifiant d'utilisateur aléatoire, créé par le SDK RevenueCat au premier lancement ;</li>
<li>des informations techniques jointes à chaque requête : la plateforme et la version d'Android, le modèle et la marque de l'appareil, la ou les langues de l'appareil, le pays de votre compte Google Play, l'identifiant de l'application, la version de l'application et celle du SDK ;</li>
<li>l'adresse IP de votre connexion, que reçoit tout serveur contacté et dont un pays approximatif peut être déduit.</li>
</ul>
<p>Lors d'un achat ou d'une restauration, RevenueCat reçoit en plus le jeton d'achat (reçu) Google Play, le produit acheté, son prix et sa devise, et les dates de la transaction. Il en déduit l'état de votre accès Premium (actif ou expiré).</p>
<p>Cet identifiant ne contient ni votre nom ni votre adresse email, mais il n'est pas anonyme : il est associé à vos achats Google Play, eux-mêmes liés à votre compte Google, et une restauration d'achat peut le relier aux identifiants de vos autres installations. C'est une donnée pseudonyme. Aucun compte n'est créé ; dans RevenueCat, la collecte automatique de l'identifiant publicitaire et de l'identifiant Android est désactivée, tout comme les diagnostics de ce SDK.</p>
<p>Comme pour tout achat sur le Play Store, Google Play reçoit votre compte Google, le produit et vos informations de paiement. Google traite ces données en tant que responsable distinct, selon sa propre politique de confidentialité. Dans sa console, Google Play fournit à BB16 Studio les informations de commande nécessaires à la gestion des ventes, notamment le numéro de commande, le produit, le prix et le pays d'achat. BB16 Studio ne voit jamais vos coordonnées bancaires.</p>

<h2>Finalité et base légale</h2>
<p>Les échanges avec RevenueCat servent à gérer vos achats et vos droits Premium :</p>
<ul>
<li>vérifier votre accès Premium à chaque lancement connecté et à chaque retour au premier plan, pour toute installation, y compris si vous n'avez rien acheté : ce traitement est nécessaire à l'exécution du contrat d'utilisation de l'application (article 6, paragraphe 1, point b, du RGPD) ;</li>
<li>traiter un achat ou une restauration : ce traitement est nécessaire à l'exécution du contrat d'achat (article 6, paragraphe 1, point b, du RGPD).</li>
</ul>
<p>Les données d'achat permettent aussi des statistiques de ventes et d'abonnements dans RevenueCat. Elles ne servent ni à la publicité, ni au profilage publicitaire, ni au suivi publicitaire. Si vous nous écrivez, votre message et votre adresse email servent à vous répondre, sur la base de notre intérêt légitime à le faire, ou de nos obligations légales lorsque vous exercez vos droits.</p>

<h2>Transfert hors de l'Union européenne</h2>
<p>RevenueCat, Inc. est établie aux États-Unis, où les données d'achat décrites ci-dessus sont traitées. Ce transfert est encadré par les clauses contractuelles types de la Commission européenne, intégrées à l'accord de traitement des données de RevenueCat. Vous pouvez en demander une copie à <a href="mailto:{email}">{email}</a>.</p>

<h2>Durée de conservation</h2>
<p>RevenueCat conserve les données d'achat tant qu'elles servent à gérer et à restaurer un achat. BB16 Studio demande leur effacement lorsqu'il peut relier les données RevenueCat à votre demande (voir « Vos droits »). Si vous n'avez jamais acheté, les vérifications créent chez RevenueCat des données pseudonymes limitées à l'identifiant et aux informations techniques décrites plus haut ; elles sont conservées tant que l'application reste installée et contacte RevenueCat. Sans numéro de commande ni identifiant RevenueCat accessible, BB16 Studio peut ne pas savoir avec certitude quelles données vous concernent. BB16 Studio explique alors cette limite et ne promet pas un effacement qu'il ne peut pas vérifier. Google Play conserve ses propres données de commande selon sa politique. Les données stockées sur votre appareil y restent jusqu'à ce que vous les supprimiez ou désinstalliez l'application.</p>

<h2>Ce que l'application ne fait pas</h2>
<ul>
<li>Aucun compte, aucune inscription, aucune adresse email demandée.</li>
<li>RevenueCat traite les données d'achat décrites ci-dessus, y compris pour les statistiques de ventes. Aucun SDK de suivi de l'utilisation des documents ni de rapport de plantage n'est ajouté.</li>
<li>Les SDK Android ML Kit peuvent toutefois transmettre à Google, pour le diagnostic et l'analyse d'utilisation, des informations sur l'appareil et l'application, un identifiant d'appareil pour les fonctions fournies par les services Google Play, des identifiants propres à chaque installation, des mesures de performance, la configuration et les événements d'API, les versions de fonction, les codes d'erreur et la taille des entrées et sorties. La <a href="https://developers.google.com/ml-kit/android-data-disclosure" rel="noopener">liste officielle publiée par Google pour ML Kit</a> mentionne les tailles des entrées et sorties, mais ne mentionne pas le contenu des documents, images ou textes reconnus parmi les diagnostics collectés. Les données sont chiffrées en transit par HTTPS et Google indique que ML Kit ne les transfère pas à des tiers.</li>
<li>Aucun identifiant publicitaire : la permission <code>com.google.android.gms.permission.AD_ID</code> n'est pas déclarée.</li>
<li>Aucune publicité, aucune vente de données, aucun partage à des fins commerciales.</li>
<li>Aucun suivi d'une application à l'autre ni d'un site à l'autre.</li>
</ul>

<h2>Rapports de plantage d'Android</h2>
<p>Si vous avez accepté, dans les réglages de votre appareil, de partager les données d'utilisation et de diagnostic avec Google, Android peut envoyer à Google des rapports de plantage et de performance. Google Play les met à la disposition de BB16 Studio dans sa console (Android Vitals), sous forme de statistiques agrégées et de rapports techniques : modèle d'appareil, version d'Android, trace de l'erreur. Ce mécanisme appartient au système, pas à ConvertAir. Ces rapports ne contiennent ni vos documents, ni votre nom, ni votre adresse email, et vous pouvez les désactiver dans les réglages de l'appareil.</p>

<h2>Avis dans Google Play</h2>
<p>À partir du troisième résultat réussi réellement affiché, ConvertAir peut demander aux services Google Play installés sur l'appareil de proposer l'interface officielle de notation intégrée. La demande n'est jamais faite au démarrage, pendant un traitement, après une erreur ou après un lot partiellement réussi. Deux tentatives sont séparées d'au moins 60 jours ; si le service est indisponible ou échoue, l'application reste silencieuse. Google Play peut décider de ne rien afficher. ConvertAir ne reçoit ni note ni commentaire et ne sait pas si l'interface a été montrée. Aucun document, image, texte reconnu ou contenu saisi n'est transmis par cet appel.</p>
<p>Le bouton « Noter l'application » des Réglages ouvre la fiche Store par un geste manuel séparé ; il n'utilise ni le compteur de succès ni le délai de 60 jours.</p>

<h2>Permissions Android</h2>
<p>Le manifeste du build Android préparé pour Google Play déclare exactement trois entrées :</p>
<ul>
<li><code>android.permission.INTERNET</code> — l'accès d'examen en ligne facultatif, les achats via RevenueCat et les diagnostics techniques ML Kit décrits ci-dessus ;</li>
<li><code>com.android.vending.BILLING</code> — la facturation Google Play ;</li>
<li>une permission de signature interne à l'application, qui n'ouvre aucune capacité de l'appareil.</li>
</ul>
<p>Aucune permission de caméra, de localisation, de contacts, de microphone ou de stockage étendu n'est demandée. Les fichiers que vous ouvrez le sont par le sélecteur de fichiers du système ou par un partage entrant : l'application en reçoit un accès temporaire, le temps d'en faire une copie locale.</p>

<h2>Sauvegarde et transfert d'appareil</h2>
<p>La sauvegarde automatique d'Android est désactivée et les règles d'extraction excluent explicitement la sauvegarde vers le cloud et le transfert d'un appareil à l'autre. Les données de l'application ne sont donc pas téléversées vers un espace Google Drive ni recopiées vers un nouveau téléphone par ces canaux.</p>
<p>Le SDK d'achats Android peut demander à Google Block Store de sauvegarder l'identifiant pseudonyme lié aux achats, afin de faciliter leur restauration. Ce canal est distinct de la sauvegarde des fichiers de l'application désactivée ci-dessus ; il ne porte pas vos documents.</p>

<h2>Ce qui est conservé sur votre appareil</h2>
<p>Les fichiers que vous produisez, un historique local des opérations, vos préférences d'affichage et vos signatures enregistrées, dans l'espace privé de l'application. Les images de signature sont chiffrées sur l'appareil. L'historique peut être purgé automatiquement au bout de 30 jours, de 90 jours, ou conservé, selon le réglage que vous choisissez dans l'écran Réglages.</p>
<p>Pour fonctionner hors ligne, l'application y garde aussi l'état de vos achats : le dernier état connu de votre accès Premium et le compteur des opérations gratuites du jour, tous deux chiffrés, les dernières offres affichées avec leurs prix, et les données que le SDK RevenueCat conserve en cache, dont son identifiant. Rien de cela ne contient vos documents.</p>
<p>Désinstaller ConvertAir efface cet espace privé, y compris les fichiers produits que vous n'avez ni partagés ni enregistrés ailleurs. Les copies enregistrées hors de l'application restent à l'emplacement choisi.</p>

<h2>Polices supplémentaires, téléchargées par Google Play</h2>
<p>Pour produire un PDF interrogeable en chinois, en japonais, en coréen ou dans une écriture devanagari, ConvertAir a besoin de polices supplémentaires. Elles ne sont téléchargées que si vous le demandez, depuis l'écran Réglages ou les options de reconnaissance de texte. Le téléchargement est assuré par Google Play (Play Asset Delivery), comme une mise à jour de l'application : ConvertAir n'ouvre aucune connexion pour cela et ne transmet aucun document. Google Play, qui reçoit cette demande, applique sa propre politique de confidentialité.</p>

<h2>Enfants</h2>
<p>ConvertAir est destiné aux personnes âgées de 13 ans ou plus et ne s'adresse pas aux enfants de moins de 13 ans. Les traitements techniques et d'achat décrits dans cette politique s'appliquent de la même manière lorsqu'une personne mineure utilise l'application.</p>

<h2>Vos droits</h2>
<p>Vos documents, votre historique et vos signatures ne se trouvent que sur votre appareil : vous les consultez, les exportez et les supprimez vous-même, dans l'application ou en la désinstallant. BB16 Studio n'en détient aucune copie.</p>
<p>Pour les données que RevenueCat traite pour le compte de BB16 Studio, vous pouvez demander l'accès, la rectification, l'effacement, la limitation ou la portabilité, et vous opposer au traitement lorsqu'il repose sur notre intérêt légitime. Écrivez à <a href="mailto:{email}">{email}</a>. Si vous avez acheté, indiquez votre numéro de commande Google Play : il commence par « GPA. » et figure dans l'email de reçu envoyé par Google Play. Si vous n'avez jamais acheté, indiquez le « RevenueCat App User ID » si votre version de l'application l'affiche. Si votre version ne permet pas d'afficher cet identifiant et si vous n'avez pas de numéro de commande, BB16 Studio peut ne pas savoir avec certitude quelles données RevenueCat vous concernent. BB16 Studio vous expliquera cette limite et ne déclarera pas avoir effacé des données qu'il n'a pas pu identifier comme vôtres. Le RGPD nous donne un mois pour vous répondre.</p>
<p>Effacer ces données n'annule pas votre achat : Google Play le conserve, et une restauration le retrouve. Tant que l'application reste installée, chaque lancement avec une connexion transmet de nouveau à RevenueCat son identifiant et les informations techniques décrites plus haut. Un abonnement se gère et s'annule dans Google Play.</p>
<p>Si vous estimez que vos droits ne sont pas respectés, vous pouvez introduire une réclamation auprès d'une autorité de protection des données, en France la <a href="https://www.cnil.fr/" rel="noopener">CNIL</a>.</p>

<h2>Modifications</h2>
<p>Si le comportement de l'application change, cette page est mise à jour avec lui et la date ci-dessus change.</p>

<hr>

<div lang="en">
<h2 id="english">English version</h2>
<p class="lede">ConvertAir processes your documents on your device. This page describes what the app actually does, what it does not do, the purchase data it sends and its bounded use of Google Play services.</p>
<p class="meta">Last updated: 3 November 2026 · <a href="#main">Lire cette page en français</a></p>

<h3>Data controller</h3>
<p>The data controller is BB16 Studio, publisher of ConvertAir. For any question or request about your data, write to <a href="mailto:{email}">{email}</a>. This policy covers the Android version of ConvertAir available on Google Play.</p>

<h3>Your documents stay on your device</h3>
<p>Scanning, conversions, merging, compression, annotation, signing and text recognition (OCR) all run on your phone. During this local document processing, no document, no image and no recognised text is sent to BB16 Studio or to any third party.</p>
<p>Text recognition uses models bundled inside the app: it runs on the device, and ConvertAir sends no image to any server for it. Document capture is delegated to the Google Play services installed on your phone; ConvertAir itself transmits no document, but that step runs inside a Google component, governed by Google's privacy policy rather than ours.</p>

<h3>Sharing, saving and printing</h3>
<p>A file leaves ConvertAir only when you decide so: sharing through the Android share sheet, saving to a location you choose, or printing. It then goes to the app, folder or print service you selected, which handles it under its own rules. BB16 Studio receives no copy.</p>

<h3>Optional online review access</h3>
<p>Review access is optional and requires an internet connection. When you activate it, ConvertAir sends the access code you entered and a random request identifier to the verification service. The service stores a hash of the code and its authorization status in D1. Cloudflare processes the IP address and network metadata needed to route, protect and operate the request. No document, image or recognised text is sent to this service. You can remove this access from its screen; removing it does not change a Google Play purchase.</p>
<p>Cloudflare may also process operational and security logs under its privacy policy and the configuration applied to the service. Their categories and retention periods vary under those rules and that configuration.</p>

<h3>Network connections: purchases and Google technical diagnostics</h3>
<p>ConvertAir directly opens a network connection for purchases. Each time the app starts with a connection, and again when it returns to the foreground, ConvertAir checks your Premium access with RevenueCat, even if you have bought nothing. Showing the offers, buying and restoring a purchase use the same path. The payment is carried out by Google Play. Checking the purchase and your Premium access is entrusted to RevenueCat, a provider acting on behalf of BB16 Studio and on its instructions (a processor under the GDPR). The Android ML Kit SDKs included in the app may also send Google the diagnostic and usage analytics technical data described below.</p>
<p>With each of these exchanges, RevenueCat receives:</p>
<ul>
<li>a random user identifier, created by the RevenueCat SDK the first time the app starts;</li>
<li>technical information attached to each request: the platform and Android version, the device model and brand, the device language or languages, the country of your Google Play account, the app identifier, the app version and the SDK version;</li>
<li>the IP address of your connection, which any server contacted receives and from which an approximate country can be derived.</li>
</ul>
<p>When you buy or restore a purchase, RevenueCat also receives the Google Play purchase token (receipt), the product purchased, its price and currency, and the transaction dates. From these it determines the status of your Premium access (active or expired).</p>
<p>This identifier contains neither your name nor your email address, but it is not anonymous: it is associated with your Google Play purchases, which are linked to your Google account, and restoring a purchase can link it to the identifiers of your other installations. It is pseudonymous data. No account is created; in RevenueCat, automatic collection of the advertising ID and Android ID is turned off, as are that SDK's diagnostics.</p>
<p>As with any Play Store purchase, Google Play receives your Google account, the product and your payment details. Google processes this data as a separate controller, under its own privacy policy. In its console, Google Play gives BB16 Studio the order information needed to manage sales, including the order number, product, price and country of purchase. BB16 Studio never sees your payment card details.</p>

<h3>Purpose and legal basis</h3>
<p>Exchanges with RevenueCat manage your purchases and Premium access:</p>
<ul>
<li>checking your Premium access at every connected launch and every return to the foreground, for every installation, including if you have bought nothing: this processing is necessary for the performance of the contract for using the app (GDPR Article 6(1)(b));</li>
<li>handling a purchase or a restore: this processing is necessary for the performance of the purchase contract (GDPR Article 6(1)(b)).</li>
</ul>
<p>Purchase data also supports sales and subscription statistics in RevenueCat. It is not used for advertising, advertising profiling or advertising tracking. If you write to us, your message and email address are used to answer you, on the basis of our legitimate interest in doing so, or of our legal obligations when you exercise your rights.</p>

<h3>Transfer outside the European Union</h3>
<p>RevenueCat, Inc. is based in the United States, where the purchase data described above is processed. This transfer is covered by the European Commission's standard contractual clauses, included in RevenueCat's data processing agreement. You can request a copy at <a href="mailto:{email}">{email}</a>.</p>

<h3>Retention</h3>
<p>RevenueCat keeps purchase data while it is used to manage and restore a purchase. BB16 Studio asks for erasure when it can link the RevenueCat data to your request (see "Your rights"). If you have never bought anything, the checks create at RevenueCat pseudonymous data limited to the identifier and technical information described above; it is kept while the app remains installed and contacts RevenueCat. Without an order number or an accessible RevenueCat identifier, BB16 Studio may be unable to determine with certainty which data concerns you. BB16 Studio then explains this limit and does not promise erasure it cannot verify. Google Play keeps its own order data according to its policy. Data stored on your device stays there until you delete it or uninstall the app.</p>

<h3>What the app does not do</h3>
<ul>
<li>No account, no sign-up, no email address requested.</li>
<li>RevenueCat processes the purchase data described above, including for sales statistics. No SDK for tracking document usage or reporting crashes is added.</li>
<li>The Android ML Kit SDKs may nevertheless send Google, for diagnostics and usage analytics, device and app information, a device identifier for features provided through Google Play services, per-installation identifiers, performance metrics, API configuration and events, feature versions, error codes, and input and output sizes. The <a href="https://developers.google.com/ml-kit/android-data-disclosure" rel="noopener">official list published by Google for ML Kit</a> mentions input and output sizes, but does not list document, image or recognised-text content among the diagnostics collected. The data is encrypted in transit with HTTPS, and Google states that ML Kit does not transfer it to third parties.</li>
<li>No advertising identifier: the <code>com.google.android.gms.permission.AD_ID</code> permission is not declared.</li>
<li>No advertising, no sale of data, no sharing for commercial purposes.</li>
<li>No tracking across apps or across websites.</li>
</ul>

<h3>Android crash reports</h3>
<p>If you agreed, in your device settings, to share usage and diagnostics data with Google, Android may send crash and performance reports to Google. Google Play makes them available to BB16 Studio in its console (Android Vitals), as aggregated statistics and technical reports: device model, Android version, error trace. This mechanism belongs to the system, not to ConvertAir. These reports contain none of your documents, nor your name or email address, and you can turn them off in your device settings.</p>

<h3>Reviews in Google Play</h3>
<p>From the third successful result actually shown, ConvertAir may ask the Google Play services installed on the device to offer the official in-app review interface. It never makes this request at startup, during processing, after an error or after a partially successful batch. Attempts are at least 60 days apart; if the service is unavailable or fails, the app stays silent. Google Play may decide to show nothing. ConvertAir receives neither a rating nor a comment and cannot tell whether the interface was shown. No document, image, recognised text or user-entered content is sent by this call.</p>
<p>The “Rate the app” button in Settings opens the Store listing through a separate manual gesture; it uses neither the success counter nor the 60-day delay.</p>

<h3>Android permissions</h3>
<p>The Android build prepared for Google Play declares exactly three manifest entries:</p>
<ul>
<li><code>android.permission.INTERNET</code> — optional online review access, purchases through RevenueCat and the ML Kit technical diagnostics described above;</li>
<li><code>com.android.vending.BILLING</code> — Google Play billing;</li>
<li>an app-internal signature permission, which grants no device capability.</li>
</ul>
<p>No camera, location, contacts, microphone or broad storage permission is requested. Files you open come through the system file picker or through an incoming share: the app receives temporary access, just long enough to make a local copy.</p>

<h3>Backup and device transfer</h3>
<p>Android's automatic backup is disabled, and the data-extraction rules explicitly exclude both cloud backup and device-to-device transfer. The app's data is therefore not uploaded to a Google Drive space, nor copied to a new phone through those channels.</p>
<p>The Android purchase SDK may ask Google Block Store to back up the pseudonymous purchase identifier to support restoration. This is separate from the disabled backup of app files described above and carries no documents.</p>

<h3>What is kept on your device</h3>
<p>The files you produce, a local history of operations, your display preferences and your saved signatures, in the app's private storage. Signature images are encrypted on the device. History can be purged automatically after 30 days, after 90 days, or kept, depending on the setting you choose in the Settings screen.</p>
<p>To work offline, the app also keeps the state of your purchases there: the last known status of your Premium access and the count of the day's free operations, both encrypted, the last offers shown with their prices, and the data the RevenueCat SDK keeps in its cache, including its identifier. None of this contains your documents.</p>
<p>Uninstalling ConvertAir erases that private storage, including produced files that you have neither shared nor saved elsewhere. Copies saved outside the app remain where you put them.</p>

<h3>Additional fonts, downloaded by Google Play</h3>
<p>To produce a searchable PDF in Chinese, Japanese, Korean or a Devanagari script, ConvertAir needs additional fonts. They are downloaded only if you ask, from the Settings screen or the text-recognition options. The download is handled by Google Play (Play Asset Delivery), like an app update: ConvertAir opens no connection for it and sends no document. Google Play, which receives the request, applies its own privacy policy.</p>

<h3>Children</h3>
<p>ConvertAir is intended for people aged 13 or older and is not directed at children under 13. The technical and purchase processing described in this policy applies in the same way when a minor uses the app.</p>

<h3>Your rights</h3>
<p>Your documents, history and signatures exist only on your device: you view, export and delete them yourself, in the app or by uninstalling it. BB16 Studio holds no copy of them.</p>
<p>For the data that RevenueCat processes on behalf of BB16 Studio, you can request access, rectification, erasure, restriction or portability, and object to processing based on our legitimate interest. Write to <a href="mailto:{email}">{email}</a>. If you bought something, give your Google Play order number: it starts with "GPA." and appears in the receipt email sent by Google Play. If you never bought anything, give the RevenueCat App User ID if your version of the app displays it. If your version cannot display this identifier and you have no order number, BB16 Studio may be unable to determine with certainty which RevenueCat data concerns you. BB16 Studio will explain this limit and will not claim to have erased data it could not identify as yours. The GDPR gives us one month to reply.</p>
<p>Erasing this data does not cancel your purchase: Google Play keeps it, and a restore finds it again. As long as the app stays installed, each launch with a connection sends its identifier and the technical information described above to RevenueCat again. Subscriptions are managed and cancelled in Google Play.</p>
<p>If you believe your rights are not respected, you can lodge a complaint with a data protection authority; in France, the <a href="https://www.cnil.fr/" rel="noopener">CNIL</a>.</p>

<h3>Changes</h3>
<p>If the app's behaviour changes, this page changes with it and the date above is updated.</p>
</div>

<div class="actions"><a class="button secondary" href="convertair.html">Retour à ConvertAir</a><a class="button" href="contact.html">Nous écrire</a></div>
</div></section>'''


def doccipher_privacy_body(email: str) -> str:
    """Politique de confidentialité DocCipher, français et anglais.

    Même construction que la page ConvertAir. Ce qui décrit l'application est
    adossé au code de DocCipher : manifeste et test
    `expected_permissions_test.dart` (cinq permissions, dont USE_BIOMETRIC et
    USE_FINGERPRINT bornée à l'API 28), `biometric_gate.dart`, wrapper
    RevenueCat, règles d'extraction des données, `vault_import_sheet.dart`
    (import par fichier ou image, aucun scanner dans le parcours du coffre),
    `recovery_kit_screen.dart` (impression, PDF, copie), décision D-0051 et
    checkpoint PC-2/PC-3 du 30 septembre 2026. Les parcours de panique, de
    leurre et d'avis Google Play restent décrits selon leurs limites locales et
    sans transformer leur validation hôte en preuve appareil ou Store. Aucune
    section « Enfants » : voir le point 2 du bloc DÉCISIONS PROPRIÉTAIRE.
    """
    return f'''<section class="section"><div class="container prose">
<p class="eyebrow">DocCipher · application mobile</p>
<h1>Politique de confidentialité</h1>
<p class="lede">DocCipher conserve vos documents dans un coffre chiffré sur votre appareil. Il n'existe ni compte DocCipher ni serveur documentaire BB16 Studio.</p>
<p class="meta">Dernière mise à jour : 3 novembre 2026 · <a href="#english">Read this page in English</a></p>

<h2>Responsable du traitement</h2>
<p>Le responsable du traitement est BB16 Studio, éditeur de DocCipher. Pour toute question ou demande sur vos données, écrivez à <a href="mailto:{email}">{email}</a>. Cette politique couvre la version Android de DocCipher disponible sur Google Play.</p>

<h2>Documents et chiffrement local</h2>
<p>Les documents importés, leurs aperçus, le texte reconnu par OCR, les dossiers, les tags et les données du coffre restent dans l'espace privé de l'application. Le coffre est chiffré sur l'appareil. BB16 Studio ne reçoit ni vos documents, ni leur contenu, ni votre mot de passe, ni votre matériel de récupération.</p>
<p>La reconnaissance de texte (OCR) s'exécute sur l'appareil, avec des modèles embarqués dans l'application : aucune image et aucun texte ne sont envoyés à un serveur pour cela.</p>

<h2>Rappels locaux et données hors coffre</h2>
<p>Si vous activez les rappels, DocCipher conserve dans l'espace privé de l'application, hors du coffre chiffré, un plan limité à des jours, compteurs, heure choisie et textes génériques. Ce plan permet les rappels locaux même lorsque le coffre est verrouillé. Il ne contient ni titre de document, ni nom, ni numéro, ni catégorie. La notification utilise un titre générique sur l'écran verrouillé. Ces données ne sont pas envoyées par un service de notifications push.</p>

<h2>Ni serveur documentaire, ni synchronisation</h2>
<p>BB16 Studio n'exploite aucun serveur qui héberge, analyse, synchronise ou sauvegarde vos documents. La synchronisation WebDAV ou Nextcloud n'est pas disponible dans cette version, pas plus qu'un autre stockage en ligne. Vos documents ne quittent l'appareil que par un export que vous déclenchez vous-même.</p>

<h2>Exports et sauvegardes que vous choisissez</h2>
<p>Un document ou une sauvegarde <code>.dcvault</code> ne quitte l'application que lorsque vous déclenchez explicitement un export et choisissez sa destination avec le sélecteur ou la feuille de partage du système. Une sauvegarde <code>.dcvault</code> reste chiffrée ; un document exporté en clair ne l'est plus et relève alors de la sécurité de la destination choisie.</p>
<p>Le kit de récupération (votre phrase de récupération et son code QR) ne quitte l'application que si vous l'imprimez, l'enregistrez en PDF à l'emplacement de votre choix ou copiez la phrase. Il relève alors de l'imprimante, de la destination ou du presse-papiers que vous avez choisis.</p>
<p>La sauvegarde automatique Android et le transfert automatique vers un nouvel appareil sont désactivés.</p>
<p>Le SDK d'achats Android peut demander à Google Block Store de sauvegarder l'identifiant pseudonyme lié aux achats, afin de faciliter leur restauration. Ce canal est distinct de la sauvegarde des fichiers de l'application désactivée ci-dessus ; il ne porte pas vos documents.</p>

<h2>Déverrouillage biométrique</h2>
<p>Si vous l'activez, le déverrouillage biométrique passe par l'invite du système Android. DocCipher ne reçoit que sa réponse, identité confirmée ou non : il n'accède à aucune empreinte, à aucune image de visage ni à aucun gabarit biométrique, qui restent dans la zone sécurisée de l'appareil. La biométrie ne remplace pas votre code PIN, qui reste nécessaire.</p>

<h2>Code de panique et coffre leurre présentés dans l’offre Premium</h2>
<p>Ces deux fonctions facultatives sont prévues dans le droit Premium à vie, sans supplément. Leur implémentation locale est en validation ; leur disponibilité publique reste conditionnée aux revues de sécurité et aux essais sur appareil requis.</p>
<p>Le code de panique s'active volontairement après authentification par le mot de passe maître, avec un PIN distinct saisi deux fois, deux consentements et une confirmation de l'action irréversible. Vous choisissez certains coffres ou tous les coffres. Seule la saisie exacte du PIN de panique armé déclenche ensuite, sans nouveau dialogue, la suppression logique des fichiers, clés locales, caches et miniatures des coffres choisis. Elle ne garantit pas l'écrasement physique du stockage. Les sauvegardes exportées, copies cloud et autres sauvegardes externes ne sont pas supprimées.</p>
<p>Le coffre leurre est un coffre local séparé, avec son propre PIN, ses propres clés et son propre contenu. Quand il est ouvert, seul son contenu est affiché. Cette protection contre un regard occasionnel est documentée publiquement ; elle ne garantit ni qu'un observateur ignore son existence, ni qu'une analyse de l'appareil ne puisse la distinguer.</p>

<h2>Achats facultatifs</h2>
<p>Les échanges de DocCipher avec RevenueCat servent à afficher les offres, acheter, restaurer un achat et vérifier l'accès Premium lié à ces démarches facultatives. Vous pouvez utiliser DocCipher sans rien acheter. Le paiement est réalisé par Google Play. La vérification de l'achat et de votre accès Premium est confiée à RevenueCat, un prestataire qui agit pour le compte de BB16 Studio et sur ses instructions (sous-traitant au sens du RGPD). Une fois le SDK configuré, l'application peut lui redemander l'état de votre accès Premium lorsqu'elle revient au premier plan. Aucun document, coffre, PIN, mot de passe ou clé ne passe par ce chemin.</p>
<p>L'ouverture des offres, un achat, une restauration ou un droit Premium connu laisse aussi un repère local d'intérêt Premium. Aux démarrages suivants, ce repère peut provoquer la configuration du SDK et une nouvelle vérification de l'accès, même sans ouvrir les offres. Un repère illisible est traité comme présent pour permettre la récupération du droit. Cet amorçage peut commencer au premier déverrouillage du processus ; il ne garantit ni une requête à chaque lancement ni une réponse réseau.</p>
<p>À chacun de ces échanges, RevenueCat reçoit :</p>
<ul>
<li>un identifiant d'utilisateur aléatoire, créé par le SDK RevenueCat la première fois que l'application le contacte ;</li>
<li>des informations techniques jointes à chaque requête : la plateforme et la version d'Android, le modèle et la marque de l'appareil, la ou les langues de l'appareil, le pays de votre compte Google Play, l'identifiant de l'application, la version de l'application et celle du SDK ;</li>
<li>l'adresse IP de votre connexion, que reçoit tout serveur contacté et dont un pays approximatif peut être déduit.</li>
</ul>
<p>Lors d'un achat ou d'une restauration, RevenueCat reçoit en plus le jeton d'achat (reçu) Google Play, le produit acheté, son prix et sa devise, et les dates de la transaction. Il en déduit l'état de votre accès Premium (actif ou expiré).</p>
<p>Cet identifiant ne contient ni votre nom ni votre adresse email, mais il n'est pas anonyme : il est associé à vos achats Google Play, eux-mêmes liés à votre compte Google, et une restauration d'achat peut le relier aux identifiants de vos autres installations. C'est une donnée pseudonyme. Aucun compte n'est créé, la collecte automatique d'identifiants d'appareil (identifiant publicitaire, identifiant Android) est désactivée, et les diagnostics du SDK sont désactivés.</p>
<p>Comme pour tout achat sur le Play Store, Google Play reçoit votre compte Google, le produit et vos informations de paiement. Google traite ces données en tant que responsable distinct, selon sa propre politique de confidentialité. Dans sa console, Google Play fournit à BB16 Studio les informations de commande nécessaires à la gestion des ventes, notamment le numéro de commande, le produit, le prix et le pays d'achat. BB16 Studio ne voit jamais vos coordonnées bancaires.</p>

<h2>Finalité et base légale</h2>
<p>Les échanges avec RevenueCat servent à gérer vos achats et vos droits Premium :</p>
<ul>
<li>vérifier votre accès Premium dès que l'application contacte RevenueCat, y compris si vous n'avez rien acheté : ce traitement est nécessaire à l'exécution du contrat d'utilisation de l'application (article 6, paragraphe 1, point b, du RGPD) ;</li>
<li>traiter un achat ou une restauration : ce traitement est nécessaire à l'exécution du contrat d'achat (article 6, paragraphe 1, point b, du RGPD).</li>
</ul>
<p>Les données d'achat permettent aussi des statistiques de ventes et d'abonnements dans RevenueCat. Elles ne servent ni à la publicité, ni au profilage publicitaire, ni au suivi publicitaire. Si vous nous écrivez, votre message et votre adresse email servent à vous répondre, sur la base de notre intérêt légitime à le faire, ou de nos obligations légales lorsque vous exercez vos droits.</p>

<h2>Transfert hors de l'Union européenne</h2>
<p>RevenueCat, Inc. est établie aux États-Unis, où les données d'achat décrites ci-dessus sont traitées. Ce transfert est encadré par les clauses contractuelles types de la Commission européenne, intégrées à l'accord de traitement des données de RevenueCat. Vous pouvez en demander une copie à <a href="mailto:{email}">{email}</a>.</p>

<h2>Durée de conservation</h2>
<p>Les données d'achat sont conservées par RevenueCat tant qu'elles servent à gérer et à restaurer votre achat, et supprimées si vous le demandez (voir « Suppression et vos droits »). Si vous n'avez jamais acheté mais que l'application a contacté RevenueCat, celui-ci conserve pour le compte de BB16 Studio une fiche pseudonyme limitée à l'identifiant et aux informations techniques décrites plus haut, tant qu'elle sert à ce contact, et la supprime sur demande (voir « Suppression et vos droits »). Google Play conserve ses propres données de commande selon sa politique. Vos documents restent sur votre appareil jusqu'à leur suppression dans l'application. Un effacement par code de panique supprime logiquement les coffres choisis et leurs données locales ; les sauvegardes externes restent à leur destination jusqu'à ce que vous les y supprimiez.</p>

<h2>Ce que DocCipher ne fait pas</h2>
<ul>
<li>Aucun compte utilisateur DocCipher et aucune adresse email demandée.</li>
<li>Aucune publicité, aucun identifiant publicitaire et aucune vente de données.</li>
<li>RevenueCat traite les données d'achat décrites ci-dessus, y compris pour les statistiques de ventes. Aucun SDK de suivi de l'utilisation des documents ni de rapport de plantage n'est ajouté ; les composants de diagnostics des bibliothèques ML Kit sont retirés.</li>
<li>Aucun suivi d'une application à l'autre ni d'un site à l'autre.</li>
</ul>

<h2>Rapports de plantage d'Android</h2>
<p>Si vous avez accepté, dans les réglages de votre appareil, de partager les données d'utilisation et de diagnostic avec Google, Android peut envoyer à Google des rapports de plantage et de performance. Google Play les met à la disposition de BB16 Studio dans sa console (Android Vitals), sous forme de statistiques agrégées et de rapports techniques : modèle d'appareil, version d'Android, trace de l'erreur. Ce mécanisme appartient au système, pas à DocCipher. Ces rapports ne contiennent ni vos documents, ni votre nom, ni votre adresse email, et vous pouvez les désactiver dans les réglages de l'appareil.</p>

<h2>Avis dans Google Play</h2>
<p>DocCipher peut appeler l'API officielle Google Play In-App Review après la protection réussie d'un document ou la réussite d'une sauvegarde. La demande n'est jamais faite au démarrage, pendant un traitement, après un échec ni depuis les écrans de code de panique ou de coffre leurre. Un délai local d'au moins 90 jours sépare deux demandes. Google Play décide si l'interface s'affiche ; DocCipher ne reçoit ni la note, ni le commentaire, ni le score, et ne sait pas si la carte a été affichée. Aucun document, coffre, PIN ou texte saisi ne passe par ce canal.</p>

<h2>Permissions Android</h2>
<p>Le manifeste du build Android préparé pour Google Play déclare exactement sept entrées :</p>
<ul>
<li><code>android.permission.INTERNET</code> — les achats, et rien d'autre ;</li>
<li><code>com.android.vending.BILLING</code> — la facturation Google Play ;</li>
<li><code>android.permission.USE_BIOMETRIC</code> — afficher l'invite biométrique du système ; elle ne donne accès à aucune donnée biométrique ;</li>
<li><code>android.permission.USE_FINGERPRINT</code>, limitée à Android 9 et aux versions antérieures — le même rôle sur ces versions ;</li>
<li><code>android.permission.RECEIVE_BOOT_COMPLETED</code> — reprogrammer les rappels locaux après redémarrage ;</li>
<li><code>android.permission.POST_NOTIFICATIONS</code> — afficher les rappels locaux, avec autorisation système quand elle est requise ;</li>
<li>une permission de signature interne à l'application, qui n'ouvre aucune capacité de l'appareil.</li>
</ul>
<p>Aucune permission de caméra, de localisation, de contacts, de microphone ou de stockage étendu n'est demandée : les fichiers passent par les sélecteurs du système.</p>

<h2>Suppression et vos droits</h2>
<p>Vous pouvez supprimer vos documents dans l'application. Si vous avez volontairement armé l'option Premium de panique, son PIN distinct peut effacer logiquement les coffres locaux que vous avez sélectionnés, ou tous les coffres locaux. Cette action est irréversible dans l'application, mais ne garantit pas un effacement physique et ne supprime aucune sauvegarde externe. Vous pouvez aussi effacer toutes les données locales de DocCipher dans les réglages Android ou désinstaller l'application. Une copie exportée reste à l'emplacement choisi jusqu'à ce que vous l'y supprimiez. BB16 Studio ne peut pas extraire, déchiffrer ni restaurer votre coffre à distance.</p>
<p>Pour les données que RevenueCat traite pour le compte de BB16 Studio, vous pouvez demander l'accès, la rectification, l'effacement, la limitation ou la portabilité, et vous opposer au traitement lorsqu'il repose sur notre intérêt légitime. Écrivez à <a href="mailto:{email}">{email}</a>. Si vous avez acheté, indiquez votre numéro de commande Google Play : il commence par « GPA. » et figure dans l'email de reçu envoyé par Google Play. Si vous n'avez jamais acheté mais que l'application a contacté RevenueCat, indiquez la date approximative et le modèle de votre appareil : l'application ne vous demandant aucune identité, ces éléments et l'identifiant propre à RevenueCat suffisent à retrouver votre fiche, sans numéro de commande. Ne joignez jamais de document, de mot de passe, de clé ou de phrase de récupération. Le RGPD nous donne un mois pour vous répondre.</p>
<p>Effacer ces données n'annule pas votre achat : Google Play le conserve, et une restauration ultérieure le retrouve, en transmettant de nouveau à RevenueCat les données décrites plus haut. Un abonnement se gère et s'annule dans Google Play.</p>
<p>Si vous estimez que vos droits ne sont pas respectés, vous pouvez introduire une réclamation auprès d'une autorité de protection des données, en France la <a href="https://www.cnil.fr/" rel="noopener">CNIL</a>.</p>

<h2>Modifications</h2>
<p>Cette page sera mise à jour si les flux de données, les services tiers ou les permissions de l'application changent.</p>

<hr>

<div lang="en">
<h2 id="english">English version</h2>
<p class="lede">DocCipher keeps your documents in an encrypted vault on your device. There is no DocCipher account and no BB16 Studio document server.</p>
<p class="meta">Last updated: 3 November 2026 · <a href="#main">Lire cette page en français</a></p>

<h3>Data controller</h3>
<p>The data controller is BB16 Studio, publisher of DocCipher. For any question or request about your data, write to <a href="mailto:{email}">{email}</a>. This policy covers the Android version of DocCipher available on Google Play.</p>

<h3>Documents and local encryption</h3>
<p>Imported documents, previews, recognised text, folders, tags and vault data remain in the app's private storage. The vault is encrypted on the device. BB16 Studio receives neither your documents nor their content, your password or your recovery material.</p>
<p>Text recognition (OCR) runs on the device, using models bundled in the app: no image and no text is sent to any server for it.</p>

<h3>Local reminders and data outside the vault</h3>
<p>If you enable reminders, DocCipher keeps a limited plan in the app's private storage, outside the encrypted vault: days, counts, the selected time and generic text. This supports local reminders while the vault is locked. The plan contains no document title, name, number or category. The lock-screen notification uses a generic title. This data is not sent through a push notification service.</p>

<h3>No document server, no synchronisation</h3>
<p>BB16 Studio runs no server that hosts, analyses, synchronises or backs up your documents. WebDAV or Nextcloud synchronisation is not available in this version, and neither is any other online storage. Your documents leave the device only through an export you start yourself.</p>

<h3>Exports and backups you choose</h3>
<p>A document or <code>.dcvault</code> backup leaves the app only when you explicitly start an export and choose its destination through the system picker or share sheet. A <code>.dcvault</code> backup remains encrypted; a document exported in clear form is no longer encrypted and then depends on the security of your chosen destination.</p>
<p>The recovery kit (your recovery phrase and its QR code) leaves the app only if you print it, save it as a PDF to a location you choose, or copy the phrase. It then depends on the printer, destination or clipboard you chose.</p>
<p>Android automatic backup and automatic device-to-device transfer are disabled.</p>
<p>The Android purchase SDK may ask Google Block Store to back up the pseudonymous purchase identifier to support restoration. This is separate from the disabled backup of app files described above and carries no documents.</p>

<h3>Biometric unlock</h3>
<p>If you turn it on, biometric unlock uses the Android system prompt. DocCipher only receives its answer, identity confirmed or not: it has no access to any fingerprint, face image or biometric template, which stay in the device's secure area. Biometrics do not replace your PIN, which is still required.</p>

<h3>Panic PIN and decoy vault presented in the Premium offer</h3>
<p>These two optional features are planned as part of the lifetime Premium entitlement, at no extra charge. Their local implementation is still being validated; public availability remains subject to the required security reviews and device tests.</p>
<p>The panic PIN is enrolled voluntarily after master-password authentication, with a distinct PIN entered twice, two consent steps and confirmation of the irreversible action. You select specific vaults or all vaults. Only entering the exact armed panic PIN then triggers, without another dialog, logical deletion of the selected vaults' files, local keys, caches and thumbnails. It does not guarantee physical overwriting of storage. Exported backups, cloud copies and other external backups are not deleted.</p>
<p>The decoy vault is a separate local vault with its own PIN, keys and content. While it is open, only its content is shown. This protection from casual observation is publicly documented; it cannot guarantee that an observer is unaware of its existence or that device analysis cannot distinguish it.</p>

<h3>Optional purchases</h3>
<p>DocCipher exchanges data with RevenueCat to show offers, buy, restore a purchase and check Premium access related to these optional actions. You can use DocCipher without buying anything. The payment is carried out by Google Play. Checking the purchase and your Premium access is entrusted to RevenueCat, a provider acting on behalf of BB16 Studio and on its instructions (a processor under the GDPR). Once the SDK is configured, the app may check your Premium access again when it returns to the foreground. No document, vault, PIN, password or key travels over this path.</p>
<p>Opening offers, purchasing, restoring or a known Premium entitlement also leaves a local Premium-interest marker. At later starts, this marker may configure the SDK and trigger another access check without opening offers. An unreadable marker is treated as present to support entitlement recovery. This bootstrap may start at the first unlock in the process; it guarantees neither a request at every launch nor a network response.</p>
<p>With each of these exchanges, RevenueCat receives:</p>
<ul>
<li>a random user identifier, created by the RevenueCat SDK the first time the app contacts it;</li>
<li>technical information attached to each request: the platform and Android version, the device model and brand, the device language or languages, the country of your Google Play account, the app identifier, the app version and the SDK version;</li>
<li>the IP address of your connection, which any server contacted receives and from which an approximate country can be derived.</li>
</ul>
<p>When you buy or restore a purchase, RevenueCat also receives the Google Play purchase token (receipt), the product purchased, its price and currency, and the transaction dates. From these it determines the status of your Premium access (active or expired).</p>
<p>This identifier contains neither your name nor your email address, but it is not anonymous: it is associated with your Google Play purchases, which are linked to your Google account, and restoring a purchase can link it to the identifiers of your other installations. It is pseudonymous data. No account is created, automatic collection of device identifiers (advertising ID, Android ID) is turned off, and SDK diagnostics are turned off.</p>
<p>As with any Play Store purchase, Google Play receives your Google account, the product and your payment details. Google processes this data as a separate controller, under its own privacy policy. In its console, Google Play gives BB16 Studio the order information needed to manage sales, including the order number, product, price and country of purchase. BB16 Studio never sees your payment card details.</p>

<h3>Purpose and legal basis</h3>
<p>Exchanges with RevenueCat manage your purchases and Premium access:</p>
<ul>
<li>checking your Premium access whenever the app contacts RevenueCat, including if you have bought nothing: this processing is necessary for the performance of the contract for using the app (GDPR Article 6(1)(b));</li>
<li>handling a purchase or a restore: this processing is necessary for the performance of the purchase contract (GDPR Article 6(1)(b)).</li>
</ul>
<p>Purchase data also supports sales and subscription statistics in RevenueCat. It is not used for advertising, advertising profiling or advertising tracking. If you write to us, your message and email address are used to answer you, on the basis of our legitimate interest in doing so, or of our legal obligations when you exercise your rights.</p>

<h3>Transfer outside the European Union</h3>
<p>RevenueCat, Inc. is based in the United States, where the purchase data described above is processed. This transfer is covered by the European Commission's standard contractual clauses, included in RevenueCat's data processing agreement. You can request a copy at <a href="mailto:{email}">{email}</a>.</p>

<h3>Retention</h3>
<p>Purchase data is kept by RevenueCat for as long as it is needed to manage and restore your purchase, and deleted if you ask (see "Deletion and your rights"). If you have never bought anything but the app has contacted RevenueCat, it keeps, on behalf of BB16 Studio, a pseudonymous record limited to the identifier and the technical information described above, for as long as it serves that contact, and deletes it on request (see "Deletion and your rights"). Google Play keeps its own order data under its policy. Your documents stay on your device until you delete them in the app. A panic-PIN deletion logically deletes the selected vaults and their local data; external backups stay at their destination until you delete them there.</p>

<h3>What DocCipher does not do</h3>
<ul>
<li>No DocCipher user account and no email address requested.</li>
<li>No advertising, advertising identifier or sale of data.</li>
<li>RevenueCat processes the purchase data described above, including for sales statistics. No SDK for tracking document usage or reporting crashes is added; diagnostic components of the ML Kit libraries are removed.</li>
<li>No tracking across apps or across websites.</li>
</ul>

<h3>Android crash reports</h3>
<p>If you agreed, in your device settings, to share usage and diagnostics data with Google, Android may send crash and performance reports to Google. Google Play makes them available to BB16 Studio in its console (Android Vitals), as aggregated statistics and technical reports: device model, Android version, error trace. This mechanism belongs to the system, not to DocCipher. These reports contain none of your documents, nor your name or email address, and you can turn them off in your device settings.</p>

<h3>Reviews in Google Play</h3>
<p>DocCipher may call the official Google Play In-App Review API after a document has been protected successfully or a backup has completed successfully. It never requests a review at startup, during processing, after a failure or from the panic-PIN or decoy-vault screens. A local delay of at least 90 days separates requests. Google Play decides whether to show the interface; DocCipher receives neither the rating, the comment nor the score and cannot tell whether the review card appeared. No document, vault, PIN or user-entered text passes through this channel.</p>

<h3>Android permissions</h3>
<p>The Android build prepared for Google Play declares exactly seven manifest entries:</p>
<ul>
<li><code>android.permission.INTERNET</code> — purchases, and nothing else;</li>
<li><code>com.android.vending.BILLING</code> — Google Play billing;</li>
<li><code>android.permission.USE_BIOMETRIC</code> — showing the system biometric prompt; it gives no access to any biometric data;</li>
<li><code>android.permission.USE_FINGERPRINT</code>, limited to Android 9 and earlier — the same role on those versions;</li>
<li><code>android.permission.RECEIVE_BOOT_COMPLETED</code> — reschedule local reminders after a restart;</li>
<li><code>android.permission.POST_NOTIFICATIONS</code> — display local reminders, with system permission when required;</li>
<li>an app-internal signature permission, which grants no device capability.</li>
</ul>
<p>No camera, location, contacts, microphone or broad storage permission is requested: files use system pickers.</p>

<h3>Deletion and your rights</h3>
<p>You can delete your documents in the app. If you voluntarily armed the Premium panic option, its distinct PIN can logically delete the local vaults you selected, or all local vaults. This action is irreversible in the app, but does not guarantee physical erasure and does not delete any external backup. You can also clear all local DocCipher data in Android settings or uninstall the app. A copy you exported remains at the destination you chose until you delete it there. BB16 Studio cannot remotely extract, decrypt or restore your vault.</p>
<p>For the data that RevenueCat processes on behalf of BB16 Studio, you can request access, rectification, erasure, restriction or portability, and object to processing based on our legitimate interest. Write to <a href="mailto:{email}">{email}</a>. If you bought something, give your Google Play order number: it starts with "GPA." and appears in the receipt email sent by Google Play. If you never bought anything but the app contacted RevenueCat, give the approximate date and the model of your device: since the app asks for no identity, this and RevenueCat's own identifier are enough to find your record, with no order number needed. Never attach a document, password, key or recovery phrase. The GDPR gives us one month to reply.</p>
<p>Erasing this data does not cancel your purchase: Google Play keeps it, and a later restore finds it again, sending the data described above to RevenueCat once more. Subscriptions are managed and cancelled in Google Play.</p>
<p>If you believe your rights are not respected, you can lodge a complaint with a data protection authority; in France, the <a href="https://www.cnil.fr/" rel="noopener">CNIL</a>.</p>

<h3>Changes</h3>
<p>This page will be updated if the app's data flows, third-party services or permissions change.</p>
</div>

<div class="actions"><a class="button secondary" href="doccipher.html">Retour à DocCipher</a><a class="button" href="contact.html">Nous écrire</a></div>
</div></section>'''


def hgq_legal_page(kind: str, config: dict) -> str:
    title = {"privacy": "Confidentialité HGQ", "account-deletion": "Suppression de compte HGQ"}[kind]
    filename = f"hgq-{kind}.html"
    body = (SITE / "content" / filename).read_text(encoding="utf-8").strip()
    body = f'<section class="section"><div class="container prose hgq-policy"><!-- HGQ_CANONICAL_BEGIN -->{body}<!-- HGQ_CANONICAL_END --></div></section>'
    return document(title, title + " — Hard Gamer Quiz.", "apps.html", body, config, filename)


def pages(config: dict) -> dict[str, str]:
    email = escape(config["contact_email"])
    return {
        "index.html": document("Accueil", "BB16 Studio crée des applications sobres, locales et utiles.", "index.html", f'''<section class="hero"><div class="container hero-copy"><h1>Vos documents. Votre activité.</h1><p class="lede">Préparez vos documents avec ConvertAir, protégez-les avec DocCipher. PeakSolo complète la suite pour votre activité.</p><div class="actions"><a class="button" href="apps.html">Découvrir les apps</a><a class="button secondary" href="studio.html">Notre approche</a></div></div></section>
<section class="section alt"><div class="container"><div class="section-head"><div><p class="eyebrow">Projets en cours</p><h2>Une suite, trois usages complémentaires.</h2></div><p>Les pages produit présentent les applications et leur état de préparation.</p></div><div class="grid"><article class="card icon-card"><img class="app-icon" src="assets/apps/convertair-icon-192.webp" alt="Icône ConvertAir"><div><h3><a class="card-link" href="convertair.html">ConvertAir</a></h3><p>Scanner, convertir et signer vos documents, traités sur le téléphone.</p><p class="meta">{product_pages.availability_label(config, "convertair")}</p></div></article><article class="card icon-card"><img class="app-icon" src="assets/apps/doccipher-icon-192.webp" alt="Icône DocCipher"><div><h3><a class="card-link" href="doccipher.html">DocCipher</a></h3><p>Un coffre chiffré sur le téléphone pour vos papiers importants.</p><p class="meta">{product_pages.availability_label(config, "doccipher")}</p></div></article>{suite_pages.peaksolo_card(config)}</div></div></section>
{suite_pages.suite_intro()}
{product_pages.home_rating_section(config)}
<section class="section alt"><div class="container"><div class="section-head"><div><p class="eyebrow">Écrire à l'équipe</p><h2>Une question sur un projet ?</h2></div><p>Le support public passe par une adresse unique. N'envoyez jamais de mot de passe, clé privée ou document sensible par email.</p></div><a class="email-box" href="mailto:{email}">{email}</a></div></section>''', config, "index.html"),
        "studio.html": document("BB16 Studio", "L'approche BB16 Studio : produits locaux, privacy claire et décisions vérifiables.", "studio.html", '''<section class="section"><div class="container prose"><p class="eyebrow">L'atelier</p><h1>Le studio</h1><p class="lede">Un studio indépendant qui préfère les produits lisibles aux promesses bruyantes.</p><h2>Construire avec des limites claires</h2><p>Nous travaillons sur des applications où la confiance compte : documents personnels, données de compte, parties compétitives. Les fonctions sont décrites selon leur état réel.</p><div class="grid"><article class="card"><h3>Local d'abord</h3><p>Quand le produit le permet, les opérations sensibles restent sur l'appareil. Les connexions nécessaires sont isolées et expliquées.</p></article><article class="card"><h3>Privacy compréhensible</h3><p>Les pages de confidentialité distinguent le site, l'application et les services tiers. Aucune télémétrie marketing n'est ajoutée à ce site.</p></article><article class="card"><h3>Une mise en route progressive</h3><p>Chaque application est présentée avec son périmètre actuel et son prochain jalon.</p></article></div><div class="actions"><a class="button" href="apps.html">Voir les applications</a><a class="button secondary" href="contact.html">Nous contacter</a></div></div></section>''', config, "studio.html"),
        "apps.html": document("Applications", "Découvrez les projets applicatifs de BB16 Studio.", "apps.html", f'''<section class="section"><div class="container"><p class="eyebrow">Catalogue</p><h1>Nos applications</h1><p class="lede">Chaque fiche indique le rôle du produit et son état de préparation.</p><div class="grid app-catalogue"><article class="card"><div class="icon-card"><img class="app-icon" src="assets/apps/convertair-icon-192.webp" alt="Icône ConvertAir"><div><h2>ConvertAir</h2><p>Outils documentaires et PDF sur appareil.</p></div></div><p style="margin-top:1rem">Scanner, convertir, organiser et travailler sur des documents dans le périmètre Android V1.</p><p class="meta">{product_pages.availability_label(config, "convertair")}</p><div class="actions"><a class="button secondary" href="convertair.html">Lire la fiche</a></div></article><article class="card"><div class="icon-card"><img class="app-icon" src="assets/apps/doccipher-icon-192.webp" alt="Icône DocCipher"><div><h2>DocCipher</h2><p>Coffre documentaire local-first.</p></div></div><p style="margin-top:1rem">Chiffrer, conserver et exporter des documents selon le format et les limites du projet.</p><p class="meta">{product_pages.availability_label(config, "doccipher")}</p><div class="actions"><a class="button secondary" href="doccipher.html">Lire la fiche</a></div></article>{suite_pages.peaksolo_card(config)}</div></div></section><section class="section hgq-catalogue-feature"><div class="container hgq-catalogue-panel"><img src="assets/apps/hgq-logo-192.webp" width="192" height="212" loading="lazy" decoding="async" alt=""><div class="prose"><p class="eyebrow">Autres projets</p><h2>HGQ</h2><p>Un projet de quiz en préparation. Les fonctions et offres seront précisées à sa sortie.</p><div class="actions"><a class="button secondary" href="hgq.html">Lire la fiche</a></div></div></div></section>{suite_pages.suite_intro()}''', config, "apps.html"),
        "convertair.html": product_page("convertair", config)[1],
        "doccipher.html": product_page("doccipher", config)[1],
        "peaksolo.html": document("PeakSolo", "PeakSolo : gestion d’activité complémentaire à ConvertAir et DocCipher, disponible sur Google Play.", "apps.html", suite_pages.peaksolo_body(config), config, "peaksolo.html", scripts=("product.js",)),
        "peaksolo-privacy.html": document("Politique de confidentialité PeakSolo", "Politique de confidentialité PeakSolo", "apps.html", suite_pages.peaksolo_privacy_body(config["contact_email"]), config, "peaksolo-privacy.html"),
        "peaksolo-terms.html": document("Conditions d’utilisation de PeakSolo", "Conditions d’utilisation de PeakSolo et de l’abonnement PeakSolo Premium, par BB16 Studio.", "apps.html", f'''<section class="section"><div class="container prose"><p class="eyebrow">PeakSolo</p><h1>Conditions d’utilisation de PeakSolo</h1><p class="lede">Ces conditions s’appliquent à l’utilisation de PeakSolo, y compris pendant le programme de test (bêta) de Google Play, et à l’abonnement PeakSolo Premium.</p><h2>Participer à la bêta</h2><p>La participation est gratuite et facultative. Vous pouvez quitter le programme de test depuis Google Play. Utilisez des données fictives pour essayer les parcours et conservez vos documents professionnels dans votre système habituel.</p><h2>Utiliser PeakSolo</h2><p>PeakSolo vous aide à suivre vos clients, devis, factures, encaissements et missions. Vos saisies et les paramètres choisis déterminent les montants affichés. Vérifiez-les avant usage. La bêta couvre le suivi de trésorerie et les provisions manuelles. L’application ne dispose pas d’une transmission réglementaire des factures à une plateforme agréée.</p><h2>Version gratuite et PeakSolo Premium</h2><p>La version gratuite permet de gérer jusqu’à 5 clients et de créer jusqu’à 5 devis et 5 factures par mois civil. Les PDF générés en version gratuite portent une mention discrète « Créé avec PeakSolo ». PeakSolo Premium supprime ces limites et cette mention. Sans abonnement, ou après la fin de l’abonnement, toutes vos données restent consultables, modifiables et exportables.</p><h2>Prix, paiement et renouvellement</h2><p>PeakSolo Premium est un abonnement annuel vendu par l’intermédiaire de Google Play. Le prix est indiqué dans l’application et sur Google Play avant l’achat, dans votre devise et taxes comprises selon votre pays (49,99 € TTC par an en France au lancement). Le paiement est débité sur votre compte Google Play à la confirmation de l’achat. L’abonnement se renouvelle automatiquement chaque année, au prix alors en vigueur, sauf si vous le résiliez avant la date de renouvellement. En cas de changement de prix, Google Play vous en informe selon ses règles avant qu’il ne s’applique.</p><h2>Résilier, restaurer, rembourser</h2><p>Vous pouvez résilier à tout moment depuis Google Play, dans Paiements et abonnements puis Abonnements. La résiliation prend effet à la fin de la période déjà payée : Premium reste actif jusque-là. Pour retrouver Premium sur un autre appareil, utilisez le même compte Google Play et touchez « Restaurer les achats » dans l’application. Les demandes de remboursement suivent les <a href="https://support.google.com/googleplay/answer/2479637" rel="noopener">règles de remboursement de Google Play</a>, sans préjudice des droits que la loi de votre pays vous accorde.</p><h2>Sauvegarder et transmettre un retour</h2><p>Les données métier sont stockées sur votre appareil. Vous pouvez créer un fichier de sauvegarde chiffré à l’emplacement choisi et le restaurer avec sa phrase secrète. Conservez la sauvegarde et la phrase secrète en lieu sûr avant de désinstaller l’application ou de changer d’appareil.</p><p>Pour signaler un problème, indiquez la version, le modèle d’appareil et les étapes pour le reproduire. Retirez les coordonnées de clients et vos données financières avant d’ajouter une capture. Contactez <a href="mailto:{config["contact_email"]}">{config["contact_email"]}</a>.</p><h2>Éditeur et confidentialité</h2><p>PeakSolo est proposé par BB16 Studio. La <a href="peaksolo-privacy.html">politique de confidentialité de PeakSolo</a> décrit le fonctionnement des données, les services tiers et le canal de contact. Les coordonnées de l’éditeur sont regroupées dans les <a href="legal.html">mentions légales de BB16 Studio</a>.</p></div></section>''', config, "peaksolo-terms.html"),
        "hgq.html": product_page("hgq", config)[1],
        "hgq-privacy.html": hgq_legal_page("privacy", config),
        "hgq-account-deletion.html": hgq_legal_page("account-deletion", config),
        "support.html": document("Support", "Contacter le support public de BB16 Studio.", "support.html", f'''<section class="section"><div class="container prose"><p class="eyebrow">Aide et retours</p><h1>Support</h1><p class="lede">Une adresse publique pour les questions produit, les problèmes d'accès et les demandes liées aux données.</p><a class="email-box" href="mailto:{email}">{email}</a><h2>Pour obtenir une réponse utile</h2><ul><li>Indiquez l'application concernée : ConvertAir, DocCipher, PeakSolo ou HGQ.</li><li>Décrivez le comportement observé et l'appareil ou la version si vous les connaissez.</li><li>Ne joignez jamais de mot de passe, clé privée, phrase de récupération, fichier de coffre ou document personnel.</li></ul><div class="callout"><p>Pour une suppression HGQ, utilisez d'abord le parcours dans l'application. Si vous avez perdu l'accès, la <a href="data-deletion.html">page de suppression</a> explique les informations minimales à fournir.</p></div><h2>Retour produit</h2><p>Les idées et signalements sont lus selon les capacités de l'équipe et l'état du projet. Un message reçu ne vaut pas promesse de fonctionnalité, de délai ou de publication.</p></div></section>''', config, "support.html"),
        "contact.html": document("Contact", "Coordonnées publiques de BB16 Studio.", "contact.html", f'''<section class="section"><div class="container prose"><p class="eyebrow">Parlons du produit</p><h1>Contact</h1><p class="lede">Pour une question générale, un retour utilisateur ou un sujet de confidentialité :</p><p><a class="email-box" href="mailto:{email}">{email}</a></p><h2>Quel message envoyer ?</h2><p>Un sujet précis, le nom du produit et les étapes reproductibles nous aideront à vous répondre. Pour la sécurité, restez descriptif et ne transmettez aucune donnée secrète.</p><h2>Identité légale</h2><p>Les informations légales publiques de l'éditeur seront ajoutées après validation par le propriétaire. Cette page affiche uniquement une adresse de contact confirmée ; elle ne constitue pas une identité légale complète.</p></div></section>''', config, "contact.html"),
        "privacy.html": document("Confidentialité", "Politique de confidentialité du site statique BB16 Studio.", "privacy.html", f'''<section class="section"><div class="container prose"><p class="eyebrow">Site web</p><h1>Confidentialité</h1><p class="lede">Ce site est un site statique de présentation. Il est conçu pour fonctionner sans compte et sans outil d'analyse marketing.</p><h2>Données du site</h2><p>BB16 Studio ne place pas de cookie analytique, de pixel publicitaire ou de SDK de suivi sur cette version du site. Le choix du mode clair ou sombre est mémorisé uniquement dans le navigateur, sans transmission à BB16 Studio. Un hébergeur peut traiter les journaux techniques nécessaires à la distribution HTTPS ; ces journaux relèvent de son propre fonctionnement et de ses règles publiques.</p><p>Les pages du défi du jour utilisent un compteur anonyme, sans cookie ni identifiant : il additionne les visites, les parties commencées, les parties finies et les clics vers Google Play. Le service Abacus, qui tient ce compteur, reçoit l'adresse IP du visiteur comme tout site web ; il s'en sert pour limiter les abus et ne nous la transmet pas.</p><h2>Retours des testeurs</h2><p>Les formulaires <a href="convertair-test.html">ConvertAir</a> et <a href="doccipher-test.html">DocCipher</a> préparent un retour sur votre appareil. Les réponses ne sont pas envoyées automatiquement au studio. La mémorisation dans votre navigateur est facultative ; vous pouvez la désactiver ou réinitialiser le formulaire. Vous choisissez ensuite de télécharger le fichier ou de copier le résumé, puis de le transmettre à Lucas. Si vous le transmettez, le studio reçoit les informations que vous avez choisies pour comprendre votre retour. Utilisez un pseudo facultatif et des données fictives ; ne renseignez aucun PIN, mot de passe, secret ou document privé.</p><h2>Contact</h2><p>Si vous écrivez à <a href="mailto:{email}">{email}</a>, l'équipe reçoit les informations que vous choisissez d'inclure pour répondre à votre message. N'envoyez pas de secret ou de document sensible.</p><h2>Applications</h2><p>Cette page concerne le site BB16 Studio. Les applications ont leurs propres données, services tiers et parcours de suppression. Pour ConvertAir, consultez la <a href="convertair-privacy.html">confidentialité ConvertAir</a> ; pour DocCipher, la <a href="doccipher-privacy.html">confidentialité DocCipher</a>. Pour HGQ, la politique publiée par l'application est disponible sur <a href="hgq-privacy.html">la page de confidentialité HGQ</a>.</p><p>La <a href="data-deletion.html">page de suppression HGQ</a> du site reprend le parcours utilisateur connu et le canal de contact actuel.</p><h2>Mise à jour</h2><p>Cette page sera mise à jour lorsque l'identité légale, l'hébergement final ou les services du site changeront.</p></div></section>''', config, "privacy.html"),
        "convertair-privacy.html": document("Politique de confidentialité ConvertAir", "Politique de confidentialité de ConvertAir : documents locaux, achats et composants Google Play.", "apps.html", convertair_privacy_body(email), config, "convertair-privacy.html"),
        "doccipher-privacy.html": document("Politique de confidentialité DocCipher", "Politique de confidentialité de DocCipher : coffre chiffré local, protections d'urgence, exports choisis, achats et avis Google Play borné.", "apps.html", doccipher_privacy_body(email), config, "doccipher-privacy.html"),
        "legal.html": document("Mentions légales", "Informations légales publiques de BB16 Studio, en attente des données validées.", "legal.html", '''<section class="section"><div class="container prose"><p class="eyebrow">Informations légales</p><h1>Mentions légales</h1><p class="lede">Ce site présente les applications et les projets de BB16 Studio.</p><div class="callout legal-missing"><p>Les informations d'identification juridique et l'adresse publique de l'éditeur sont en cours de mise à jour.</p></div><h2>Éditeur</h2><p>Éditeur : BB16 Studio — identité légale à confirmer par le propriétaire.</p><p>Contact public : <a href="contact.html">bb16studio@gmail.com</a>.</p><h2>Propriété des contenus</h2><p>Les textes et visuels de ce site sont présentés sous réserve des droits de leurs titulaires. Les affiches ConvertAir et DocCipher sont les visuels fournis pour la présentation de leurs projets. Le logo BB16 Studio est fourni par le studio ; le logo HGQ provient des ressources de l'application.</p><h2>Préparation</h2><p>Les informations d'identité seront complétées lorsque le propriétaire les aura confirmées.</p></div></section>''', config, "legal.html"),
        "data-deletion.html": document("Suppression de compte", "Parcours de suppression de compte HGQ et informations à fournir au support.", "support.html", f'''<section class="section"><div class="container prose"><p class="eyebrow">HGQ · compte</p><h1>Suppression de compte</h1><p class="lede">Le parcours recommandé pour supprimer un compte Hard Gamer Quiz passe par l'application.</p><h2>Depuis l'application</h2><ol><li>Ouvrez HGQ et connectez-vous.</li><li>Ouvrez <strong>Paramètres</strong>.</li><li>Dans la section <strong>Mon compte</strong>, choisissez <strong>Supprimer mon compte</strong>.</li><li>Confirmez la suppression.</li></ol><p>Le projet décrit ce parcours comme une suppression en cascade des données de compte et de jeu. Les délais et éventuelles obligations de conservation doivent suivre la politique de l'application en vigueur.</p><h2>Si vous n'avez plus accès à l'application</h2><p>Écrivez à <a href="mailto:{email}">{email}</a> avec le nom de l'application et l'adresse email associée au compte. N'envoyez pas de mot de passe, code de connexion ou pièce d'identité par email sans demande explicite et vérifiée.</p><h2>Informations concernées</h2><p>Selon la politique HGQ publiée par l'application, le compte peut inclure une adresse email, un pseudo, des statistiques de jeu, des données sociales, des préférences, des identifiants techniques et des éléments d'économie du jeu. La politique applicative reste la référence pour les services tiers et les obligations de conservation.</p><div class="callout"><p>Cette page décrit le point d'entrée utilisateur et le canal de contact actuel. <a href="hgq-account-deletion.html">Lire la procédure détaillée de suppression HGQ</a> et <a href="hgq-privacy.html">la politique de confidentialité HGQ</a>.</p></div></div></section>''', config, "data-deletion.html"),
        "404.html": document("Page introuvable", "La page demandée n'existe pas sur le site BB16 Studio.", "", '''<section class="section"><div class="container prose"><p class="eyebrow">404</p><h1>Cette page n'existe pas.</h1><p class="lede">Le lien est peut-être ancien ou incomplet.</p><div class="actions"><a class="button" href="index.html">Retour à l'accueil</a><a class="button secondary" href="contact.html">Signaler un lien</a></div></div></section>''', config, "404.html"),
    }


def write_support_files(config: dict, base_path: str) -> None:
    site_url = config.get("site_url")
    urls = [page_url(name, site_url, base_path) for name in ["index.html", "studio.html", "apps.html", "convertair.html", "convertair-privacy.html", "doccipher.html", "doccipher-privacy.html", "peaksolo.html", "peaksolo-privacy.html", "hgq.html", "hgq-privacy.html", "hgq-account-deletion.html", "support.html", "contact.html", "privacy.html", "legal.html", "data-deletion.html"]]
    urls = [url for url in urls if url]
    urls += [url for url in [page_url(name, site_url, base_path) for name in ("presse.html", "presse-convertair.html", "presse-doccipher.html", "presse-peaksolo.html")] if url]
    if site_url:
        urls += [site_i18n.url(config, locale, filename) for locale in site_i18n.LOCALES if locale != "fr" for filename in site_i18n.PAGES if filename != "404.html"]
        import app_pages_i18n
        urls += [site_url.rstrip('/')+base_path+filename for filename in app_pages_i18n.extra_files()]
    if urls:
        body = "\n".join(f"  <url><loc>{escape(url)}</loc></url>" for url in urls)
    else:
        body = "  <!-- Configure site_url, then rebuild to emit absolute sitemap URLs. -->"
    (SITE / "sitemap.xml").write_text(f'''<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{body}\n</urlset>\n''', encoding="utf-8")
    sitemap_ref = f"{site_url.rstrip('/')}{base_path}sitemap.xml" if site_url else "sitemap.xml"
    (SITE / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {sitemap_ref}\n", encoding="utf-8")


def copy_assets(import_assets: bool = False) -> None:
    for destination, source in ASSETS.items():
        target = SITE / destination
        target.parent.mkdir(parents=True, exist_ok=True)
        if import_assets and source is not None:
            if not source.is_file():
                raise FileNotFoundError(f"Asset autorisé introuvable : {source}")
            shutil.copy2(source, target)
        elif not target.is_file():
            raise FileNotFoundError(f"Asset local absent : {target}. Utilisez --import-assets sur la machine source.")
    missing_media = [name for name in product_pages.MEDIA_FILES if not (SITE / name).is_file()]
    if missing_media:
        raise FileNotFoundError("Médias des pages produit absents : " + ", ".join(missing_media) + ". Lancez make_media.py sur la machine source.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site-url", help="URL absolue finale, sans slash terminal")
    parser.add_argument("--base-path", help="Chemin GitHub Pages, par exemple /bb16-studio/")
    parser.add_argument("--import-assets", action="store_true", help="Actualiser les assets des applications depuis les projets source voisins")
    args = parser.parse_args()
    config = read_config()
    if args.site_url is not None:
        config["site_url"] = args.site_url.rstrip("/") or None
    if args.base_path is not None:
        config["base_path"] = normalise_base(args.base_path)
    base_path = normalise_base(config.get("base_path", "/"))
    config["site_url"] = validate_site_url(config.get("site_url"))
    copy_assets(args.import_assets)
    root_config = dict(config, base_path="/")
    output = pages(config)
    output.update(site_i18n.build(pages(root_config), config))
    import app_pages_i18n
    output.update(app_pages_i18n.build(pages(root_config),config))
    for filename, content in output.items():
        target = SITE / filename
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8", newline="\n")
    write_support_files(config, base_path)
    print(f"SITE_BUILT={SITE}")
    print(f"SITE_BASE_PATH={base_path}")
    print(f"SITE_URL={config.get('site_url') or 'UNCONFIGURED'}")
    print(f"SITE_PAGES={len(output)}")
    print(f"SITE_LOCALES={len(site_i18n.LOCALES)}")
    print(f"SITE_ASSETS={len(ASSETS)}")
    print(f"SITE_MEDIA={len(product_pages.MEDIA_FILES)}")


if __name__ == "__main__":
    main()
