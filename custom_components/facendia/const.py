"""Konstanten der Facendia-Integration (ohne Home-Assistant-Importe)."""

from __future__ import annotations

DOMAIN = "facendia"

CONF_URL = "url"
CONF_TOKEN = "token"

DEFAULT_URL = "http://127.0.0.1:8099"
SCAN_INTERVAL_SECONDS = 30
REQUEST_TIMEOUT_SECONDS = 15

# Pfad der Weiterleitung in Home Assistant und Ziel im Dienst.
PROXY_URL = "/api/facendia/{path:.*}"
PROXY_NAME = "api:facendia"
SERVICE_API_PREFIX = "/api/v1"
SERVICE_NAME = "facendia"

# Anmeldename des angemeldeten Home-Assistant-Benutzers beim Weiterleiten (seit 0.2.0 der Integration).
# Der Dienst ordnet ihn einer Person zu, wenn er Gesundheitsdaten nach Person trennt
# (dienst/facendia_dienst/app.py, HEADER_HA_USER).
HEADER_HA_USER = "X-Facendia-Ha-User"
# Anbieter der Home-Assistant-Anmeldung mit Benutzername und Passwort.
HA_AUTH_PROVIDER = "homeassistant"

# Größte weitergeleitete Anfrage (wie die Vorgabe des Dienstes).
MAX_PROXY_BODY = 4 * 1024 * 1024

# Feldnamen der Komfort-Endpunkte des Dienstes (siehe dienst/facendia_dienst/schema.py).
ITEM_ID = "id"
ITEM_NAME = "name"
ITEM_NOTE = "note"
ITEM_QUANTITY = "quantity"
ITEM_CHECKED = "checked"
LIST_ID = "id"
LIST_NAME = "name"

# Mahlzeiten des Essensplans in Reihenfolge.
SLOT_NAMES = {"FRUEH": "Früh", "MITTAG": "Mittag", "ABEND": "Abend", "SNACK": "Snack"}
# So viele Tage liefert der Dienst je Abfrage des Essensplans höchstens.
MAX_PLAN_DAYS = 31
