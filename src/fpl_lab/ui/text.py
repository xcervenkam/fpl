"""User-facing text for the first Czech/English interface."""

TEXT = {
    "cs": {
        "subtitle": "Přehled hráčů a zápasů z uloženého snapshotu FPL.",
        "not_live": (
            "Data pocházejí z lokálního snapshotu a na této stránce se automaticky neobnovují. "
            "Predikce zatím nejsou k dispozici."
        ),
        "missing": (
            "Zatím není k dispozici žádný uložený snapshot. Postup jeho načtení najdeš v README."
        ),
        "invalid": (
            "Poslední uložený snapshot se nepodařilo ověřit. Zkontroluj jeho soubory "
            "nebo vytvoř nový podle README."
        ),
        "future": "Čas snapshotu je v budoucnosti. Zkontroluj systémový čas počítače.",
        "stale": (
            "Pozor: nejstarší zdroj v tomto snapshotu je starší než 24 hodin. "
            "Ceny a další údaje mohou být zastaralé."
        ),
        "season": "Sezóna",
        "season_note": "Označení sezóny zadal uživatel a není automaticky ověřené vůči FPL.",
        "players_count": "Hráči",
        "teams_count": "Týmy",
        "fixtures_count": "Zápasy",
        "data_times": "Čas zdrojů (UTC)",
        "bootstrap_time": "Hráči a kola",
        "fixtures_time": "Zápasy",
        "source": "Zdroj: veřejné FPL API",
        "players_tab": "Hráči",
        "fixtures_tab": "Zápasy",
        "quality_tab": "Kvalita dat",
        "players_note": (
            "xG a xA jsou dosavadní pozorované součty v sezóně, nikoli předpovědi. "
            "Cena je nabídková cena při stažení."
        ),
        "search": "Hledat hráče",
        "team_filter": "Tým",
        "all_teams": "Všechny týmy",
        "position_filter": "Pozice",
        "all_positions": "Všechny pozice",
        "event_filter": "Kolo",
        "all_events": "Všechna kola",
        "unassigned": "Nepřiřazeno",
        "shown": "Zobrazeno záznamů",
        "no_results": "Tomuto filtru neodpovídají žádné záznamy.",
        "player": "Hráč",
        "club": "Klub",
        "position": "Pozice",
        "price": "Cena (£m)",
        "status": "Stav",
        "availability": "Dostupnost (%)",
        "gameweek": "Kolo",
        "home": "Domácí",
        "away": "Hosté",
        "kickoff": "Výkop (UTC)",
        "score": "Skóre",
        "fixture_status": "Stav zápasu",
        "checked": "Zkontrolováno FPL",
        "awaiting_review": "Po zápase, čeká na kontrolu",
        "provisional": "Předběžně ukončený",
        "not_finished": "Neukončený",
        "unknown_time": "Neznámý",
        "fixtures_note": (
            "Stavy vycházejí z uložených příznaků FPL. Nezařazený zápas není automaticky "
            "blank gameweek a skóre může být předběžné."
        ),
        "quality_note": (
            "Snapshot prošel kontrolou struktury, identifikátorů a vazeb. "
            "Chybějící údaje nejsou doplněny nulou."
        ),
        "missing_availability": "Neznámá dostupnost",
        "missing_xg": "Chybějící xG",
        "missing_xa": "Chybějící xA",
        "unassigned_fixtures": "Zápasy bez kola",
        "unknown_kickoffs": "Neznámý výkop",
        "awaiting_review_count": "Zápasy čekající na kontrolu kola",
        "quality_explain": (
            "Neznámá dostupnost není totéž co zranění ani 0 %. "
            "Prázdné skóre budoucího zápasu je očekávané."
        ),
        "available": "Dostupný",
        "doubtful": "Nejistý start",
        "injured": "Zranění",
        "suspended": "Suspendován",
        "unavailable": "Nedostupný",
        "not_available": "Není k dispozici",
        "unknown": "Neznámý",
        "GKP": "Brankář",
        "DEF": "Obránce",
        "MID": "Záložník",
        "FWD": "Útočník",
    },
    "en": {
        "subtitle": "Players and fixtures from a saved FPL snapshot.",
        "not_live": (
            "Data comes from a local snapshot and is not refreshed automatically on this page. "
            "Predictions are not available yet."
        ),
        "missing": "No saved snapshot is available yet. See the README for how to fetch one.",
        "invalid": (
            "The latest saved snapshot could not be verified. Check its files "
            "or create a new one using the README."
        ),
        "future": "The snapshot timestamp is in the future. Check the computer's system clock.",
        "stale": (
            "Warning: the oldest source in this snapshot is more than 24 hours old. "
            "Prices and other values may be stale."
        ),
        "season": "Season",
        "season_note": (
            "The season label is supplied by the user "
            "and is not automatically verified against FPL."
        ),
        "players_count": "Players",
        "teams_count": "Teams",
        "fixtures_count": "Fixtures",
        "data_times": "Source timestamps (UTC)",
        "bootstrap_time": "Players and gameweeks",
        "fixtures_time": "Fixtures",
        "source": "Source: public FPL API",
        "players_tab": "Players",
        "fixtures_tab": "Fixtures",
        "quality_tab": "Data quality",
        "players_note": (
            "xG and xA are observed season totals, not forecasts. "
            "Price is the list price at the time of retrieval."
        ),
        "search": "Search players",
        "team_filter": "Team",
        "all_teams": "All teams",
        "position_filter": "Position",
        "all_positions": "All positions",
        "event_filter": "Gameweek",
        "all_events": "All gameweeks",
        "unassigned": "Unassigned",
        "shown": "Rows shown",
        "no_results": "No records match these filters.",
        "player": "Player",
        "club": "Club",
        "position": "Position",
        "price": "Price (£m)",
        "status": "Status",
        "availability": "Availability (%)",
        "gameweek": "Gameweek",
        "home": "Home",
        "away": "Away",
        "kickoff": "Kick-off (UTC)",
        "score": "Score",
        "fixture_status": "Fixture status",
        "checked": "Checked by FPL",
        "awaiting_review": "Finished, awaiting gameweek review",
        "provisional": "Provisionally finished",
        "not_finished": "Not finished",
        "unknown_time": "Unknown",
        "fixtures_note": (
            "States use the saved FPL flags. An unassigned fixture is not automatically "
            "a blank gameweek, and a score may be provisional."
        ),
        "quality_note": (
            "The snapshot passed structural, identifier and reference checks. "
            "Missing values have not been filled with zero."
        ),
        "missing_availability": "Unknown availability",
        "missing_xg": "Missing xG",
        "missing_xa": "Missing xA",
        "unassigned_fixtures": "Fixtures without a gameweek",
        "unknown_kickoffs": "Unknown kick-offs",
        "awaiting_review_count": "Fixtures awaiting gameweek review",
        "quality_explain": (
            "Unknown availability does not mean injured or 0%. "
            "An empty score for a future fixture is expected."
        ),
        "available": "Available",
        "doubtful": "Doubtful",
        "injured": "Injured",
        "suspended": "Suspended",
        "unavailable": "Unavailable",
        "not_available": "Not available",
        "unknown": "Unknown",
        "GKP": "Goalkeeper",
        "DEF": "Defender",
        "MID": "Midfielder",
        "FWD": "Forward",
    },
}
