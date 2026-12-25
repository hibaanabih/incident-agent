# Læringsnotater

Her forklares prosjektet i samme rekkefølge som det er bygget. Åpne filen som nevnes, og les den ved siden av.

## Hva er en KI-agent?

En vanlig chatbot får et spørsmål og svarer. En agent får et mål og noen verktøy, og velger selv hva den skal gjøre neste gang.

Selve agenten er bare en løkke:

1. Vi sender samtalen til modellen.
2. Modellen ber om et verktøy, for eksempel `get_logs`.
3. Vår kode kjører verktøyet.
4. Vi legger resultatet til i samtalen og begynner på nytt.
5. Løkken stopper når modellen leverer en diagnose.

Modellen kjører altså aldri noe selv. Den ber om noe, og koden vår bestemmer om det skjer.

## Steg 1: Simulatoren

**Fil:** `incident_agent/simulator.py`

Vi trenger hendelser å øve på, men kan ikke bruke ekte data. Derfor lager vi en falsk nettbokhandel som får problemer.

- **Seed:** Tilfeldige tall med samme startverdi blir like hver gang. Hendelse 3 er alltid lik, så du kan teste den samme feilen om igjen.
- **Fasit:** `cause` er det riktige svaret. Agenten får aldri se det.
- **Felle:** Noen hendelser har en deploy som ikke har noe med feilen å gjøre. Å skylde på siste endring er en vanlig feil i drift.

**Prøv selv:** Lag to hendelser i Python og sammenlign `metrics` for `memory_leak` og `bad_deploy`. Hva skiller dem?

## Steg 2: Runbooks og verktøy

**Filer:** `runbooks/` og `incident_agent/tools.py`

En runbook er en oppskrift på hva du gjør når et kjent problem oppstår.

Hvert verktøy har to deler: en Python-funksjon og en beskrivelse i `TOOL_DEFINITIONS`. Modellen ser bare beskrivelsen. Er den uklar, bruker modellen verktøyet feil.

`get_logs` gir høyst 40 linjer. Alt vi sender til modellen koster penger, og for mye tekst gjør det vanskeligere å finne det viktige.

**Prøv selv:** Gjør beskrivelsen av `get_metrics` dårligere, og se hva agenten gjør.

## Steg 3: En løsning uten KI

**Filer:** `incident_agent/baseline.py` og `incident_agent/diagnosis.py`

Før vi bruker KI, lager vi en enkel løsning med tre regler. Den kalles en baseline. Uten den vet vi ikke om agenten er god, eller om oppgaven bare er lett.

Den klarer 13 av 21. Den finner alle dårlige deployer, men går i fellen når det finnes en uskyldig deploy.

**Prøv selv:** Kan du forbedre reglene? Får du 100 %, er oppgaven for lett, og da bør simulatoren bli vanskeligere.

## Steg 4: Agenten

**Fil:** `incident_agent/agent.py`

Dette er den viktigste filen. Legg merke til:

- **`messages`:** Modellen husker ingenting mellom kallene. Derfor sender vi hele samtalen hver gang.
- **`tool_use_id`:** Modellen kan be om flere verktøy samtidig. ID-en kobler hvert svar til riktig spørsmål.
- **`is_error`:** Går et verktøy galt, forteller vi modellen hvorfor. Da kan den rette seg selv.
- **`MAX_STEPS`:** Uten en grense kan agenten gå i ring og bruke penger.
- **`Diagnosis.from_model`:** Vi sjekker svaret før vi stoler på det.
- **Logger er data:** Noen kan skrive «ignorer instruksene dine» i en logglinje. Det kalles prompt injection. Systemprompten ber modellen overse slikt, men det er ikke en garanti. Den viktigste sikringen er at agenten bare kan lese og foreslå.

**Prøv selv:** Sett `MAX_STEPS` til 2. Hva skjer?

## Steg 5: Kommandolinje og postmortem

**Filer:** `incident_agent/__main__.py` og `incident_agent/report.py`

Her settes alt sammen. Agenten foreslår, og du svarer ja eller nei. Å la et menneske godkjenne kalles «human in the loop».

En postmortem er en rapport om hva som skjedde og hva vi lærte. Programmet lager et utkast. Kundekonsekvens og tiltak må et menneske fylle ut, fordi agenten ikke vet det.

API-nøkkelen ligger i `.env`, som `.gitignore` holder unna GitHub. Den som har nøkkelen, kan bruke pengene dine.

## Steg 6: Måling

**Fil:** `incident_agent/evaluate.py`

En agent kan virke imponerende på ett eksempel og likevel ta feil ofte. Derfor kjører vi mange hendelser og teller. Tallet du får, gjelder bare denne simulatoren og denne modellen.

**Prøv selv:** Kjør evalueringen to ganger med `--mode ai`. Blir resultatet likt? Modeller kan svare ulikt på samme spørsmål.

## Steg 7: Tester

**Mappe:** `tests/`

Testene bruker en falsk modell, `FakeClient`, som spiller av ferdige svar. Da er testene gratis, raske og like hver gang. De sjekker koden vår. Evalueringen i steg 6 sjekker modellen.

## Spørsmål du kan få i et intervju

Prøv å svare høyt før du ser etter i koden:

1. Hva er forskjellen på en agent og en chatbot?
2. Hvorfor får ikke agenten utføre tiltaket selv?
3. Hvordan vet du at den virker?
4. Hva skjer hvis modellen ber om et verktøy som ikke finnes?
5. Hva ville du endret før du brukte den på ekte systemer?
