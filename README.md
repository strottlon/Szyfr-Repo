# Szyfr

Szyfrowanie krótkich wiadomości wspólnym hasłem, w zapisie wygodnym do przepisywania ręcznie. Działa bez internetu.

## Pobieranie
Zakładka **Releases**: `Szyfr.exe` (Windows) lub `Szyfr.apk` (Android, 64-bit).

## Użycie
1. Wpisz hasło ustalone z drugą osobą (dwa razy).
2. **Zaszyfruj:** napisz wiadomość i przepisz wynik razem ze znakami w `[ ]`.
3. **Odszyfruj:** wpisz linie w tej samej kolejności, każdą w nowym wierszu. Numery, spacje i nawiasy można pominąć.

## Jak to działa
| Element | Rozwiązanie |
|---|---|
| Klucz z hasła | scrypt (n=2^17, r=8, p=1) |
| Szyfrowanie | AES-256-SIV, 5 losowych bajtów na wiadomość |
| Kompresja | DEFLATE ze słownikiem polskich zwrotów |
| Zapis | Base32 Crockforda, znak kontrolny w każdej linii |

Narzut to 34 znaki na wiadomość.

## Ograniczenia
- Bezpieczeństwo zależy od hasła. Sól jest stała i wspólna, więc używaj co najmniej kilku losowych słów.
- Program nie chroni przed oprogramowaniem szpiegującym, podglądem ekranu ani klawiaturą zapisującą tekst.
- Długość szyfrogramu zdradza w przybliżeniu długość wiadomości.
- Kod nie przeszedł niezależnego audytu.

## Uruchomienie ze źródeł
    pip install -r requirements.txt
    python szyfr.py              # okno
    python szyfr.py --terminal   # terminal

## Budowanie
Actions → *Zbuduj EXE i APK* → *Run workflow*.
