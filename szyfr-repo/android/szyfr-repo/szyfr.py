#!/usr/bin/env python3
"""Szyfrator wiadomości do przepisywania ręcznego.

Hasło -> scrypt -> klucz; AES-256-SIV; zapis w Base32 Crockforda.
Wymaga: pip install cryptography
Okno: python szyfr.py      Terminal: python szyfr.py --terminal
"""
import getpass
import hashlib
import os
import sys
import tkinter as tk
import tkinter.font as tkfont
import unicodedata
import zlib

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESSIV
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

# Bez liter I, L, O, U, żeby nie mylić ich przy przepisywaniu
ALFABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
WERSJA = b"szyfr-v1"
LOSOWE = 5   # bajty losowe: ta sama wiadomość daje za każdym razem inny szyfr
W_LINII = 20

# Słownik częstych zwrotów skraca wiadomości. MUSI być identyczny u obu osób.
SLOWNIK = (" spotkamy się jutro dzisiaj wieczorem o której godzinie nie mogę bo "
           "napisz do mnie tęsknię za tobą dobranoc dzień dobry kochanie "
           "wszystko w porządku przepraszam dziękuję jeszcze teraz będę jestem "
           "masz czy że to jest się na w z i nie tak ❤️😘 Kocham cię ").encode()


def klucz_z_hasla(haslo):
    haslo = unicodedata.normalize("NFC", haslo).encode()
    kdf = Scrypt(salt=WERSJA, length=64, n=2**17, r=8, p=1)
    return AESSIV(kdf.derive(haslo))


def kontrolny(numer, linia):
    return ALFABET[hashlib.sha256(f"{numer}:{linia}".encode()).digest()[0] % 32]


def na_znaki(dane):
    bity = "".join(f"{b:08b}" for b in dane)
    bity += "0" * (-len(bity) % 5)
    return "".join(ALFABET[int(bity[i:i+5], 2)] for i in range(0, len(bity), 5))


