"""
Modularer LEGO Botanicals-Generator für 3D-Druck, Klipper & Post-Processing.
Liest nozzle_diameter dynamisch aus der Klipper printer.cfg ([extruder]),
gleicht Höhen auf die Schichthöhe ab und liefert fertige Platten- sowie
Bauanleitungsdaten (.pdf, keine Druckdatei) für den Ordner <gcodes>/Bricks.
"""

import json
from collections import defaultdict
from dataclasses import dataclass, field
import math
from pathlib import Path
import re
from typing import Any


# --- Original LEGO-Nennmaße (in mm) ---
LEGO_MASSE: dict[str, float] = {
    "stud_pitch_mm": 8.0,          # Noppenabstand Mitte-zu-Mitte
    "stud_diameter_mm": 4.8,       # Noppen-Außendurchmesser
    "stud_height_mm": 1.7,         # Noppenhöhe
    "plate_height_mm": 3.2,        # Höhe einer Platte (1/3 Stein)
    "brick_height_mm": 9.6,        # Höhe eines Standardsteins ohne Noppen
    "bar_diameter_mm": 3.18,       # Standard-Stängel / Bar (Clips/Hände)
    "pin_hole_diameter_mm": 4.85,  # Technic-Pin-Bohrung
    "axle_diameter_mm": 4.8,       # Technic-Kreuzachse
}


def lese_duesengroesse_aus_klipper_cfg(
    cfg_pfad: str | Path,
    standard_mm: float = 0.6,
) -> float:
    """
    Liest `nozzle_diameter` dynamisch aus dem `[extruder]`-Block einer Klipper `printer.cfg`.
    Fällt auf `standard_mm` zurück, falls Datei oder Eintrag fehlt.
    """
    pfad = Path(cfg_pfad)
    if not pfad.exists():
        return standard_mm

    in_extruder = False
    for raw_line in pfad.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw_line.split("#", 1)[0].split(";", 1)[0].strip()
        if not line:
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1].strip().lower()
            in_extruder = section == "extruder"
            continue
        if in_extruder:
            match = re.match(r"^nozzle_diameter\s*[:=]\s*([0-9]+(?:\.[0-9]+)?)", line, re.IGNORECASE)
            if match:
                val = float(match.group(1))
                if val > 0:
                    return round(val, 3)
    return standard_mm


def berechne_druck_toleranzen(nozzle_mm: float, layer_height_mm: float = 0.16) -> dict[str, float]:
    """
    Leitet Wandstärken, hohle Noppen-Innenmaße und Passungsspiel dynamisch
    von der tatsächlichen Düsengröße und Schichthöhe ab.
    """
    if not math.isfinite(nozzle_mm) or not 0.2 <= nozzle_mm <= 1.2:
        raise ValueError("Nozzle must be 0.2..1.2 mm")
    if not math.isfinite(layer_height_mm) or not 0.08 <= layer_height_mm <= nozzle_mm * 0.8:
        raise ValueError("Layer must be 0.08..0.8*nozzle")
    eff_layer = max(0.08, min(layer_height_mm, round(nozzle_mm * 0.5, 3)))
    wand_min = round(nozzle_mm * 1.0, 3)
    wand_empfohlen = round(nozzle_mm * 2.0, 3)
    passung_spiel_mm = round(max(0.06, min(0.14, nozzle_mm * 0.18)), 3)
    hohle_noppe_innen_mm = round(max(0.8, LEGO_MASSE["stud_diameter_mm"] - (2.0 * wand_min)), 3)
    noppe_aussen_eff_mm = round(LEGO_MASSE["stud_diameter_mm"] - (passung_spiel_mm * 0.5), 3)

    return {
        "nozzle_mm": nozzle_mm,
        "layer_height_mm": eff_layer,
        "wand_min_mm": wand_min,
        "wand_empfohlen_mm": wand_empfohlen,
        "passung_spiel_mm": passung_spiel_mm,
        "noppe_aussen_eff_mm": noppe_aussen_eff_mm,
        "hohle_noppe_innen_mm": hohle_noppe_innen_mm,
        "noppe_fase_mm": 0.15,
        "noppe_hohl_und_ungefuellt": True,
    }


