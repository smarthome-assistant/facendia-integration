# Facendia for Home Assistant

Brings your [Facendia](https://github.com/smarthome-assistant/facendia-addon) shopping lists, to-dos and meal plan into
Home Assistant. Local polling only, no cloud.

[Deutsch](#deutsch) · [Help with screenshots (German)](https://reza-tain-smart-solutions.de/facendia/hilfe/home-assistant-integration/)

![Shopping list, tasks and meal plan on a Home Assistant dashboard](images/dashboard.png)

## What you get

| Entity | Content |
|---|---|
| `todo.facendia_<list name>` | One to-do list per Facendia shopping list: add, check off, rename and delete items. The quantity is the first line of the description, e.g. `Menge: 2 l`. |
| `todo.facendia_aufgaben` | Your tasks with due date and note. Checking off a repeating task creates the next one. |
| `calendar.facendia_essensplan` | The meal plan as all-day events (read-only). |

Optionally, an AI assistant you have set up in Home Assistant can read your Facendia records: select **Facendia** under
*Control Home Assistant* in the settings of that assistant. Off by default; every user releases each kind of data in the
add-on (⋮ → KI-Zugriff). The integration itself never calls an AI. Requires add-on 0.12.3 or later.
[How to set it up (German)](https://reza-tain-smart-solutions.de/facendia/hilfe/ki-zugriff/)

This makes the lists available on dashboards, in automations and for voice commands. Health data is never exposed as
entities.

## Requirements

- The [Facendia add-on](https://github.com/smarthome-assistant/facendia-addon), version 0.11.0 or later. Its user
  interface is currently available in German only.
- A token set in the add-on options (at least 32 random characters).

## Installation

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=smarthome-assistant&repository=facendia-integration&category=integration)

1. Use the button above, or add `https://github.com/smarthome-assistant/facendia-integration` as a custom repository of
   type *Integration* in HACS, and download **Facendia**.
   Manual alternative: copy `custom_components/facendia` to `/config/custom_components/facendia`.
2. Restart Home Assistant.
3. **Settings → Devices & services → Add integration → Facendia**.
4. Service URL: `http://127.0.0.1:8099` if the add-on runs on the same device. Token: the one from the add-on options.

Changes made in Facendia show up in Home Assistant within 30 seconds.

## Removal

Delete the entry under **Settings → Devices & services → Facendia**, then remove the integration in HACS. Your data
stays in the add-on.

## Deutsch

Die Integration zeigt deine Facendia-Einkaufslisten und Aufgaben als To-do-Listen und den Essensplan als Kalender in
Home Assistant. Damit lassen sie sich auf Dashboards, in Automationen und per Sprache nutzen. Gesundheitsdaten gibt sie
nie als Entitäten weiter.

Auf Wunsch kann ein KI-Assistent, den du in Home Assistant eingerichtet hast, deine Aufzeichnungen lesen: in dessen
Einstellungen bei *Home Assistant steuern* **Facendia** auswählen. Ab Werk aus; jeder Benutzer gibt jede Datenart im Add-on
frei (⋮ → KI-Zugriff, Add-on ab 0.12.3). Die Integration ruft selbst keine KI auf.
[Anleitung mit Bildern](https://reza-tain-smart-solutions.de/facendia/hilfe/ki-zugriff/)

1. [Facendia-Add-on](https://github.com/smarthome-assistant/facendia-addon) installieren und in dessen Konfiguration
   einen **Token** eintragen (mindestens 32 zufällige Zeichen), Add-on neu starten.
2. Diese Integration über den Knopf oben installieren und Home Assistant neu starten.
3. **Einstellungen → Geräte & Dienste → Integration hinzufügen → Facendia**. Adresse `http://127.0.0.1:8099`, Token wie
   im Add-on.

Ausführlich mit Bildern: [Hilfe zur Integration](https://reza-tain-smart-solutions.de/facendia/hilfe/home-assistant-integration/)

## License

[MIT](LICENSE). Provider: Markus Reza Tain - Smart Solutions ·
[Legal notice](https://reza-tain-smart-solutions.de/impressum/)
