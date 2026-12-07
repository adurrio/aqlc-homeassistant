# AQLC — Home Assistant custom integration

Pełna integracja akwariowego sterownika LED **Lukawi / WILUKA `aqlc-cc4`**
(firmware 2.2.1) z Home Assistant. Sterowanie kanałami, miks kolorów, wybór
programów i **tworzenie własnych dobowych harmonogramów** prosto z HA — bez
modyfikacji firmware urządzenia.

> Urządzenie wystawia nieuwierzytelnione REST API po HTTP. Trzymaj je w
> wydzielonym VLAN-ie IoT.

---

## Jak to działa (architektura)

```
Home Assistant
  └─ custom_components/aqlc
       ├─ AqlcClient (api.py) ──HTTP/JSON──> http://<ip>/api/...   (ESP32, gzip)
       ├─ AqlcCoordinator      ── polling co ~10 s: summary + co ~60 s programs/timetable/system
       ├─ light.*  (4× kanał mono + 1× Color rgbww)
       ├─ select.aqlc_program  (programy/sceny czytane na żywo z urządzenia)
       ├─ number.aqlc_gamma    (współczynnik korekcji gamma, 1.0–9.9)
       ├─ sensor.* (temp SoC, uptime, firmware, aktywny program)
       └─ usługi aqlc.* (set_channels, run_program, create_static, create_daily,
                         save_program, delete_program, set_timetable, restart)
  └─ www/aqlc-schedule-card.js  — karta Lovelace do rysowania krzywych dobowych
```

**Kluczowe fakty o urządzeniu:**

- 4 kanały PWM, wartości **0–100 %** (HA jasność 0–255 jest przeliczana).
- Sterownik sam przelicza gammę (2.2) i steruje prądem — podajesz tylko %.
- Nazwy kanałów są **czytane z urządzenia** (`settings/lights`), więc gdy
  zmienisz je w panelu (np. na R/B/WC/WFS), encje w HA też się zmienią.
- **Ręczne sterowanie działa tylko w programie „manual" (id 1).** Programy typu
  `DAILYG` (krzywa dobowa) co chwilę nadpisują wartości. Dlatego integracja
  przed każdym ustawieniem światła **automatycznie przełącza na program manual**
  (można wyłączyć parametrem `manual: false` w `aqlc.set_channels`).
- Powrót do automatyki = wybierz program dobowy w `select.aqlc_program`.

**Model „harmonogramu" na urządzeniu** = program typu `DAILYG`: dla każdego
kanału lista punktów `{time, value}`, gdzie `time` to minuty od północy
(720 = 12:00), a `value` to 0–100 %. Dodatkowo `basicTimetable` przypisuje
program do każdego dnia tygodnia. Integracja wystawia oba mechanizmy.

---

## Instalacja

### A) HACS (zalecane)
1. HACS → Integrations → menu (⋮) → **Custom repositories**.
2. Dodaj `https://github.com/adurrio/aqlc-homeassistant`, kategoria **Integration**.
3. Zainstaluj „AQLC Aquarium Light Controller", zrestartuj HA.

### B) Ręcznie
Skopiuj katalog `custom_components/aqlc` do `config/custom_components/aqlc`
i zrestartuj HA.

### Konfiguracja
Ustawienia → Urządzenia i usługi → **Dodaj integrację** → „AQLC" → podaj IP
(`10.10.2.20`). W **Opcjach** ustawisz interwał odpytywania, id programu manual
oraz **mapowanie kanałów na role koloru** encji `Color` (który indeks to Red,
Blue, zimny biały, WFS; `-1` = brak — na tym sprzęcie nie ma kanału Green).

---

## Encje

| Encja | Opis |
|---|---|
| `light.aqlc_<nazwa>` ×4 | niezależne kanały (jasność) |
| `light.aqlc_color` | zbiorczy miks kolorów (`rgbww`: R, B, zimny biały=CW, ciepły=WFS) |
| `select.aqlc_program` | wybór programu / sceny |
| `number.aqlc_gamma` | współczynnik korekcji gamma (1.0 = liniowo, 2.2 = domyślnie); wyższy = płynniejszy dół ściemniania, mniej światła przy tym samym % |
| `sensor.aqlc_soc_temperature` | temperatura układu |
| `sensor.aqlc_uptime` / `aqlc_firmware` / `aqlc_current_program` | diagnostyka |

---

## Usługi (pełna kontrola, w tym własne harmonogramy)

| Usługa | Do czego |
|---|---|
| `aqlc.set_channels` | ustaw kanały `values: [W,WFS,B,R]` (lub `channels: {"2":40}`) |
| `aqlc.run_program` | uruchom program/scenę po `program_id` |
| `aqlc.create_static` | nowa scena STATIC (stałe wartości kanałów) |
| `aqlc.create_daily` | **nowy/edycja harmonogram dobowy DAILYG** (krzywe per kanał) |
| `aqlc.save_program` | zaawansowane: zapis dowolnego obiektu programu |
| `aqlc.delete_program` | usuń program |
| `aqlc.set_timetable` | przypisz programy do dni tygodnia + `work_mode` (0 = harmonogram off) |
| `aqlc.restart` | restart urządzenia |