def auf_schichthoehe_runden(hoehe_mm: float, layer_height_mm: float) -> float:
    """Rundet Bauteil- und Noppenhöhen exakt auf ein Vielfaches der Schichthöhe."""
    if layer_height_mm <= 0:
        return round(hoehe_mm, 3)
    schritte = max(1, round(hoehe_mm / layer_height_mm))
    return round(schritte * layer_height_mm, 3)


@dataclass(frozen=True)
class SlicerVorgaben:
    """Übergabeparameter für dein G-Code- & Post-Processing-Hauptskript."""
    ausrichtung: str = "standard"               # "standard" oder "kopfueber_fuer_textur"
    schichthoehe_mm: float = 0.16
    noppen_hohl_ohne_infill: bool = True
    noppen_innen_durchmesser_mm: float = 3.6
    noppen_fase_mm: float = 0.15
    brim_aktiv: bool = True
    brim_breite_mm: float = 4.0
    brim_abstand_mm: float = 0.15               # Sicherer Halt, leicht abziehbar
    fin_supports_aktiv: bool = False            # Feine, perforierte Dreiecks-Finnen
    fin_support_anzahl: int = 0
    fin_perforation_kontakt_mm: float = 0.25


@dataclass(frozen=True)
class Bauteil:
    teil_nr: str
    name: str
    farbe: str
    studs_x: float
    studs_y: float
    hoehe_platten: float
    hat_noppen: bool = True
    glatte_oberflaeche: bool = False            # True -> kopfüber für Bett-Textur
    braucht_fin_supports: bool = False          # True -> feine perforierte Finnen-Stützen
    fin_anzahl: int = 0
    sicherheitsabstand_faktor: float = 1.0

    def nenn_breite_mm(self) -> float:
        return round(self.studs_x * LEGO_MASSE["stud_pitch_mm"], 3)

    def nenn_tiefe_mm(self) -> float:
        return round(self.studs_y * LEGO_MASSE["stud_pitch_mm"], 3)

    def nenn_hoehe_mm(self) -> float:
        basis = self.hoehe_platten * LEGO_MASSE["plate_height_mm"]
        if self.hat_noppen and not self.glatte_oberflaeche:
            basis += LEGO_MASSE["stud_height_mm"]
        return round(basis, 3)

    def berechne_masshaltige_werte(self, nozzle_mm: float, layer_height_mm: float) -> dict[str, Any]:
        tol = berechne_druck_toleranzen(nozzle_mm, layer_height_mm)
        spiel = tol["passung_spiel_mm"]

        breite_eff = round(max(1.0, self.nenn_breite_mm() - spiel), 3)
        tiefe_eff = round(max(1.0, self.nenn_tiefe_mm() - spiel), 3)
        hoehe_eff = auf_schichthoehe_runden(self.nenn_hoehe_mm(), tol["layer_height_mm"])
        noppen_hoehe_eff = (
            auf_schichthoehe_runden(LEGO_MASSE["stud_height_mm"], tol["layer_height_mm"])
            if self.hat_noppen and not self.glatte_oberflaeche
            else 0.0
        )

        return {
            "nenn_masse_mm": {
                "breite": self.nenn_breite_mm(),
                "tiefe": self.nenn_tiefe_mm(),
                "hoehe": self.nenn_hoehe_mm(),
            },
            "gedruckte_masse_mm": {
                "breite": breite_eff,
                "tiefe": tiefe_eff,
                "hoehe_gerastert": hoehe_eff,
                "noppen_hoehe_gerastert": noppen_hoehe_eff,
                "noppen_aussen_durchmesser": tol["noppe_aussen_eff_mm"] if self.hat_noppen else 0.0,
                "noppen_innen_durchmesser_hohl": tol["hohle_noppe_innen_mm"] if self.hat_noppen else 0.0,
                "noppen_fase": tol["noppe_fase_mm"] if self.hat_noppen else 0.0,
            },
            "toleranzen": tol,
        }

    def platzbedarf_durchmesser_mm(self, nozzle_mm: float = 0.6) -> float:
        basis = max(math.hypot(self.nenn_breite_mm(), self.nenn_tiefe_mm()), 10.0)
        return round((basis + nozzle_mm * 2.0) * self.sicherheitsabstand_faktor, 2)

    def get_slicer_vorgaben(self, nozzle_mm: float = 0.6, layer_height_mm: float = 0.16) -> SlicerVorgaben:
        tol = berechne_druck_toleranzen(nozzle_mm, layer_height_mm)
        ausrichtung = "kopfueber_fuer_textur" if self.glatte_oberflaeche else "standard"
        return SlicerVorgaben(
            ausrichtung=ausrichtung,
            schichthoehe_mm=tol["layer_height_mm"],
            noppen_hohl_ohne_infill=self.hat_noppen,
            noppen_innen_durchmesser_mm=tol["hohle_noppe_innen_mm"],
            noppen_fase_mm=tol["noppe_fase_mm"],
            brim_aktiv=True,
            brim_breite_mm=4.0,
            brim_abstand_mm=0.15,
            fin_supports_aktiv=self.braucht_fin_supports,
            fin_support_anzahl=self.fin_anzahl if self.braucht_fin_supports else 0,
            fin_perforation_kontakt_mm=0.25,
        )


