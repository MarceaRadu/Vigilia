# Arhitectura aplicației Vigilia

Aplicația rulează local pe Flask și servește HTML randat în Jinja, CSS și Bootstrap. Întreaga stare este stocată în SQLite, prin SQLAlchemy. Când administratorul cere o generare, Flask trimite prin loopback tema aleasă sau descrierea liberă către API-ul Ollama. Modelul logistic se antrenează în procesul Flask la prima utilizare, pe aceleași date sintetice reproductibile.

| Componentă | Responsabilitate |
| --- | --- |
| `__init__.py`, `extensions.py` | Factory Flask, configurarea sesiunii, CSRF, SQLite și antetele HTTP |
| `auth.py`, `accounts.py`, `access.py` | Autentificare, înscriere, parole, coduri de recuperare și reguli de acces |
| `admin.py`, `reporting.py` | Înscrierea în companie, starea conturilor, aprobarea, campaniile și agregarea raportului |
| `employee.py`, `training_content.py` | Inbox, reacții, lecții, chestionare și rezultate proprii |
| `mail_content.py` | Profiluri fictive, paragrafe de context, formulare demonstrative și feedback de verificare |
| `scenarios.py`, `risk.py` | API Ollama, validarea generării, antrenarea și evaluarea regresiei logistice |
| `models.py`, `seed.py` | Schema, restricțiile relaționale și datele inițiale |

## Model de date

| Tabel | Atribute și relații |
| --- | --- |
| `companies` | ID și nume unic |
| `users` | Companie, nume, e-mail unic, hash de parolă, rol, stare și versiune de sesiune |
| `company_enrollments` | Un cod de înscriere per companie, cu hash, domeniu și expirare |
| `employee_recovery` | Hash-ul codului personal de recuperare al angajatului |
| `scenarios` | Companie, temă, titlu, conținut, semnale, sursă, stare și momentul aprobării |
| `campaigns` | Companie, scenariu, titlu, stare, momentul creării și al lansării |
| `simulation_results` | Companie, campanie, utilizator și momentele livrării, accesării, raportării și confirmării cu date de test. Cheia primară este perechea campanie–utilizator |
| `training_modules` | Titlu, rezumat, capitole cu exemple și întrebări cu variante, răspuns corect și explicație |
| `training_results` | Utilizator, modul, ultimul punctaj și momentul finalizării. Cheia este perechea utilizator–modul |
| `training_attempts` | Utilizator, modul, punctaj, canal și momentul fiecărei trimiteri valide |
| `risk_scores` | Un scor curent pentru fiecare utilizator eligibil, cu dată și versiunea modelului |

Campaniile și livrările au chei externe compuse care includ compania. Rezultatele la instruire și scorurile aparțin unui utilizator și se accesează prin acesta. Rutele angajaților restrâng rezultatele de simulare la compania și utilizatorul din sesiune.

## Acces și fluxuri

- Flask-Login citește rolul și compania din contul curent. Angajatul se înscrie cu adresa demonstrativă și codul temporar configurat de administrator. Backendul stabilește compania și rolul. Administratorul activează sau dezactivează conturile din propria companie.
- Angajatul schimbă parola cu confirmarea parolei curente sau o recuperează cu un cod personal. Recuperarea consumă codul și emite altul în aceeași tranzacție cu schimbarea parolei. Schimbarea, recuperarea și dezactivarea invalidează sesiunile anterioare. Codurile sunt generate aleatoriu, afișate la emitere și salvate ca hash-uri. [Ghidul OWASP pentru recuperarea parolei](https://cheatsheetseries.owasp.org/cheatsheets/Forgot_Password_Cheat_Sheet.html)
- Formularele care schimbă datele folosesc CSRF. Parolele sunt hash-uite cu Werkzeug. Interfața redă textul cu escapare Jinja și încarcă active locale. Serverul demonstrativ folosește loopback și adrese de cont cu domeniul fictiv `.test`.
- Generarea acceptă o temă predefinită sau o descriere de 15–600 de caractere. Aplicația trimite informațiile scenariului la Ollama și validează structura, lungimile, textul și semnalele. Scenariul trece din **De verificat** în **Aprobat** după confirmarea administratorului. Inboxul afișează textul scenariului, profilul fictiv al expeditorului și o acțiune care deschide pagina internă de simulare.
- Lansarea schimbă starea campaniei și creează livrările pentru angajații activi într-o singură tranzacție. Dacă nu există destinatari, campania rămâne schiță. Citirea mesajului păstrează starea livrării. Prima accesare, raportarea și confirmarea cu date demonstrative au marcaje distincte. Raportarea și confirmarea se exclud reciproc prin condițiile actualizării în baza de date. Formularul acceptă doar identificatorii opțiunilor fictive stabilite pentru temă. Confirmarea salvează marcajul de timp al acțiunii.
- La pornire, aplicația sincronizează cele cinci capitole ale parcursului curent. Rezultatele versiunilor anterioare sunt vizibile în istoric și în raport. Un buton pe ultimul card deschide pagina separată a quiz-ului cu zece întrebări. O trimitere validă adaugă o încercare și actualizează ultimul rezultat în aceeași tranzacție.
- Din **Utilizatori**, administratorul poate consulta activitatea la simulări și la instruire a fiecărui angajat din propria companie, inclusiv pentru conturile dezactivate.
- Raportul de instruire filtrează încercările companiei pe date locale și exportă aceeași selecție în CSV sau în format pregătit pentru tipărire și PDF.

## Indicatori și scor

Ratele de accesare și raportare împart numărul de livrări cu acțiunea respectivă la totalul livrărilor companiei. Fiecare livrare poate contribui o dată la fiecare rată. Rata finalizării instruirii împarte numărul de perechi angajat–modul finalizate la numărul de conturi de angajat înmulțit cu numărul de module. Rezultatele conturilor dezactivate rămân vizibile în raport, cu starea contului indicată.

Regresia logistică folosește rata accesărilor și a raportărilor din simulările în care angajatul a înregistrat cel puțin o reacție. A treia variabilă este media ultimelor punctaje ale angajatului, cu valoare neutră de 50% dacă acesta nu a completat niciun modul. În lipsa unei reacții anterioare, interfața afișează **Istoric insuficient**. Predicția de accesare se afișează ca întreg pe scara 0–100. Acțiunile din laborator oferă indicatori de instruire pentru prototip. Validarea statistică se limitează la exemplele sintetice.