### Przykład: własny harmonogram dobowy z miksem kolorów
```yaml
service: aqlc.create_daily
data:
  name: Mój dzień
  points:
    # kanał 0 (White/CW):   wschód 7:00 -> południe 12:00 100% -> zachód 21:00
    - [{time: 420, value: 0}, {time: 720, value: 100}, {time: 1260, value: 0}]
    # kanał 1 (WFS)
    - [{time: 420, value: 0}, {time: 720, value: 80},  {time: 1260, value: 0}]
    # kanał 2 (Blue) — mocniejszy rano i wieczorem
    - [{time: 420, value: 10}, {time: 720, value: 40}, {time: 1260, value: 15}]
    # kanał 3 (Red)
    - [{time: 540, value: 0}, {time: 720, value: 50},  {time: 1200, value: 0}]
```

### Przykład: przypisanie do dni tygodnia
```yaml
service: aqlc.set_timetable
data:
  work_mode: 1
  monday: 4
  tuesday: 11
  # ...
```

---

## Karta Lovelace (edytor krzywych)

1. Skopiuj `www/aqlc-schedule-card.js` do `config/www/`.
2. Dashboard → Zasoby → dodaj `/local/aqlc-schedule-card.js` jako **Moduł**.
3. Dodaj kartę `type: custom:aqlc-schedule-card` (patrz
   `lovelace/dashboard-example.yaml`).

Edytor graficzny (jak na urządzeniu): **przeciągasz kropki** na wykresie, aby
zmienić krzywą aktywnego kanału, **klikasz wykres**, aby dodać punkt, a
**podwójny klik na kropkę** usuwa ją. Wszystkie kanały są widoczne nałożone na
siebie (miks kolorów); tabelka pod spodem pozwala wpisać czas/% dokładnie. Klik
**Zapisz do urządzenia** woła `aqlc.create_daily` i zapisuje program w AQLC.

Opcje karty: `snap` (skok czasu w minutach, domyślnie 5), `names`, `colors`,
`entry_id`.

---

## Mapa REST API urządzenia (referencja)

Pełna mapa endpointów (z rozpoznania bundle'a Angulara + sondowania):

| Endpoint | Metody | Opis / uwagi |
|---|---|---|
| `summary` | GET | stan na żywo (lights, programId, temp) |
| `systemInfo` | GET | temp SoC, heap, uptime, pwm (max/gamma), sieć, firmware |
| `deviceInfo` / `welcome` | GET | model, S/N, nazwy kanałów |
| `light` | GET / PUT | `{"values":[0..100]×4}` |
| `currentProgram` | GET / PUT | `{"id":N}` |
| `programs` / `programs/{id}` | GET / POST / PUT / DELETE | CRUD programów |
| `basicTimetable` | GET / PUT | przypisanie programów do dni |
| `settings/lights` | GET / PUT | **nazwy kanałów + gamma** (zapis całego obiektu) |
| `settings/time` | GET / PUT | data / czas / strefa |
| `settings/net` | GET / PUT | ⚠️ ustawienia IP (ryzyko utraty łączności) |
| `settings/wifista` | GET / PUT | ⚠️ SSID/hasło Wi-Fi |
| `settings/button` | GET / PUT | akcje przycisku (krótki/długi) |
| `settings/extin` (+ `extinsa`, `keyboardt1`) | GET / PUT / PATCH | wejście zewnętrzne |
| `irs` / `irs/{id}` / `irlearn` | GET / PUT | piloty IR (uczenie kodów → program) |
| `wifiScan` | GET | skan sieci Wi-Fi |
| `latestFirmwareVersion` | GET | aktualna vs najnowsza wersja (OTA zdalne) |
| `upgradeProgress` | GET | postęp OTA |
| `syslog` | GET | logi urządzenia |
| `command/timesync` / `command/restart` | PUT | synchronizacja czasu / restart |

Typy programów: `MANUAL`, `BUILTIN`, `STATIC` (`{value, appliesTo}`), `DAILYG`
(`{points:[[{time,value}]], effects}`), `FADEINOUT`, `STORM`.

---

## Uwagi / ograniczenia

- Brak push — stan przez polling (domyślnie 10 s; konfigurowalne).
- Encja `Color` to przybliżenie: sprzęt nie ma kanału Green; kolory bazują na
  Red + Blue + dwa białe (CW/WFS).
- API bez autoryzacji i HTTPS — zabezpiecz sieciowo.
- Aktualizacja firmware urządzenia jest wyłącznie zdalna (serwer producenta);
  ta integracja jej nie dotyka.

## Licencja
MIT.