@dataclass
class BauSchritt:
    schritt_nr: int
    beschreibung: str
    benoetigte_teile: list[tuple[str, int]]


@dataclass
class PflanzeVariante:
    schluessel: str
    name: str
    kategorie: str
    bauteile_basis: list[tuple[Bauteil, int]]
    stiel_teile: list[tuple[Bauteil, int]]
    bauanleitung: list[BauSchritt] = field(default_factory=list)


@dataclass
class DruckJob:
    job_id: int
    pflanze_key: str
    haltung: str = "gerade"


@dataclass
class Platzierung:
    teil: Bauteil
    x_mm: float
    y_mm: float
    druck_reihenfolge: int
    slicer_vorgaben: SlicerVorgaben
    mass_details: dict[str, Any]


@dataclass
class DruckPlatte:
    nummer: int
    modus: str
    farben: list[str] = field(default_factory=list)
    breite_mm: float = 256.0
    tiefe_mm: float = 256.0
    abstand_mm: float = 35.0
    nozzle_mm: float = 0.6
    layer_height_mm: float = 0.16
    platzierungen: list[Platzierung] = field(default_factory=list)
    quellen: list[str] = field(default_factory=list)

    def _kollidiert(self, x: float, y: float, radius: float) -> bool:
        for p in self.platzierungen:
            r_alt = (p.teil.platzbedarf_durchmesser_mm(self.nozzle_mm) / 2.0) + (self.abstand_mm / 2.0)
            r_neu = radius + (self.abstand_mm / 2.0)
            dist = math.hypot(p.x_mm - x, p.y_mm - y)
            if dist < (r_alt + r_neu):
                return True
        return False

    def versuche_platzieren(self, teil: Bauteil, reihenfolge: int) -> bool:
        radius = teil.platzbedarf_durchmesser_mm(self.nozzle_mm) / 2.0
        rand = radius + (self.abstand_mm / 2.0) + 4.0
        schritt = 10.0
        y = rand
        while y <= self.tiefe_mm - rand:
            x = rand
            while x <= self.breite_mm - rand:
                if not self._kollidiert(x, y, radius):
                    vorgaben = teil.get_slicer_vorgaben(self.nozzle_mm, self.layer_height_mm)
                    details = teil.berechne_masshaltige_werte(self.nozzle_mm, self.layer_height_mm)
                    self.platzierungen.append(Platzierung(teil, x, y, reihenfolge, vorgaben, details))
                    if teil.farbe not in self.farben:
                        self.farben.append(teil.farbe)
                    return True
                x += schritt
            y += schritt
        return False


