import toga
from toga.style.pack import COLUMN, Pack

from szyfr.rdzen import InvalidTag, klucz_z_hasla, odszyfruj, sprawdz_linie, zaszyfruj


class Szyfr(toga.App):
    def startup(self):
        self.klucz = None
        self.main_window = toga.MainWindow(title="Szyfr")
        self.ekran_hasla()
        self.main_window.show()
        try:  # blokada zrzutów ekranu i podglądu w ostatnich aplikacjach (FLAG_SECURE)
            self._impl.native.getWindow().addFlags(8192)
        except Exception:
            pass

    def pokaz(self, *elementy):
        pudlo = toga.Box(children=list(elementy), style=Pack(direction=COLUMN, margin=16))
        self.main_window.content = toga.ScrollContainer(content=pudlo, horizontal=False)

    def ekran_hasla(self, widget=None):
        self.klucz = None
        a = toga.PasswordInput(placeholder="Wspólne hasło")
        b = toga.PasswordInput(placeholder="Powtórz hasło")
        info = toga.Label("")

        def otworz(widget):
            if not a.value:
                info.text = "Wpisz hasło."
            elif a.value != b.value:
                info.text = "Hasła się różnią."
            else:
                self.klucz = klucz_z_hasla(a.value)
                self.ekran_glowny()

        self.pokaz(a, b, toga.Button("Otwórz", on_press=otworz), info)

    def ekran_glowny(self):
        we = toga.MultilineTextInput(placeholder="Wiadomość lub linie z kartki",
                                     style=Pack(height=200))
        wy = toga.MultilineTextInput(readonly=True, style=Pack(height=240))
        info = toga.Label("")

        def szyfruj(widget):
            info.text = "" if we.value else "Najpierw coś napisz."
            wy.value = zaszyfruj(self.klucz, we.value) if we.value else ""

        def deszyfruj(widget):
            wy.value = ""
            linie = [x for x in we.value.split("\n") if x.strip()]
            czesci = [sprawdz_linie(nr, x) for nr, x in enumerate(linie, 1)]
            zle = [str(nr) for nr, c in enumerate(czesci, 1) if c is None]
            if zle:
                info.text = "Sprawdź linie: " + ", ".join(zle)
                return
            try:
                wy.value = odszyfruj(self.klucz, "".join(czesci))
                info.text = ""
            except (InvalidTag, ValueError):
                info.text = "Złe hasło, brak linii lub błąd."

        self.pokaz(we,
                   toga.Button("Zaszyfruj", on_press=szyfruj),
                   toga.Button("Odszyfruj", on_press=deszyfruj),
                   info, wy,
                   toga.Button("Wyczyść i zablokuj", on_press=self.ekran_hasla))


def main():
    return Szyfr("Szyfr", "pl.szyfr.szyfr")
