"""Richtet ein frisches Home Assistant ein (nur Test!), bindet Facendia ein und macht Bilder. Aufruf in demo.yaml."""
import json, sys, time, traceback, urllib.parse, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

H = "http://127.0.0.1:8123"
Z = Path(sys.argv[1]); Z.mkdir(exist_ok=True)
TOKEN = "demo-token-nur-fuer-tests-0123456789abcdef"


def ruf(pfad, daten=None, token=None, form=False, methode=None):
    k = {"Content-Type": "application/x-www-form-urlencoded" if form else "application/json"}
    if token: k["Authorization"] = "Bearer " + token
    roh = None if daten is None else (urllib.parse.urlencode(daten) if form else json.dumps(daten)).encode()
    with urllib.request.urlopen(urllib.request.Request(H + pfad, data=roh, headers=k, method=methode), timeout=60) as a:
        t = a.read()
    return json.loads(t) if t else None


code = ruf("/api/onboarding/users", {"client_id": H + "/", "name": "Demo", "username": "demo", "password": "demo-demo-demo", "language": "de"})["auth_code"]
tok = ruf("/auth/token", {"client_id": H + "/", "grant_type": "authorization_code", "code": code}, form=True)
A = tok["access_token"]
for s, d in (("core_config", {}), ("analytics", {}), ("integration", {"client_id": H + "/", "redirect_uri": H + "/"})):
    try: ruf("/api/onboarding/" + s, d, A)
    except Exception as e: print("onboarding", s, e)
tok.update(hassUrl=H, clientId=H + "/", expires=int(time.time() * 1000) + 1700_000)