# --- Standard-Komponenten mit LEGO-Originalmaßen ---
STIEL_STD = [
    (Bauteil("30374", "Bar 4L Stängel", "Grün", 0.4, 4.0, 1.0, hat_noppen=False), 1),
    (Bauteil("2423", "Plant Leaves 4x3", "Grün", 4.0, 3.0, 1.0, hat_noppen=True, braucht_fin_supports=True, fin_anzahl=4), 1),
]
STIEL_LANG = [
    (Bauteil("30374", "Bar 4L Stängel", "Grün", 0.4, 4.0, 1.0, hat_noppen=False), 1),
    (Bauteil("87994", "Bar 3L Verbinder", "Grün", 0.4, 3.0, 1.0, hat_noppen=False), 1),
    (Bauteil("2423", "Plant Leaves 4x3", "Grün", 4.0, 3.0, 1.0, hat_noppen=True, braucht_fin_supports=True, fin_anzahl=4), 1),
]

HALTUNG_MODIFIKATOREN: dict[str, list[tuple[Bauteil, int]]] = {
    "gerade": [],
    "geneigt": [
        (Bauteil("15712", "Tile 1x1 Open O Clip", "Grün", 1.0, 1.0, 1.0, hat_noppen=False, glatte_oberflaeche=True, braucht_fin_supports=True, fin_anzahl=2), 1)
    ],
    "haengend": [
        (Bauteil("32474", "Ball Joint", "Grün", 1.0, 1.0, 1.5, hat_noppen=False, braucht_fin_supports=True, fin_anzahl=3), 1),
        (Bauteil("50944", "Ball Socket", "Grün", 1.0, 1.0, 1.5, hat_noppen=False, braucht_fin_supports=True, fin_anzahl=3), 1),
    ],
}


