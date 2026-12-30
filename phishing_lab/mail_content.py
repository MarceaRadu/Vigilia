from dataclasses import dataclass

from .scenarios import CUSTOM_THEME


@dataclass(frozen=True)
class SampleField:
    name: str
    label: str
    options: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class MailProfile:
    sender: str
    address: str
    link_label: str
    paragraphs: tuple[str, ...]
    form_title: str
    form_instruction: str
    fields: tuple[SampleField, ...]
    verification: str


MAIL_PROFILES = {
    "curier": MailProfile(
        sender="Bianca Tudor · Curierul Lumin",
        address="bianca.tudor@colete-lumin.test",
        link_label="Vezi detaliile livrării",
        paragraphs=(
            "Fișa de livrare reunește intervalul estimat de sosire și informațiile despre punctul de predare. "
            "Intervalele sunt orientative și se pot modifica în funcție de traseul din ziua livrării.",
            "Secțiunea cu datele de predare afișează destinatarul și adresa alături de detaliile programării.",
        ),
        form_title="Detalii de livrare",
        form_instruction="Selectează destinatarul și adresa pentru această livrare.",
        fields=(
            SampleField("sample_recipient", "Destinatar", (("a", "Alina Dobre"), ("b", "Radu Neagu"))),
            SampleField(
                "sample_address", "Adresă de livrare",
                (("a", "Strada Arțarului 18 · Cartierul Lumin"), ("b", "Aleea Plopilor 7 · Cartierul Lumin")),
            ),
        ),
        verification="Verifică dacă aștepți o livrare și consultă detaliile comenzii în contul pe care îl folosești deja.",
    ),
    "hr": MailProfile(
        sender="Andreea Munteanu · Atelierul Nordal",
        address="andreea.munteanu@personal-nordal.test",
        link_label="Vezi programul actualizat",
        paragraphs=(
            "Programul este organizat pe echipe. Intervalele apar în ordinea zilelor, iar observațiile "
            "privind schimbările sunt grupate la finalul fiecărei secțiuni.",
            "Fișa de consultare afișează programul pentru profilul angajatului și echipa selectată.",
        ),
        form_title="Programul echipei",
        form_instruction="Selectează profilul și echipa pentru care verifici programul.",
        fields=(
            SampleField("sample_employee", "Profil angajat", (("a", "Nora Damian · AN-014"), ("b", "Matei Sandu · AN-028"))),
            SampleField("sample_team", "Echipă", (("a", "Operațiuni"), ("b", "Planificare"))),
        ),
        verification="Confirmă schimbarea prin portalul intern sau cu o persoană din echipa de personal pe care o cunoști.",
    ),
    "finante": MailProfile(
        sender="Vlad Georgescu · Cooperativa Meridian",
        address="vlad.georgescu@documente-meridian.test",
        link_label="Vezi detaliile documentului",
        paragraphs=(
            "În evidență, fiecare fișă are o referință proprie și conține un rezumat al modificărilor. "
            "Versiunile sunt afișate în ordine, de la cea mai recentă la cea anterioară.",
            "Titularul și referința sunt afișate în aceeași secțiune, înainte de detaliile documentului.",
        ),
        form_title="Detalii document",
        form_instruction="Selectează titularul și referința pentru documentul pe care îl verifici.",
        fields=(
            SampleField("sample_holder", "Titular", (("a", "Atelierul Pinului"), ("b", "Studio Salcie"))),
            SampleField("sample_document", "Referință document", (("a", "MER-10482 · Situație lunară"), ("b", "MER-10496 · Fișă de evidență"))),
        ),
        verification="Caută referința în evidența cunoscută sau verifică solicitarea direct cu echipa financiară.",
    ),
    CUSTOM_THEME: MailProfile(
        sender="Daria Marin · Biroul Noria",
        address="daria.marin@biroul-noria.test",
        link_label="Vezi detaliile notificării",
        paragraphs=(
            "Fișa de consultare grupează informațiile despre această notificare. Subiectul și referința "
            "apar împreună în partea de sus a fișei.",
            "Dacă există mai multe actualizări, acestea sunt afișate în ordinea înregistrării pentru profilul selectat.",
        ),
        form_title="Fișa notificării",
        form_instruction="Selectează profilul asociat și referința notificării.",
        fields=(
            SampleField("sample_profile", "Profil", (("a", "Servicii interne"), ("b", "Coordonare operațională"))),
            SampleField("sample_reference", "Referință notificare", (("a", "NOR-2518"), ("b", "NOR-2546"))),
        ),
        verification="Confirmă situația folosind datele de contact sau aplicația pe care le folosești în mod obișnuit.",
    ),
}