def na_bajty(znaki):
    bity = "".join(f"{ALFABET.index(z):05b}" for z in znaki)
    return bytes(int(bity[i:i+8], 2) for i in range(0, len(bity) // 8 * 8, 8))


def zaszyfruj(klucz, tekst):
    surowe = unicodedata.normalize("NFC", tekst).encode()
    c = zlib.compressobj(9, zlib.DEFLATED, -15, zdict=SLOWNIK)
    male = c.compress(surowe) + c.flush()
    dane = b"\x01" + male if len(male) < len(surowe) else b"\x00" + surowe
    los = os.urandom(LOSOWE)
    znaki = na_znaki(los + klucz.encrypt(dane, [WERSJA, los]))
    wynik = []
    for nr, i in enumerate(range(0, len(znaki), W_LINII), 1):
        linia = znaki[i:i+W_LINII]
        grupy = " ".join(linia[j:j+4] for j in range(0, len(linia), 4))
        wynik.append(f"{nr:>2}) {grupy}  [{kontrolny(nr, linia)}]")
    return "\n".join(wynik)


def oczysc(wpis):
    """Ignoruje numer linii, spacje, myślniki i nawiasy; poprawia O/I/L."""
    wpis = wpis.split(")", 1)[-1] if ")" in wpis else wpis
    wpis = wpis.upper().translate(str.maketrans("OIL", "011"))
    return "".join(z for z in wpis if z not in " -[]")


def sprawdz_linie(nr, wpis):
    s = oczysc(wpis)
    if len(s) < 2 or any(z not in ALFABET for z in s):
        return None
    return s[:-1] if kontrolny(nr, s[:-1]) == s[-1] else None


def odszyfruj(klucz, znaki):
    dane = na_bajty(znaki)
    los, reszta = dane[:LOSOWE], dane[LOSOWE:]
    jawne = klucz.decrypt(reszta, [WERSJA, los])
    if jawne[:1] == b"\x01":
        d = zlib.decompressobj(-15, zdict=SLOWNIK)
        return (d.decompress(jawne[1:]) + d.flush()).decode()
    return jawne[1:].decode()


# --- okno ---
TLO, KARTKA, ATRAMENT = "#e7ecf2", "#ffffff", "#1b2a4a"
AKCENT, AKCENT2, SZARY, CZERWONY = "#2f4fbf", "#243d99", "#5e6a80", "#b3261e"


class Okno(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Szyfr")
        self.geometry("640x680")
        self.minsize(560, 620)
        self.configure(bg=TLO)
        dostepne = set(tkfont.families())
        wybierz = lambda *n: next((f for f in n if f in dostepne), n[-1])
        ui = wybierz("Segoe UI", "Inter", "DejaVu Sans")
        self.f = (ui, 11)
        self.f_tekst = (ui, 13)
        self.f_tytul = (ui, 24, "bold")
        self.f_szyfr = (wybierz("Consolas", "DejaVu Sans Mono", "Courier"), 15)
        self.klucz = None
        self.ekran = None
        self.ekran_hasla()

    def nowy_ekran(self):
        if self.ekran:
            self.ekran.destroy()
        self.ekran = tk.Frame(self, bg=TLO)
        self.ekran.pack(fill="both", expand=True, padx=24, pady=20)
        return self.ekran

    def napis(self, rodzic, tekst="", kolor=SZARY, font=None):
        return tk.Label(rodzic, text=tekst, bg=rodzic["bg"], fg=kolor,
                        font=font or self.f)

    def guzik(self, rodzic, tekst, akcja, glowny=True):
        bg, fg = (AKCENT, "white") if glowny else (TLO, ATRAMENT)
        hover = AKCENT2 if glowny else "#d5dde8"
        g = tk.Button(rodzic, text=tekst, command=akcja, font=self.f, bg=bg, fg=fg,
                      activebackground=hover, activeforeground=fg, relief="flat",
                      bd=0, padx=22, pady=8, cursor="hand2")
        g.bind("<Enter>", lambda _: g.config(bg=hover))
        g.bind("<Leave>", lambda _: g.config(bg=bg))
        return g

    def pole_tekstowe(self, rodzic, font, wysokosc):
        return tk.Text(rodzic, height=wysokosc, width=30, wrap="word", font=font,
                       bg=KARTKA, fg=ATRAMENT, insertbackground=ATRAMENT,
                       relief="flat", bd=0, padx=14, pady=10,
                       highlightthickness=2, highlightbackground="#cbd4e1",
                       highlightcolor=AKCENT)

    def ekran_hasla(self):
        self.klucz = None
        e = self.nowy_ekran()
        kartka = tk.Frame(e, bg=KARTKA, padx=36, pady=30)
        kartka.place(relx=0.5, rely=0.45, anchor="center")
        self.napis(kartka, "Szyfr", ATRAMENT, self.f_tytul).pack(anchor="w", pady=(0, 10))
        pola = []
        for opis in ("Wspólne hasło", "Powtórz hasło"):
            self.napis(kartka, opis).pack(anchor="w", pady=(10, 3))
            pole = tk.Entry(kartka, show="•", width=30, font=self.f_tekst,
                            bg=KARTKA, fg=ATRAMENT, insertbackground=ATRAMENT,
                            relief="flat", highlightthickness=2,
                            highlightbackground="#cbd4e1", highlightcolor=AKCENT)
            pole.pack(ipady=6)
            pola.append(pole)
        info = self.napis(kartka, kolor=CZERWONY)
        info.pack(pady=6)

        def otworz(_=None):
            a, b = pola[0].get(), pola[1].get()
            if not a:
                info["text"] = "Wpisz hasło."
            elif a != b:
                info["text"] = "Hasła się różnią."
            else:
                info["text"] = "Chwila..."
                self.update_idletasks()
                self.klucz = klucz_z_hasla(a)
                self.ekran_glowny()

        self.guzik(kartka, "Otwórz", otworz).pack(fill="x")
        for pole in pola:
            pole.bind("<Return>", otworz)
        pola[0].focus()

    def ekran_glowny(self):
        e = self.nowy_ekran()
        gora = tk.Frame(e, bg=TLO)
        gora.pack(fill="x", pady=(0, 14))
        self.guzik(gora, "Wyczyść i zablokuj", self.ekran_hasla,
                   glowny=False).pack(side="right")
        self.zakladki, self.karty = [], []
        for nr, nazwa in enumerate(("Zaszyfruj", "Odszyfruj")):
            z = tk.Button(gora, text=nazwa, font=self.f, relief="flat", bd=0,
                          padx=22, pady=8, cursor="hand2",
                          command=lambda n=nr: self.przelacz(n))
            z.pack(side="left")
            self.zakladki.append(z)
        self.karta("Napisz wiadomość", "Zaszyfruj", "Przepisz na kartkę",
                   self.f_tekst, self.f_szyfr, self.szyfruj)
        self.karta("Wpisz linie z kartki, jedna pod drugą", "Odszyfruj", "Wiadomość",
                   self.f_szyfr, self.f_tekst, self.deszyfruj)
        self.przelacz(0)

    def przelacz(self, nr):
        for i, (z, k) in enumerate(zip(self.zakladki, self.karty)):
            bg, fg = (ATRAMENT, "white") if i == nr else ("#d5dde8", ATRAMENT)
            z.config(bg=bg, fg=fg, activebackground=bg, activeforeground=fg)
            k.pack_forget()
        self.karty[nr].pack(fill="both", expand=True)

    def karta(self, opis_we, przycisk, opis_wy, font_we, font_wy, akcja):
        k = tk.Frame(self.ekran, bg=TLO)
        self.karty.append(k)
        self.napis(k, opis_we).pack(anchor="w", pady=(0, 4))
        we = self.pole_tekstowe(k, font_we, 6)
        we.pack(fill="both", expand=True)
        we.tag_configure("blad", background="#ffd9d6")
        srodek = tk.Frame(k, bg=TLO)
        srodek.pack(fill="x", pady=10)
        info = self.napis(srodek, kolor=CZERWONY)
        info.config(wraplength=360, justify="left")
        wy_opis = self.napis(k, opis_wy)
        wy = self.pole_tekstowe(k, font_wy, 7)
        wy.config(state="disabled")
        self.guzik(srodek, przycisk, lambda: akcja(we, wy, info)).pack(side="right")
        info.pack(side="left")
        wy_opis.pack(anchor="w", pady=(0, 4))
        wy.pack(fill="both", expand=True)

    @staticmethod
    def pokaz(pole, tekst):
        pole["state"] = "normal"
        pole.delete("1.0", "end")
        pole.insert("1.0", tekst)
        pole["state"] = "disabled"

    def szyfruj(self, we, wy, info):
        tekst = we.get("1.0", "end-1c")
        info["text"] = "" if tekst else "Najpierw napisz wiadomość."
        self.pokaz(wy, zaszyfruj(self.klucz, tekst) if tekst else "")

    def deszyfruj(self, we, wy, info):
        we.tag_remove("blad", "1.0", "end")
        self.pokaz(wy, "")
        czesci, zle, nr = [], [], 1
        for i, linia in enumerate(we.get("1.0", "end-1c").split("\n"), 1):
            if not linia.strip():
                continue
            dobra = sprawdz_linie(nr, linia)
            if dobra is None:
                zle.append(str(nr))
                we.tag_add("blad", f"{i}.0", f"{i}.end")
            else:
                czesci.append(dobra)
            nr += 1
        if zle:
            info["text"] = "Sprawdź linie: " + ", ".join(zle)
            return
        try:
            self.pokaz(wy, odszyfruj(self.klucz, "".join(czesci)))
            info["text"] = ""
        except (InvalidTag, ValueError):
            info["text"] = "Nie udało się: złe hasło, brak linii lub błąd w przepisaniu."


# --- terminal ---
def wyczysc_ekran():
    os.system("cls" if os.name == "nt" else "clear")


def popros_o_haslo():
    while True:
        a = getpass.getpass("Wspólne hasło (nie będzie widoczne): ")
        if not a:
            print("Hasło nie może być puste.")
        elif a != getpass.getpass("Powtórz hasło: "):
            print("Hasła się różnią.")
        else:
            return klucz_z_hasla(a)


def terminal():
    klucz = popros_o_haslo()
    while True:
        wyczysc_ekran()
        wybor = input("1 = zaszyfruj\n2 = odszyfruj\n0 = wyjście\n> ").strip()
        if wybor == "0":
            break
        if wybor == "1":
            print("Pisz wiadomość. Pusta linia kończy.")
            linie = []
            while (w := input()):
                linie.append(w)
            if linie:
                print("\nPrzepisz wszystko, razem ze znakiem w [ ]:\n")
                print(zaszyfruj(klucz, "\n".join(linie)))
        elif wybor == "2":
            print("Wpisuj linie po kolei (bez numeru). Pusta linia kończy.")
            czesci, nr = [], 1
            while (w := input(f"{nr:>2}) ")):
                dobra = sprawdz_linie(nr, w)
                if dobra is None:
                    print("    Błąd w tej linii, wpisz ją jeszcze raz.")
                else:
                    czesci.append(dobra)
                    nr += 1
            try:
                print("\n" + odszyfruj(klucz, "".join(czesci)))
            except (InvalidTag, ValueError):
                print("\nNie udało się: złe hasło, brakuje linii albo jest błąd w przepisaniu.")
        else:
            continue
        input("\nEnter = wyczyść ekran")
    wyczysc_ekran()


if __name__ == "__main__":
    if "--terminal" in sys.argv:
        try:
            terminal()
        except (KeyboardInterrupt, EOFError):
            wyczysc_ekran()
    else:
        Okno().mainloop()