def _erstelle_standard_katalog() -> dict[str, PflanzeVariante]:
    def t_tile_round(farbe: str, m: int):
        return (Bauteil("98138", "Tile Round 1x1", farbe, 1.0, 1.0, 1.0, hat_noppen=False, glatte_oberflaeche=True), m)

    def t_tile_sq(farbe: str, m: int):
        return (Bauteil("3070", "Tile 1x1", farbe, 1.0, 1.0, 1.0, hat_noppen=False, glatte_oberflaeche=True), m)

    def t_plate_round(farbe: str, m: int):
        return (Bauteil("4073", "Round Plate 1x1", farbe, 1.0, 1.0, 1.0, hat_noppen=True), m)

    def t_brick_round(farbe: str, m: int):
        return (Bauteil("3062", "Round Brick 1x1", farbe, 1.0, 1.0, 3.0, hat_noppen=True), m)

    def t_flower(farbe: str, m: int):
        return (Bauteil("24866", "Flower Edge 1x1", farbe, 1.0, 1.0, 1.0, hat_noppen=True, braucht_fin_supports=True, fin_anzahl=3), m)

    def t_clip(farbe: str, m: int):
        return (Bauteil("15712", "Tile 1x1 Open O Clip", farbe, 1.0, 1.0, 1.0, hat_noppen=False, glatte_oberflaeche=True, braucht_fin_supports=True, fin_anzahl=2), m)

    def t_slope_2x2(farbe: str, m: int):
        return (Bauteil("15068", "Curved Slope 2x2", farbe, 2.0, 2.0, 2.0, hat_noppen=False, glatte_oberflaeche=True, braucht_fin_supports=True, fin_anzahl=3), m)

    def t_slope_1x2(farbe: str, m: int):
        return (Bauteil("85984", "Slope Curved 1x2", farbe, 1.0, 2.0, 2.0, hat_noppen=False, glatte_oberflaeche=True, braucht_fin_supports=True, fin_anzahl=2), m)

    def t_leaf_big(farbe: str, m: int):
        return (Bauteil("32607", "Plant Leaves 6x5", farbe, 6.0, 5.0, 1.0, hat_noppen=True, braucht_fin_supports=True, fin_anzahl=6), m)

    def t_leaf_std(farbe: str, m: int):
        return (Bauteil("2423", "Plant Leaves 4x3", farbe, 4.0, 3.0, 1.0, hat_noppen=True, braucht_fin_supports=True, fin_anzahl=4), m)

    def t_stem_bar(farbe: str, m: int):
        return (Bauteil("33183", "Flower Stem with Bar", farbe, 1.0, 1.0, 3.0, hat_noppen=True, braucht_fin_supports=True, fin_anzahl=3), m)

    eintraege = [
        ("gaensebluemchen", "Gänseblümchen (adaptiert)", "Blume", [t_flower("Weiß", 1), t_plate_round("Gelb", 1)], STIEL_STD),
        ("sonnenblume", "Sonnenblume (adaptiert)", "Blume", [t_tile_round("Dunkelbraun", 1), t_clip("Gelb", 6)], STIEL_LANG),
        ("margerite", "Margerite (adaptiert)", "Blume", [t_flower("Weiß", 2), t_tile_sq("Gelb", 1)], STIEL_STD),
        ("rose", "Rose", "Blume", [t_slope_2x2("Rot", 4)], STIEL_LANG),
        ("tulpe", "Tulpe", "Blume", [t_slope_1x2("Rosa", 3)], STIEL_STD),
        ("lavendel", "Lavendel", "Blume", [t_flower("Violett", 4), t_stem_bar("Grün", 1)], STIEL_STD),
        ("pfingstrose", "Pfingstrose", "Blume", [t_slope_2x2("Hellrosa", 6)], STIEL_LANG),
        ("orchidee", "Orchidee", "Blume", [t_flower("Weiß", 2), t_leaf_big("Grün", 1)], STIEL_LANG),
        ("kornblume", "Kornblume (adaptiert)", "Blume", [t_clip("Blau", 4), t_plate_round("Gelb", 1)], STIEL_STD),
        ("mohnblume", "Klatschmohn (adaptiert)", "Blume", [t_slope_2x2("Rot", 4), t_brick_round("Schwarz", 1)], STIEL_STD),
        ("narzisse", "Narzisse (adaptiert)", "Blume", [t_brick_round("Gelb", 1), t_clip("Gelb", 4)], STIEL_STD),
        ("iris", "Schwertlilie / Iris (adaptiert)", "Blume", [t_slope_1x2("Violett", 3)], STIEL_LANG),
        ("dahlie", "Dahlie (adaptiert)", "Blume", [t_clip("Orange", 6), t_plate_round("Gelb", 2)], STIEL_LANG),
        ("kamille", "Kamille (adaptiert)", "Blume", [t_flower("Weiß", 1), t_plate_round("Gelb", 1)], STIEL_STD),
        ("veilchen", "Veilchen (adaptiert)", "Blume", [t_flower("Violett", 1)], STIEL_STD),
        ("glockenblume", "Glockenblume (adaptiert)", "Blume", [t_brick_round("Blau", 2), t_stem_bar("Grün", 1)], STIEL_STD),
        ("ziergras", "Ziergras", "Gras", [t_leaf_std("Grün", 2)], STIEL_STD),
        ("schilfgras", "Schilfgras (adaptiert)", "Gras", [(Bauteil("87994", "Bar 3L", "Beige", 0.4, 3.0, 1.0, hat_noppen=False), 2)], STIEL_LANG),
        ("federgras", "Federgras / Pampas (adaptiert)", "Gras", [t_leaf_big("Beige", 2)], STIEL_LANG),
        ("haferhalm", "Haferhalm (adaptiert)", "Gras", [t_flower("Gelb", 3)], STIEL_STD),
        ("segge", "Segge / Sauergras (adaptiert)", "Gras", [t_leaf_std("Grün", 1)], STIEL_STD),
        ("eukalyptus", "Eukalyptuszweig", "Zweig", [t_leaf_big("Grün", 2), t_stem_bar("Grün", 1)], STIEL_LANG),
        ("farn", "Farnwedel", "Zweig", [t_leaf_std("Grün", 3)], STIEL_STD),
        ("efeu", "Efeuranke", "Zweig", [t_leaf_std("Grün", 4)], STIEL_LANG),
        ("beerenzweig", "Beerenzweig (adaptiert)", "Zweig", [t_plate_round("Rot", 4)], STIEL_STD),
    ]

    katalog: dict[str, PflanzeVariante] = {}
    for key, name, kat, basis, stiel in eintraege:
        schritte = [
            BauSchritt(1, "Grünen Stängel stecken, feine Finnen-Supports lösen und Blätter montieren.", [(t.teil_nr, m) for t, m in stiel]),
            BauSchritt(2, "Optionales Knick- oder Kugelgelenk am Stängelende anbringen.", [("15712 / 32474", 1)]),
            BauSchritt(3, f"Blütenteile für '{name}' aufsetzen (glatte Teile tragen Bett-Textur).", [(t.teil_nr, m) for t, m in basis]),
        ]
        katalog[key] = PflanzeVariante(key, name, kat, basis, stiel, schritte)
    return katalog


