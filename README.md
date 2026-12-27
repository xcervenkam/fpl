# FPL Analytics Lab

Vývoj vlastní statisticky podložené webové aplikace pro Fantasy Premier League. Toto je **startovní repozitář, nikoli hotová aplikace**. Obsahuje zadání, projektové skilly, minimální Python/Streamlit skeleton a první testy; live data a predikční modely zatím nejsou implementovány.

## Jak začít na Windows

Otevři přímo kořen projektu v Codexu nebo Antigravity. Projekt používá Python 3.14 a izolované prostředí `.venv`; na tomto počítači je Python 3.14.11 nainstalovaný také lokálně v ignorované složce `.python`. Tyto složky se nesdílejí přes Git.

Příkazy z kořene projektu v PowerShellu s lokální instalací Pythonu:

```powershell
.\.python\python.exe -m venv .venv
.\.venv\Scripts\python.exe -m pip install uv==0.14.0
.\.venv\Scripts\uv.exe sync --locked --extra dev --inexact --python .\.venv\Scripts\python.exe
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Na jiném počítači použij místo prvního příkazu `py -3.14 -m venv .venv` s vlastním Pythonem 3.14. `pyproject.toml` popisuje přímé závislosti; `uv.lock` zaznamenává jejich konkrétní verze a kontrolní součty i pro Linux CI. Po úpravě závislostí spusť `uv lock`, ověř instalaci a testy a změny obou souborů ulož společně. `requirements.txt` je dosud pouze návrh pro budoucí deployment; jeho použití a návaznost na lock je třeba ověřit před nasazením. Aplikace se zatím nepřipojuje k FPL účtu.

## Co bude aplikace obsahovat

- Player Analytics — živé statistiky, ceny, xG/xA, DEFCON, xPts a porovnávání hráčů.
- Fixture Analytics — Poissonovy modely skóre, síly týmů a čistá konta.
- **Squad Builder** — vlastní sestavy, aktuální ceny, rozpočet, start GW a vlastní počet budoucích gameweeků, srovnání alternativ, Free Hit, Wildcard.
- My Team — volitelný, pouze čtecí import skutečného týmu.
- Squad Optimizer — automatické návrhy optimální sestavy a přestupů s pravidly FPL.
- Model Lab — reprodukovatelná validace a diagnostika modelů.

## Navigace

- `AGENTS.md`: hlavní instrukce pro oba asistenty.
- `PROJECT_BRIEF.md`: původní zadání rozšířené o Squad Builder, data, modely a akceptační kritéria.
- `docs/PROJECT_STATE.md`: průběžný stav vývoje a další krok.
- `docs/SKILLS.md`: přehled projektových skillů.
- `docs/features/squad_builder.md`: detailní specifikace ručního plánovače sestav.
- `docs/data_sources.md`, `docs/models/`, `docs/decisions/`: technická a modelová dokumentace.
- `src/fpl_lab/`, `tests/`: aplikace a testy.
- `.github/workflows/ci.yml`: návrh CI workflow; spustí se až na GitHubu, pokud ho schválíš a pushneš.

## Git a výměna asistentů

Používej **jeden stejný lokální adresář** v Codexu i Antigravity. Lokální větev `main` navazuje na existující úvodní commit vzdáleného repozitáře; první projektový push vyžaduje souhlas. Nepřepisuj neuložené změny druhého asistenta; před změnou nástroje aktualizujte projektový stav a zkontrolujte Git.

Oficiální veřejná FPL data budou využita pouze ke čtení. Aplikace nebude provádět skutečné přestupy ani aktivovat chipy.