with sync_playwright() as p:
    b = p.chromium.launch()
    def fenster(w, h):
        c = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, locale="de-DE", timezone_id="Europe/Berlin", color_scheme="light")
        c.add_init_script(f"localStorage.setItem('hassTokens', {json.dumps(json.dumps(tok))}); localStorage.setItem('selectedLanguage', '\"de\"');")
        return c.new_page()
    s = fenster(1100, 760)
    def bild(n): s.wait_for_timeout(1500); s.screenshot(path=str(Z / f"{n}.png")); print("Bild", n)
    try:
        s.goto(H + "/config/integrations/dashboard?domain=facendia"); s.wait_for_timeout(8000); bild("0-integrationen")
        s.goto(H + "/_my_redirect/config_flow_start?domain=facendia"); s.wait_for_timeout(5000); bild("1-start")
        for name in ("OK", "Ok", "Ja"):
            k = s.get_by_role("button", name=name, exact=True)
            if k.count(): k.first.click(); break
        s.wait_for_timeout(4000)
        felder = s.locator("input:visible"); print("Felder", felder.count())
        s.locator("input[type=password]:visible").last.fill(TOKEN); bild("2-einrichten")
        for name in ("OK", "Absenden", "Submit"):
            k = s.get_by_role("button", name=name, exact=True)
            if k.count(): k.first.click(); break
        s.wait_for_timeout(5000); bild("3-fertig")
    except Exception: traceback.print_exc(); bild("x-fehler")
    # Fehlt der Eintrag noch, über die Schnittstelle anlegen.
    if not any(e["domain"] == "facendia" for e in ruf("/api/config/config_entries/entry", None, A)):
        f = ruf("/api/config/config_entries/flow", {"handler": "facendia"}, A)
        print("Formular verfehlt, über API:", ruf("/api/config/config_entries/flow/" + f["flow_id"], {"url": "http://127.0.0.1:8099", "token": TOKEN}, A).get("type"))
    time.sleep(8)
    zust = {x["entity_id"]: x["state"] for x in ruf("/api/states", None, A) if x["entity_id"].startswith(("todo.", "calendar."))}
    print(zust); (Z / "zustaende.json").write_text(json.dumps(zust, indent=1))
    listen = [e for e in zust if e.startswith("todo.") and "drogerie" not in e and "baumarkt" not in e and "aufgaben" not in e and "shopping" not in e]
    karten = [{"type": "todo-list", "entity": listen[0], "title": "Einkaufsliste", "hide_completed": True},
              {"type": "todo-list", "entity": "todo.facendia_aufgaben", "title": "Aufgaben", "hide_completed": True},
              {"type": "calendar", "title": "Essensplan", "initial_view": "listWeek", "entities": ["calendar.facendia_essensplan"]}]
    s.goto(H + "/"); s.wait_for_timeout(6000)
    s.evaluate("c => document.querySelector('home-assistant').hass.callWS({type:'lovelace/dashboards/create',url_path:'mein-haushalt',title:'Haushalt',mode:'storage',show_in_sidebar:true,require_admin:false,icon:'mdi:home'}).then(()=>document.querySelector('home-assistant').hass.callWS({type:'lovelace/config/save',url_path:'mein-haushalt',config:c}))",
               {"views": [{"title": "Haushalt", "type": "masonry", "cards": karten}]})
    s.set_viewport_size({"width": 1500, "height": 800}); s.goto(H + "/mein-haushalt/0"); s.wait_for_timeout(6000); bild("4-dashboard"); s.set_viewport_size({"width": 1100, "height": 760})
    s.goto(H + "/config/integrations/integration/facendia"); s.wait_for_timeout(5000); bild("5-integration")
    s.goto(H + "/todo?entity_id=" + listen[0]); s.wait_for_timeout(5000); bild("6-todo")
    s.goto(H + "/calendar"); s.wait_for_timeout(5000); bild("7-kalender")
    # Rauchtest: Artikel in HA anlegen, muss im Dienst ankommen.
    ruf("/api/services/todo/add_item", {"entity_id": listen[0], "item": "Testartikel"}, A)
    q = urllib.request.Request("http://127.0.0.1:8099/api/v1/lists/l1/items", headers={"Authorization": "Bearer " + TOKEN})
    assert any(x["name"] == "Testartikel" for x in json.load(urllib.request.urlopen(q))["items"]); print("Rauchtest Listen bestanden")
    # Rauchtest: KI-Zugriff über den MCP-Server von Home Assistant, vor und nach der Freigabe.
    f = ruf("/api/config/config_entries/flow", {"handler": "mcp_server"}, A)
    # Ältere Versionen: Auswahl beim Einrichten und /api/mcp. Neuere: eigene Adresse je Schnittstelle.
    alt = any(x["name"] == "llm_hass_api" for x in f.get("data_schema") or [])
    adresse = "/api/mcp" if alt else "/api/mcp/facendia"
    print("MCP-Server:", adresse, ruf("/api/config/config_entries/flow/" + f["flow_id"], {"llm_hass_api": ["facendia"]} if alt else {}, A).get("type"))
    time.sleep(3)

    def mcp(methode, werte=None):
        k = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream", "Authorization": "Bearer " + A}
        roh = json.dumps({"jsonrpc": "2.0", "id": 1, "method": methode, "params": werte or {}}).encode()
        with urllib.request.urlopen(urllib.request.Request(H + adresse, data=roh, headers=k), timeout=60) as a:
            return json.loads(a.read())["result"]

    def lesen(art):
        heute = time.strftime("%Y-%m-%d")
        return json.dumps(mcp("tools/call", {"name": "facendia_lesen", "arguments": {"datenart": art, "von": heute, "bis": heute}}), ensure_ascii=False)

    assert mcp("tools/list")["tools"] == []
    urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:18100/ui/api/ki/access", method="PUT", data=json.dumps({"kinds": ["plan", "einkaeufe"]}).encode(),
                           headers={"Content-Type": "application/json", "X-Remote-User-Name": "demo", "Sec-Fetch-Site": "same-origin"}))
    assert [w["name"] for w in mcp("tools/list")["tools"]] == ["facendia_lesen"]
    assert "Rote-Linsen-Suppe" in lesen("plan") and "Bananen (6)" in lesen("einkaeufe")
    try: gesperrt = lesen("labor")
    except Exception as e: gesperrt = str(e)
    print("gesperrt:", gesperrt[:300]); assert "LDL" not in gesperrt and "## Laborwerte" not in gesperrt
    print("Rauchtest bestanden")