class BotanicalsManager:
    """Schnittstelle für dein G-Code- & Post-Processing-Hauptskript."""

    def __init__(
        self,
        gcodes_root_dir: str | Path = "/home/pi/printer_data/gcodes",
        klipper_cfg_path: str | Path = "/home/pi/printer_data/config/printer.cfg",
        layer_height_mm: float = 0.16,
        breite_mm: float = 256.0,
        tiefe_mm: float = 256.0,
        abstand_mm: float = 35.0,
    ):
        self.gcodes_root_dir = Path(gcodes_root_dir)
        self.bricks_zielordner = self.gcodes_root_dir / "Bricks"
        self.nozzle_mm = lese_duesengroesse_aus_klipper_cfg(klipper_cfg_path, standard_mm=0.6)
        self.layer_height_mm = berechne_druck_toleranzen(self.nozzle_mm, layer_height_mm)["layer_height_mm"]
        self.katalog = _erstelle_standard_katalog()
        self.breite_mm = breite_mm
        self.tiefe_mm = tiefe_mm
        self.abstand_mm = abstand_mm
        self.warteschlange: list[DruckJob] = []
        self._job_counter = 0

    def add_job(self, pflanze_key: str, haltung: str = "gerade") -> DruckJob:
        if pflanze_key not in self.katalog:
            raise KeyError(f"Unbekannte Pflanze: '{pflanze_key}'")
        if haltung not in HALTUNG_MODIFIKATOREN:
            raise ValueError(f"Ungültige Haltung: '{haltung}'")
        self._job_counter += 1
        job = DruckJob(self._job_counter, pflanze_key, haltung)
        self.warteschlange.append(job)
        return job

    def _teile_pro_job(self, job: DruckJob) -> list[Bauteil]:
        p = self.katalog[job.pflanze_key]
        kombiniert = p.bauteile_basis + p.stiel_teile + HALTUNG_MODIFIKATOREN[job.haltung]
        teile: list[Bauteil] = []
        for teil, menge in kombiniert:
            teile.extend([teil] * menge)
        return teile

    def plane_druckplatten(self) -> list[DruckPlatte]:
        if not self.warteschlange:
            return []

        if len(self.warteschlange) <= 3:
            einzel_platten: list[DruckPlatte] = []
            alle_passen = True
            for idx, job in enumerate(self.warteschlange, start=1):
                p = self.katalog[job.pflanze_key]
                platte = DruckPlatte(
                    idx, "Einzelblume (Print-by-Object)", [],
                    self.breite_mm, self.tiefe_mm, self.abstand_mm,
                    self.nozzle_mm, self.layer_height_mm,
                )
                platte.quellen.append(f"Job #{job.job_id}: {p.name} ({job.haltung})")

                teile_sortiert = sorted(self._teile_pro_job(job), key=lambda t: (t.farbe != "Grün", t.farbe))
                for r_idx, teil in enumerate(teile_sortiert, start=1):
                    if not platte.versuche_platzieren(teil, r_idx):
                        alle_passen = False
                        break
                if not alle_passen:
                    break
                einzel_platten.append(platte)

            if alle_passen:
                return einzel_platten

        nach_farbe: dict[str, list[tuple[Bauteil, str]]] = defaultdict(list)
        for job in self.warteschlange:
            p = self.katalog[job.pflanze_key]
            label = f"Job #{job.job_id}: {p.name}"
            for teil in self._teile_pro_job(job):
                nach_farbe[teil.farbe].append((teil, label))

        sortierte_farben = sorted(nach_farbe.keys(), key=lambda f: (f != "Grün", f))
        platten: list[DruckPlatte] = []

        for farbe in sortierte_farben:
            aktuelle_platte = DruckPlatte(
                len(platten) + 1, f"Farbsortiert ({farbe})", [farbe],
                self.breite_mm, self.tiefe_mm, self.abstand_mm,
                self.nozzle_mm, self.layer_height_mm,
            )
            platten.append(aktuelle_platte)
            reihenfolge = 1

            for teil, label in nach_farbe[farbe]:
                if not aktuelle_platte.versuche_platzieren(teil, reihenfolge):
                    aktuelle_platte = DruckPlatte(
                        len(platten) + 1, f"Farbsortiert ({farbe})", [farbe],
                        self.breite_mm, self.tiefe_mm, self.abstand_mm,
                        self.nozzle_mm, self.layer_height_mm,
                    )
                    platten.append(aktuelle_platte)
                    reihenfolge = 1
                    if not aktuelle_platte.versuche_platzieren(teil, reihenfolge):
                        raise ValueError(f"Part cannot fit on an empty plate: {teil.teil_nr}")

                if label not in aktuelle_platte.quellen:
                    aktuelle_platte.quellen.append(label)
                reihenfolge += 1

        return platten

    def exportiere_alle_bauanleitungen_klipper(self) -> list[Path]:
        """Legt alle 25 Bauanleitungen als echte .pdf im Ordner <gcodes>/Bricks ab."""
        self.bricks_zielordner.mkdir(parents=True, exist_ok=True)
        erzeugte: list[Path] = []

        for key, pflanze in self.katalog.items():
            dateipfad = self.bricks_zielordner / f"Anleitung_{key}.pdf"
            zeilen = [
                f"BOTANICALS PLAN ONLY - GEOMETRY MISSING: {pflanze.name.upper()}",
                f"Kategorie: {pflanze.kategorie} | Katalog-ID: {key}",
                f"Duese: {self.nozzle_mm} mm | Schichthoehe: {self.layer_height_mm} mm",
                "------------------------------------------------------------",
                "BENOETIGTE BAUTEILE:",
            ]
            for teil, menge in pflanze.stiel_teile + pflanze.bauteile_basis:
                zeilen.append(f"  - {menge}x [{teil.teil_nr}] {teil.name} ({teil.farbe})")
            zeilen.append("------------------------------------------------------------")
            zeilen.append("SCHRITT-FUER-SCHRITT MONTAGE:")
            for s in pflanze.bauanleitung:
                teile_txt = ", ".join(f"{m}x {nr}" for nr, m in s.benoetigte_teile)
                zeilen.append(f"  Schritt {s.schritt_nr}: {s.beschreibung} [{teile_txt}]")

            dateipfad.write_bytes(self._baue_minimal_pdf(zeilen))
            erzeugte.append(dateipfad)

        return erzeugte

    @staticmethod
    def _baue_minimal_pdf(text_zeilen: list[str]) -> bytes:
        def esc(s: str) -> str:
            return (
                s.replace("ä", "ae").replace("ö", "oe").replace("ü", "ue")
                .replace("Ä", "Ae").replace("Ö", "Oe").replace("Ü", "Ue").replace("ß", "ss")
                .replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            )

        content_ops = ["BT", "/F1 11 Tf", "40 790 Td", "15 TL"]
        for z in text_zeilen:
            content_ops.append(f"({esc(z)}) Tj T*")
        content_ops.append("ET")
        stream = "\n".join(content_ops).encode("latin-1", errors="replace")

        obj1 = b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n"
        obj2 = b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n"
        obj3 = b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n"
        obj4 = f"4 0 obj << /Length {len(stream)} >> stream\n".encode("ascii") + stream + b"\nendstream endobj\n"
        obj5 = b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n"

        header = b"%PDF-1.4\n"
        offsets = []
        body = bytearray()
        for obj in (obj1, obj2, obj3, obj4, obj5):
            offsets.append(len(header) + len(body))
            body.extend(obj)

        xref_pos = len(header) + len(body)
        xref = [b"xref\n0 6\n0000000000 65535 f \n"]
        for off in offsets:
            xref.append(f"{off:010d} 00000 n \n".encode("ascii"))

        trailer = f"trailer << /Size 6 /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
        return header + bytes(body) + b"".join(xref) + trailer

    def export_fuer_hauptskript(self) -> dict[str, Any]:
        """Liefert Zielordner '<gcodes>/Bricks', Düsenwerte, LEGO-Maße und Platten an dein Hauptskript."""
        self.bricks_zielordner.mkdir(parents=True, exist_ok=True)
        platten_daten = []
        for platte in self.plane_druckplatten():
            farb_tag = "_".join(platte.farben)
            platten_daten.append({
                "platte_nr": platte.nummer,
                "ziel_dateiname_vorschlag": f"Botanicals_Platte_{platte.nummer:02d}_{farb_tag}.gcode",
                "modus": platte.modus,
                "farben": platte.farben,
                "jobs": platte.quellen,
                "bauteile": [
                    {
                        "reihenfolge": p.druck_reihenfolge,
                        "teil_nr": p.teil.teil_nr,
                        "name": p.teil.name,
                        "farbe": p.teil.farbe,
                        "x_mm": p.x_mm,
                        "y_mm": p.y_mm,
                        "mass_details": p.mass_details,
                        "slicer_vorgaben": {
                            "ausrichtung": p.slicer_vorgaben.ausrichtung,
                            "schichthoehe_mm": p.slicer_vorgaben.schichthoehe_mm,
                            "noppen_hohl_ohne_infill": p.slicer_vorgaben.noppen_hohl_ohne_infill,
                            "noppen_innen_durchmesser_mm": p.slicer_vorgaben.noppen_innen_durchmesser_mm,
                            "noppen_fase_mm": p.slicer_vorgaben.noppen_fase_mm,
                            "brim_aktiv": p.slicer_vorgaben.brim_aktiv,
                            "brim_breite_mm": p.slicer_vorgaben.brim_breite_mm,
                            "brim_abstand_mm": p.slicer_vorgaben.brim_abstand_mm,
                            "fin_supports_aktiv": p.slicer_vorgaben.fin_supports_aktiv,
                            "fin_support_anzahl": p.slicer_vorgaben.fin_support_anzahl,
                            "fin_perforation_kontakt_mm": p.slicer_vorgaben.fin_perforation_kontakt_mm,
                        },
                    }
                    for p in platte.platzierungen
                ],
            })

        return {
            "ziel_ordner": str(self.bricks_zielordner),
            "nozzle_mm": self.nozzle_mm,
            "layer_height_mm": self.layer_height_mm,
            "lego_system_masse": LEGO_MASSE,
            "platten": platten_daten,
        }
