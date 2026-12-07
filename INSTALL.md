# Instrukcja instalacji — AQLC w Home Assistant

Integracja steruje sterownikiem przez lokalne REST API (bez zmiany firmware).
Poniżej pełna instalacja krok po kroku.

## 0. Wymagania
- Home Assistant 2024.1 lub nowszy.
- Sterownik AQLC osiągalny z sieci HA (domyślnie `10.10.2.20`).
- **Zalecane:** nadaj sterownikowi stały adres (rezerwacja DHCP na routerze),
  żeby IP się nie zmieniało.

---

## 1. Instalacja integracji

### Wariant A — przez HACS (zalecany, łatwe aktualizacje)
1. HACS → **Integrations**.
2. Menu (⋮ w prawym górnym rogu) → **Custom repositories**.
3. Repozytorium: `https://github.com/adurrio/aqlc-homeassistant`,
   kategoria: **Integration** → **Add**.
4. Znajdź „AQLC Aquarium Light Controller" na liście → **Download**.
5. **Zrestartuj Home Assistant** (Ustawienia → System → Restart).

> Repo jest prywatne — HACS musi mieć dostęp do Twojego konta GitHub
> (HACS konfiguruje się tokenem GitHub przy pierwszym uruchomieniu, więc
> prywatne repo na Twoim koncie zadziała).

### Wariant B — ręcznie (bez HACS)
1. Skopiuj folder `custom_components/aqlc` z repo do:
   `…/config/custom_components/aqlc`
   (jeśli nie masz folderu `custom_components`, utwórz go obok `configuration.yaml`).
2. Zrestartuj Home Assistant.

---

## 2. Dodanie urządzenia
1. Ustawienia → **Urządzenia i usługi** → **Dodaj integrację**.
2. Wpisz **AQLC** i wybierz z listy.
3. Podaj **Host / IP** sterownika (np. `10.10.2.20`) → **Zatwierdź**.
4. Integracja utworzy urządzenie z encjami (4 kanały, `Color`, `Program`, sensory).

---

## 3. Konfiguracja (Opcje)
Ustawienia → Urządzenia i usługi → **AQLC** → **Konfiguruj**:

- **Scan interval (s)** — co ile sekund odpytywać (domyślnie 10).
- **Manual program id** — id programu „ręcznego" (domyślnie 1; nie zmieniaj,
  chyba że urządzenie ma inny).
- **Mapowanie kanałów koloru** — który indeks kanału urządzenia (0–3) to
  Red / Blue / zimny biały (CW) / WFS. `-1` = brak (Green nie istnieje na tym
  sprzęcie). Domyślnie zgadnięte z nazw kanałów. Dotyczy tylko zbiorczej encji
  `light.aqlc_color`.

---

## 4. Karta Lovelace do harmonogramów (opcjonalnie)
1. Skopiuj `www/aqlc-schedule-card.js` do folderu `…/config/www/`.
2. Ustawienia → Dashboardy → menu (⋮) → **Zasoby** → **Dodaj zasób**:
   - URL: `/local/aqlc-schedule-card.js`
   - Typ: **Moduł JavaScript**
3. Odśwież przeglądarkę (Ctrl+F5).
4. W dashboardzie dodaj kartę ręcznie (tryb YAML):
   ```yaml
   type: custom:aqlc-schedule-card
   names: ["White", "WFS", "Blue", "Red"]
   colors: ["#e8e8e8", "#ffd27f", "#3a7bff", "#ff4d4d"]
   ```
   Przykładowy pełny widok: `lovelace/dashboard-example.yaml`.

---

## 5. Szybki test
- Włącz `light.aqlc_white` i zmień jasność — sprawdź, czy lampa reaguje.
  (Integracja automatycznie przełączy urządzenie w tryb „manual".)
- Zmień `select.aqlc_program` na np. `Daily` — urządzenie wróci do krzywej dobowej.
- W karcie harmonogramu narysuj krzywe i kliknij **Zapisz do urządzenia** —
  nowy program pojawi się w `select.aqlc_program`.

---

## Rozwiązywanie problemów
- **„Nie można połączyć"** przy dodawaniu: sprawdź IP i czy HA widzi urządzenie
  (`ping`), oraz czy są w tej samej sieci/VLAN.
- **Jasność „wraca" sama**: aktywny jest program dobowy — to normalne.
  Ręczne wartości trzymają się tylko w trybie manual (integracja przełącza go
  automatycznie; w usłudze `aqlc.set_channels` można wymusić `manual: false`).
- **Karta się nie pokazuje**: błąd zasobu — upewnij się, że typ to „Moduł"
  i wyczyść cache przeglądarki.
- **Logi**: Ustawienia → System → Logi, filtruj „aqlc". Więcej szczegółów:
  dodaj w `configuration.yaml`:
  ```yaml
  logger:
    logs:
      custom_components.aqlc: debug
  ```
