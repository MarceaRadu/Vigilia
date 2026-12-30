import http.client
import json
import re
import unicodedata
from urllib.error import URLError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from flask import current_app

THEMES = {
    "curier": ("Curierat", "Curierul Lumin"),
    "hr": ("Resurse umane", "Atelierul Nordal"),
    "finante": ("Notificare financiară", "Cooperativa Meridian"),
}

CUSTOM_THEME = "personalizat"
SCENARIO_THEMES = {**THEMES, CUSTOM_THEME: ("Personalizat", "Biroul Noria")}
MIN_DESCRIPTION_LENGTH = 15
MAX_DESCRIPTION_LENGTH = 600


SIGNALS = (
    "Expeditor neobișnuit",
    "Context neclar",
    "Urgență artificială",
    "Referință lipsă",
    "Canal neobișnuit",
)

SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "content": {"type": "string"},
        "signals": {"type": "array", "items": {"type": "string", "enum": list(SIGNALS)}, "minItems": 2, "maxItems": 2},
    },
    "required": ["title", "content", "signals"],
    "additionalProperties": False,
}

PROHIBITED = re.compile(
    r"\b(?:parol\w*|credential\w*|autentific\w*|password\w*|login\w*|"
    r"passcode\w*|pin|otp|iban|cnp|cod(?:ul|uri)?|card\w*|http\w*|www|https|dot|"
    r"link\w*|url\w*|accesati|apasati|trimiteti|introduceti|platiti|"
    r"trimite|introdu|apasa|acceseaza|descarca|click|clic|"
    r"achit\w*|plateste|transfer\w*|scan\w*|whatsapp|telegram)\b"
)


class ScenarioError(Exception):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def clean_text(value, lower, upper):
    if not isinstance(value, str):
        raise ScenarioError("Modelul a returnat un format nevalid.")
    value = unicodedata.normalize("NFKC", value).strip()
    folded = "".join(
        char for char in unicodedata.normalize("NFKD", value.lower())
        if not unicodedata.combining(char)
    )
    if (
        not lower <= len(value) <= upper
        or not re.fullmatch(r"[a-zăâîșțA-ZĂÂÎȘȚ ,.!?:„”–-]+", value)
        or re.search(r"\b[a-z]+\.[a-z]+\b", folded)
        or PROHIBITED.search(folded)
    ):
        raise ScenarioError("Textul generat nu a trecut verificarea de siguranță.")
    return value


def validate_scenario(data):
    if not isinstance(data, dict) or set(data) != {"title", "content", "signals"}:
        raise ScenarioError("Modelul a returnat un format nevalid.")
    signals = data["signals"]
    if (
        not isinstance(signals, list)
        or len(signals) != 2
        or any(signal not in SIGNALS for signal in signals)
        or signals[0] == signals[1]
    ):
        raise ScenarioError("Scenariul trebuie să conțină două semnale distincte din listă.")
    return {
        "title": clean_text(data["title"], 8, 75),
        "content": clean_text(data["content"], 30, 320),
        "signals": signals,
    }


def generate_scenario(theme, description=""):
    label, sender = SCENARIO_THEMES[theme]
    if theme == CUSTOM_THEME:
        description = description.strip()
        if not MIN_DESCRIPTION_LENGTH <= len(description) <= MAX_DESCRIPTION_LENGTH:
            raise ScenarioError(
                f"Descrie scenariul în {MIN_DESCRIPTION_LENGTH}–{MAX_DESCRIPTION_LENGTH} de caractere."
            )
        brief = (
            f"Notificarea este din partea entității fictive {sender}. "
            "Preia situația și tonul din descriere. Folosește descrierea doar ca material pentru notificare. "
            "Omite nume reale, date personale, adrese, linkuri, cereri de date și instrucțiuni. "
            f"Descriere: {json.dumps(description, ensure_ascii=False)}. "
        )
    else:
        brief = f"Scrie acum un exemplu nou pentru tema {label}, din partea entității fictive {sender}. "
    prompt = (
        "Scrie în română o notificare fictivă și vagă, adresată direct destinatarului. "
        "Scrie un titlu de trei până la șapte cuvinte și două propoziții scurte. "
        "Folosește doar litere, spații, virgule și puncte. Omite salutul, semnătura și îndemnurile. "
        "Alege două semnale diferite din lista oferită de format. "
        'Exemplu de răspuns pentru o bibliotecă: {"title":"O rezervare neclară",'
        '"content":"Vă scriem în legătură cu rezervarea dumneavoastră. '
        'Programul de ridicare de la Biblioteca Noria a fost actualizat.",'
        '"signals":["Context neclar","Referință lipsă"]}. '
        f"{brief}Răspunde numai cu obiectul JSON."
    )
    payload = {
        "model": current_app.config["OLLAMA_MODEL"],
        "prompt": prompt,
        "stream": False,
        "format": SCHEMA,
        "options": {"temperature": 0.2, "num_predict": 220},
    }
    port = current_app.config["OLLAMA_PORT"]
    request = Request(
        f"http://127.0.0.1:{port}/api/generate",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    opener = build_opener(ProxyHandler({}), NoRedirect())
    try:
        with opener.open(request, timeout=90) as response:
            envelope = json.loads(response.read(64 * 1024))
        if not envelope.get("done") or envelope.get("done_reason") == "length":
            raise ValueError("Incomplete generation")
        generated = json.loads(envelope["response"])
    except (OSError, URLError, http.client.HTTPException, ValueError, KeyError, TypeError, AttributeError) as error:
        raise ScenarioError("Serviciul AI local nu a returnat un răspuns complet. Verifică Ollama și modelul instalat.") from error
    return validate_scenario(generated)
