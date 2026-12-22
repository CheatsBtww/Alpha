import re
import unicodedata


def normalize(s):
    s = unicodedata.normalize("NFD", s.replace("’", "'"))
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(
        r"^(?:(?:est-ce que |est ce que )?(?:tu peux|vous pouvez|peux[- ]tu|pourrais[- ]tu|pouvez[- ]vous|s'il te plait|s'il vous plait)[, ]+)+",
        "",
        s,
    )
    s = re.sub(r"[, ]+s'il (te|vous) plait$", "", s)
    s = re.sub(r"^ouvrez ", "ouvre ", s)
    s = re.sub(r"^fermez ", "ferme ", s)
    s = re.sub(r"^mais la (qualite|video) ", r"mets la \1 ", s)
    s = re.sub(r"^mettre ", "mets ", s)
    aliases = {
        "ouvre chrome": "open chrome",
        "ouvre google chrome": "open chrome",
        "ouvre youtube": "open youtube",
        "ferme chrome": "close chrome",
        "ferme le navigateur": "close chrome",
        "ouvre la calculatrice": "open calculator",
        "ouvre calculatrice": "open calculator",
        "ouvre finder": "open finder",
        "ouvre le finder": "open finder",
        "ouvre textedit": "open textedit",
        "ouvre les reglages": "open system settings",
        "ouvre les reglages systeme": "open system settings",
        "ouvre le bloc-notes": "open notepad",
        "ouvre les parametres": "open settings",
        "ouvre l'explorateur de fichiers": "open file explorer",
        "coupe le son": "toggle mute",
        "remets le son": "toggle mute",
        "mets en pause": "pause",
        "reprends": "resume",
        "arrete de parler": "stop speaking",
        "change de musique": "change it",
        "change de chanson": "change it",
        "une autre musique": "play another song",
        "suivant": "next track",
        "suivante": "next track",
        "precedent": "previous track",
        "precedente": "previous track",
    }
    if s in aliases:
        return aliases[s]
    if re.fullmatch(
        r"(baisse|diminue|reduis|monte|augmente) (?:un peu )?(?:le )?(?:volume|son)(?: un peu)?",
        s,
    ):
        return "volume up" if s.startswith(("monte", "augmente")) else "volume down"
    if re.fullmatch(
        r"(?:mets?|mettez) (?:la )?(?:video|musique|chanson) (?:en |sur )?pause", s
    ):
        return "pause"
    if re.fullmatch(
        r"(?:reprends|relance|continue|remets) (?:la )?(?:video|musique|lecture)", s
    ):
        return "resume"
    if re.fullmatch(r"(?:chanson|musique|piste|video) (?:suivante|precedente)", s):
        return "next track" if s.endswith("suivante") else "previous track"
    m = re.fullmatch(
        r"(?:(?:mets?|passe|regle|change|baisse|monte|augmente|reduis|diminue) )?(?:la )?(?:qualite|resolution|video)(?: de la video)? (?:a |en |sur )?(144|240|360|480|720|1080|1440|2160|4320)(?: *p)?",
        s,
    )
    if m:
        return "quality " + m[1]
    if re.match(r"^(?:regarde|verifie|analyse) (?:mon |l')ecran\b", s):
        return "look at my screen"
    m = re.fullmatch(
        r"(?:mets?|joue|lance)(?:[- ]moi)? (?:du |de la |des |un peu de )?(.+?)(?: sur youtube)?",
        s,
    )
    if m:
        query = m[1]
        if query in ("une autre musique", "une autre chanson", "autre chose"):
            return "play another song"
        if query in ("youtube", "chrome"):
            return "open " + query
        if query in ("pause", "en pause"):
            return "pause"
        return "play " + query
    return None
