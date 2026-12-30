# Vigilia

Vigilia este un prototip local de instruire anti-phishing pentru două companii fictive. Angajații își creează contul pe baza unui cod de companie, lucrează în inboxul de test și consultă propriile rezultate. Administratorul gestionează accesul, generează și aprobă scenarii, lansează campanii și consultă raportul. Exercițiile sunt livrate exclusiv în aplicație.

## Instalare și pornire

Ai nevoie de Python 3.11 sau mai nou și de [Ollama](https://ollama.com/download) pentru generarea cu AI. Din directorul proiectului, pe Linux sau macOS, rulează:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m flask --app phishing_lab init-demo
python -m flask --app phishing_lab run --host 127.0.0.1
```

În PowerShell, folosește `py -m venv .venv` și `.\.venv\Scripts\Activate.ps1`, apoi aceleași comenzi cu `python`. Deschide [aplicația locală](http://127.0.0.1:5000).

### Pornire cu baza de date distribuită

`data/demo.sqlite3` este copia bazei incluse în proiect, cu conturile, campaniile și rezultatele de la momentul exportului. Într-o clonă nouă, instalează dependențele ca mai sus. În loc de `init-demo`, copiază baza înainte de prima pornire:

```bash
mkdir -p instance
cp -n data/demo.sqlite3 instance/demo.sqlite3
```

În PowerShell:

```powershell
New-Item -ItemType Directory -Force instance | Out-Null
if (-not (Test-Path instance/demo.sqlite3)) {
    Copy-Item data/demo.sqlite3 instance/demo.sqlite3
}
```

Pornește apoi Flask cu comanda de mai sus. Fiecare instalare salvează activitatea nouă în propria bază din `instance/`.

### Modelul AI

Într-un alt terminal, pornește Ollama cu `ollama serve` dacă aplicația Ollama nu rulează deja. Apoi descarcă modelul o singură dată:

```bash
ollama pull qwen2.5:1.5b
```

Flask apelează API-ul Ollama pe `127.0.0.1:11434`. Pentru un alt port sau model local compatibil, setează `OLLAMA_PORT` sau `OLLAMA_MODEL` în terminalul Flask. Prima generare poate dura mai mult deoarece modelul trebuie încărcat. Bootstrap, iconurile și fontul Instrument Sans sunt incluse local. După instalarea dependențelor și a modelului, fluxul funcționează offline. [Documentația formatului structurat Ollama](https://docs.ollama.com/capabilities/structured-outputs)

Dacă ai arhiva `vigilia-ollama-model.zip` din pagina **Releases**, extrage-o în rădăcina proiectului. Arhiva pune modelul în `instance/ollama/models`. Oprește instanța Ollama deja pornită, apoi pornește Ollama cu acel folder în terminalul dedicat:

```bash
OLLAMA_MODELS="$PWD/instance/ollama/models" ollama serve
```

În PowerShell:

```powershell
$env:OLLAMA_MODELS = Join-Path (Get-Location) 'instance/ollama/models'
ollama serve
```

### Repornirea copiei Ollama din proiect

Dacă ai binarul și modelul instalate în `instance/ollama` pe Linux sau WSL, rulează din directorul proiectului, într-un terminal dedicat:

```bash
CUDA_VISIBLE_DEVICES=-1 OLLAMA_LLM_LIBRARY=cpu OLLAMA_NUM_PARALLEL=1 \
  OLLAMA_HOST=127.0.0.1:11435 OLLAMA_MODELS="$PWD/instance/ollama/models" \
  ./instance/ollama/bin/ollama serve
```

Lasă terminalul Ollama deschis. În celălalt terminal, pornește Flask cu `OLLAMA_PORT=11435 .venv/bin/python -m flask --app phishing_lab run --host 127.0.0.1`. Portul din comanda Flask trebuie să coincidă cu cel din `OLLAMA_HOST`.

### Datele aplicației

Baza de date se păstrează în `instance/demo.sqlite3`. La pornire, aplicația creează tabelele de înscriere și recuperare în bazele deja existente. Comanda `init-demo` poate fi rulată din nou și păstrează datele existente. Pentru o demonstrație de la zero, oprește Flask, mută fișierul bazei într-un loc de rezervă și rulează din nou `init-demo`.

## Conturi demonstrative

| Companie | Rol | E-mail | Parolă |
| --- | --- | --- | --- |
| Atelier Aurora | Administrator | `admin@aurora.test` | `DemoAdmin!2026` |
| Atelier Aurora | Angajat | `ioana@aurora.test` | `DemoAngajat!2026` |
| Atelier Aurora | Angajat | `ana@aurora.test` | `DemoAngajat!2026` |
| Studio Orizont | Administrator | `admin@orizont.test` | `DemoAdmin!2026` |
| Studio Orizont | Angajat | `dan@orizont.test` | `DemoAngajat!2026` |

## Înscrierea și parola angajatului

1. Intră ca administrator și deschide **Utilizatori → Generează cod de înscriere**. Copiază codul și transmite-l angajaților companiei. Este valabil 24 de ore și poate fi refolosit în acest interval. Administratorul îl poate înlocui sau revoca.
2. Într-o fereastră privată, deschide pagina de autentificare și alege **Creează cont de angajat**. Introdu numele, o adresă disponibilă din domeniul companiei, codul și parola aleasă. Pentru Atelier Aurora, poți folosi de exemplu `student@aurora.test`.
3. Salvează codul personal de recuperare afișat la înscriere, apoi deschide inboxul. Angajații demonstrativi care aveau deja cont își pot genera codul din **Contul meu**, confirmând parola curentă.

Din **Contul meu**, angajatul își schimbă parola confirmând parola curentă. Dacă a uitat-o, alege **Ai uitat parola?**, completează adresa și codul personal, apoi stabilește noua parolă. După recuperare, salvează codul nou și autentifică-te din nou. Administratorul activează sau dezactivează conturile.

## Instruirea angajaților

În **Instruire**, parcursul are cinci capitole pe carduri: **Inginerie Socială**, **Autentificare și Parole**, **Igiena Cibernetică și AI**, **Securitate Fizică** și **Raportarea Incidentelor**. Lecțiile preiau subiectele și recomandările din materialul „Security Awareness” furnizat. De pe ultimul card, **Începe quiz-ul** deschide o pagină separată cu zece întrebări. După trimitere, angajatul vede punctajul și explicațiile. Scenariul **Wi-Fi la cafenea** face parte din **Igiena Cibernetică și AI**. Rezultatele vechi păstrează titlul lecției urmate și sunt disponibile în istoric. [FTC · Wi-Fi public](https://consumer.ftc.gov/articles/are-public-wi-fi-networks-safe-what-you-need-know)

În **Utilizatori → Istoric**, administratorul poate vedea când angajatul a primit mesajele, a deschis linkurile, a raportat sau a confirmat. Pagina arată și ultimul punctaj pe modul, împreună cu încercările la chestionare, de la cea mai recentă. Pentru activitatea de dinaintea istoricului, este disponibil ultimul punctaj salvat pe modul.

Recomandările despre conturi, date și răspunsul la incidente urmează procedurile aprobate de organizație. [NIST · Autentificare](https://pages.nist.gov/800-63-4/sp800-63b.html) · [NIST · Igienizarea mediilor de stocare](https://csrc.nist.gov/pubs/sp/800/88/r2/final) · [NCSC · Utilizarea modelelor AI](https://www.ncsc.gov.uk/blog-post/chatgpt-and-large-language-models-whats-the-risk) · [CISA · Răspuns la ransomware](https://www.cisa.gov/stopransomware/ransomware-guide)

În inbox, exercițiile asociază fiecărui mesaj un formular cu opțiuni fictive și feedback despre verificarea printr-un canal cunoscut. Pentru un mesaj real, tratează o cerere neașteptată de informații sau presiunea de a acționa rapid ca motive de verificare. Intră în aplicația folosită de obicei sau contactează echipa printr-un canal cunoscut. Dacă ai interacționat deja cu un mesaj suspect, anunță echipa IT și spune ce acțiuni ai făcut. [Ghidul FTC](https://consumer.ftc.gov/articles/how-recognize-avoid-phishing-scams) · [Ghidul NCSC pentru organizații](https://www.ncsc.gov.uk/guidance/phishing)

## Raportul de instruire

Din **Panou de control → Raport de instruire**, administratorul alege perioada și descarcă evidența CSV sau salvează raportul ca PDF din dialogul de tipărire. Raportul include angajatul, modulul, data, punctajul și canalul fiecărei încercări din companie. Evidența documentează instruirea înregistrată pentru audit. [ISO/IEC 27001:2022](https://www.iso.org/standard/27001) · [GDPR, art. 39](https://eur-lex.europa.eu/eli/reg/2016/679/oj) · [NIS2, art. 20–21](https://eur-lex.europa.eu/eli/dir/2022/2555/oj)

## Flux complet de demonstrație

1. Intră ca administrator Atelier Aurora. În **Campanii**, alege o **Temă predefinită** sau deschide **Descrie propriul scenariu**. Pentru o propunere personalizată, descrie situația și tonul dorit, apoi apasă **Generează din descriere**.
2. Verifică textul și cele două semnale de avertizare. Bifează confirmarea și apasă **Aprobă scenariul**. Biblioteca conține și trei scenarii demonstrative aprobate pe care le poți folosi direct.
3. Creează o campanie cu scenariul aprobat și apasă **Pornește** în lista de campanii. Poți folosi filtrele **Schițe** și **Lansate** pentru a verifica starea campaniei. Exercițiul apare în inboxurile angajaților activi din Atelier Aurora.
4. Deconectează-te și intră ca `ioana@aurora.test`. În **Rezultatele mele** vei vedea inițial **Istoric insuficient**. Deschide noul mesaj în **Inbox** și verifică numele și adresa expeditorului. Pentru a testa raportarea, apasă **Raportează**. Într-un alt mesaj, urmează linkul intern, selectează valorile fictive din formular și apasă **Confirmă detaliile**. Exercițiul afișează feedbackul și închide raportarea. Parcurge apoi capitolul **Inginerie Socială**.
5. Intră din nou ca administrator și deschide **Panou de control → Raport de instruire**. Verifică punctajul Ioanei și exportă evidența în CSV sau PDF. Pentru a verifica separarea datelor, intră ca administrator Studio Orizont.

## Cele două componente AI

- **Generarea scenariilor** folosește Qwen prin API-ul local Ollama. Modelul primește o temă predefinită sau descrierea liberă a situației, împreună cu un expeditor fictiv. Răspunsul structurat este validat și salvat în așteptarea aprobării. Dacă validarea eșuează sau serviciul este indisponibil, formularul de descriere păstrează textul pentru o nouă încercare.
- **Scorul de risc** folosește regresie logistică scikit-learn, antrenată pe 2.400 de exemple sintetice și evaluată pe alte 600. Estimează accesarea unei simulări viitoare pe baza reacțiilor anterioare și a rezultatelor de instruire. Scorul se actualizează la accesarea unui link, la raportare sau după un chestionar. Pentru utilizatorii fără reacții în inbox apare **Istoric insuficient**. Rezultatele se interpretează în contextul exercițiului demonstrativ.

## Teste

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m flask --app phishing_lab eval-risk
```

Suita implicită testează integrarea API-ului LLM cu un răspuns HTTP controlat. Pentru a rula și testele Ollama pe modelul instalat, inclusiv generarea din descriere:

```bash
RUN_LIVE_LLM=1 python -m pytest -q
```

În PowerShell, setează mai întâi `$env:RUN_LIVE_LLM = "1"`, apoi rulează `python -m pytest -q`. Testele folosesc o bază SQLite temporară.

- [Arhitectură și model de date](docs/arhitectura.md)
- [Planificare, CPM, Gantt și KPI](docs/planificare.md)
- [Rezultatele testelor de acceptare](docs/teste-acceptare.md)
