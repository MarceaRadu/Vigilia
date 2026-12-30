from .extensions import db
from .models import TrainingModule


def card(title, context, action, **visual):
    return {"title": title, "paragraphs": [context], "action": action, **visual}


def question(text, options, answer, explanation):
    return {"text": text, "options": options, "answer": answer, "explanation": explanation}


# IDs 1–4 belong to the previous curriculum and remain in the database with their results.
MODULES = (
    {
        "id": 5,
        "title": "Inginerie Socială",
        "summary": "Recunoaște cererile suspecte prin e-mail, SMS, la telefon sau în persoană.",
        "content": [
            card(
                "Phishing prin e-mail",
                "Un mesaj de phishing poate imita furnizori, bănci sau servicii de curierat. Semnalele pot fi în adresa expeditorului, în destinația linkului sau într-un atașament neașteptat.",
                "Verifică adresa completă și destinația înainte de clic. Pentru o solicitare neașteptată, folosește un canal cunoscut. Evită atașamentele neverificate și cererile de activare a macrocomenzilor.",
                mail_preview={
                    "subject": "Actualizare program intern",
                    "sender": "Echipa HR",
                    "address": "hr@auroraa.test",
                    "body": "Programul pentru săptămâna viitoare a fost actualizat.",
                    "known_domain": "aurora.test",
                },
            ),
            card(
                "Spear Phishing și frauda CEO",
                "Phishingul țintit poate include numele managerului sau un proiect real. O cerere aparent venită de la conducere poate solicita o plată urgentă, vouchere sau schimbarea unui IBAN.",
                "Păstrează procedura obișnuită de aprobare. Confirmă solicitarea la un număr verificat sau într-o conversație nouă cu adresa din agenda companiei.",
            ),
            card(
                "Vishing prin telefon",
                "Un apelant se poate prezenta ca reprezentant IT, HR sau al băncii. O voce familiară sau numărul afișat nu sunt o confirmare suficientă a identității.",
                "Încheie apelul când ți se cer parole, coduri sau acces de la distanță. Sună apoi la numărul din directorul oficial și verifică solicitarea.",
            ),
            card(
                "Smishing prin SMS",
                "Un SMS neașteptat despre un colet sau o alertă bancară poate conține un link scurt. Pe telefon, adresa completă poate fi greu de văzut.",
                "Verifică livrarea în aplicația sau pe site-ul oficial al curierului. Pentru alerte bancare, deschide aplicația cunoscută. Instalează aplicații din sursele aprobate.",
            ),
            card(
                "Pretexting și identități false",
                "Un terț prezentat ca partener al companiei poate invoca actualizarea unui dosar și solicita liste de angajați, date salariale ori liste de clienți.",
                "Confirmă identitatea și scopul cererii printr-un canal cunoscut. Verifică dacă destinatarul are drept de acces și urmează procedura de aprobare înaintea oricărui transfer.",
            ),
            card(
                "Baiting sau momeala",
                "Un dispozitiv USB găsit la recepție sau o ofertă neașteptată de software gratuit pot profita de curiozitate. Conectarea unui dispozitiv necunoscut expune echipamentul de lucru.",
                "Predă dispozitivul echipei IT fără să îl conectezi. Descarcă software-ul din portalul intern sau dintr-o sursă aprobată.",
            ),
            card(
                "Psihologia manipulării",
                "Urgența te împinge să decizi repede. Frica și autoritatea pot face o cerere să pară obligatorie, iar rutina te poate face să deschizi automat ceva familiar.",
                "Fă o pauză când ți se cere să acționezi sub presiune. Verifică dacă solicitarea urmează procedura obișnuită și consultă un coleg sau echipa de securitate.",
            ),
        ],
        "questions": [
            question("Un manager îți cere prin e-mail să schimbi urgent IBAN-ul unui furnizor. Ce faci?", [
                "Schimb IBAN-ul dacă semnătura arată familiar", "Confirm la un număr cunoscut și urmez procedura de aprobare", "Confirm răspunzând la mesajul primit",
            ], 1, "Verificarea printr-un canal independent și aprobarea obișnuită sunt importante pentru solicitările de plată."),
            question("Un apelant de la suport cere un cod MFA ca să te identifice. Ce faci?", [
                "Închei apelul și contactez suportul prin directorul companiei", "Citesc codul dacă recunosc vocea", "Trimit codul în scris ca să evit o eroare",
            ], 0, "Codul confirmă accesul la cont. Verifică solicitarea prin canalul oficial."),
            question("Primești un SMS cu un link scurt despre un colet pe care îl aștepți. Cum verifici?", [
                "Deschid linkul și mă uit la siglă", "Redirecționez SMS-ul ca să îl verifice un coleg", "Verific expedierea în aplicația sau pe site-ul oficial al curierului",
            ], 2, "Poți verifica livrarea folosind canalul oficial pe care îl cunoști deja."),
            question("Găsești un stick USB etichetat, dar nu știi cui îi aparține. Ce faci?", [
                "Îl conectez pe un calculator de rezervă", "Îl predau echipei IT fără să îl conectez", "Îl deschid doar dacă fișierele par obișnuite",
            ], 1, "Predarea către IT permite verificarea fără a expune echipamentele angajaților."),
            question("Mesajul afișează «Echipa HR», dar adresa completă are un domeniu necunoscut. Ce verifici?", [
                "Dacă fontul semnăturii arată ca de obicei", "Dacă scrisoarea are o siglă bine desenată", "Adresa din agenda internă și solicitarea, printr-un canal cunoscut",
            ], 2, "Numele afișat poate imita o persoană. Confirmă identitatea și scopul solicitării separat."),
            question("Un document pe care nu îl așteptai cere activarea macrocomenzilor. Ce faci?", [
                "Las macrocomenzile dezactivate și verific documentul cu expeditorul printr-un canal cunoscut", "Activez macrocomenzile după ce citesc titlul", "Îl trimit unui coleg să îl deschidă în locul meu",
            ], 0, "Verificarea printr-un canal cunoscut este pasul potrivit înainte de a deschide un document neașteptat."),
            question("Un presupus partener cere lista de angajați pentru actualizarea dosarelor. Care este primul pas?", [
                "Trimit lista dacă mesajul cunoaște numele firmei", "Verific identitatea, scopul și dreptul de acces înainte de a transmite date", "Trimit o parte din listă ca să confirm colaborarea",
            ], 1, "Un pretext poate părea familiar. Datele se transmit numai după verificarea solicitării și a autorizării."),
            question("Un mesaj menționează un proiect real și cere acces la documentele lui. Ce concluzie tragi?", [
                "Cunoașterea proiectului confirmă identitatea", "Un proiect real face inutilă verificarea permisiunilor", "Detaliul poate face parte dintr-o solicitare țintită, așa că verific separat",
            ], 2, "Un mesaj țintit poate folosi detalii reale. Verifică expeditorul și dreptul de acces la documente."),
            question("O ofertă neașteptată promite gratuit un program de care ai nevoie. Unde cauți o copie pentru lucru?", [
                "În catalogul intern sau într-o sursă aprobată de companie", "În primul link din ofertă, dacă site-ul arată îngrijit", "Pe un site recomandat într-un comentariu anonim",
            ], 0, "Distribuția printr-un canal aprobat reduce riscul de a instala software dintr-o sursă necunoscută."),
            question("Un mesaj insistă să acționezi imediat pentru a evita o consecință profesională. Ce reacție ajută?", [
                "Acționez repede, apoi cer confirmarea", "Fac o pauză și verific cererea prin procedura obișnuită", "Urmez instrucțiunile dacă mesajul invocă un superior",
            ], 1, "Pauza îți dă timp să verifici cererea, înainte ca urgența sau autoritatea invocată să decidă în locul tău."),
        ],
    },
    {
        "id": 6,
        "title": "Autentificare și Parole",
        "summary": "Protejează conturile cu parole unice, un seif aprobat și autentificare multifactor.",
        "content": [
            card(
                "Fraze de acces (passphrases)",
                "O frază de acces lungă, formată din mai multe cuvinte alese aleatoriu, poate fi mai ușor de reținut decât o parolă scurtă cu multe simboluri.",
                "Respectă politica de lungime a organizației. Folosește o frază unică, fără detalii personale sau expresii cunoscute, ori lasă managerul de parole să genereze parola.",
            ),
            card(
                "Reutilizarea parolelor și credential stuffing",
                "Dacă aceeași parolă a fost folosită la serviciu și pe un site personal, compromiterea acelui site poate pune în pericol și contul de lucru.",
                "Folosește câte o parolă unică pentru fiecare serviciu. Dacă o parolă reutilizată a fost expusă, schimb-o în toate conturile afectate și anunță IT când este implicat un cont de serviciu.",
            ),
            card(
                "Reacția la o breșă de securitate",
                "Un furnizor poate anunța o breșă chiar dacă ți-ai folosit contul în siguranță. O notificare de breșă poate fi și imitată într-un mesaj de phishing.",
                "Verifică anunțul dintr-o sursă oficială deschisă separat. Schimbă parola contului afectat dacă există indicii că a fost compromisă și urmează instrucțiunile IT pentru conturile de lucru.",
            ),
            card(
                "Managerul de parole",
                "Un manager de parole aprobat poate genera și stoca parole distincte. Un fișier obișnuit sau o notiță pe monitor nu oferă protecția unui seif de parole.",
                "Folosește seiful aprobat de organizație. Protejează contul seifului cu o frază unică și MFA, conform configurării disponibile.",
            ),
            card(
                "Conectarea unică (SSO)",
                "SSO îți permite să accesezi mai multe servicii de lucru cu același cont de companie. Compromiterea acestui cont poate afecta și aplicațiile la care ai acces prin el.",
                "Protejează contul SSO cu metodele aprobate de companie. Când vezi o solicitare neașteptată de conectare, deschide aplicația din portalul cunoscut.",
            ),
            card(
                "MFA și biometrie",
                "Autentificarea multifactor combină factori diferiți. Pe un dispozitiv aprobat, amprenta sau recunoașterea facială poate debloca un autentificator local.",
                "Activează metoda MFA aprobată, de preferat una rezistentă la phishing dacă este disponibilă. Respinge și raportează notificările de conectare pe care nu le-ai inițiat.",
            ),
        ],
        "questions": [
            question("Ce alegi când îți creezi un cont nou de lucru?", [
                "O parolă unică, generată cu managerul aprobat", "Parola de acasă cu un simbol în plus", "Aceeași parolă ca în altă aplicație de lucru",
            ], 0, "Unicitatea limitează impactul expunerii datelor dintr-un alt serviciu."),
            question("Primești o notificare MFA, dar nu te conectezi în acel moment. Ce faci?", [
                "O aprob după ce verific numele aplicației", "O aprob și schimb parola mai târziu", "O resping și o raportez conform procedurii",
            ], 2, "O confirmare neinițiată de tine ar putea aproba conectarea altei persoane."),
            question("O platformă anunță o posibilă breșă. De unde începi verificarea?", [
                "Din sursa oficială, deschisă separat", "Din butonul de schimbare a parolei dintr-un mesaj neașteptat", "De la un site necunoscut care solicită parola actuală",
            ], 0, "Deschide separat canalul oficial, apoi urmează procedura de recuperare."),
            question("De ce merită protejat în mod special contul SSO?", [
                "Este folosit doar pentru adresa de e-mail", "Poate oferi acces la mai multe servicii ale companiei", "Înlocuiește nevoia de autentificare multifactor",
            ], 1, "SSO centralizează conectarea. Un incident afectează aplicațiile accesibile prin acel cont."),
            question("Ce face potrivită o frază de acces pentru un cont de serviciu?", [
                "Conține un nume de familie ușor de ghicit", "Este aceeași frază ca la alt serviciu, cu o cifră la final", "Este lungă, unică și respectă politica organizației",
            ], 2, "O frază lungă și unică evită dependența de parole scurte sau reutilizate."),
            question("Ai reutilizat la serviciu parola unui magazin care a suferit o breșă. Ce faci?", [
                "Schimb parola în conturile afectate și anunț IT despre contul de lucru", "Schimb doar parola magazinului", "Aștept să apară un mesaj despre o conectare suspectă",
            ], 0, "Expunerea unei parole reutilizate poate afecta toate conturile care o folosesc."),
            question("Unde păstrezi parolele distincte pentru aplicațiile de lucru?", [
                "Într-o foaie de calcul partajată cu echipa", "În managerul de parole aprobat de organizație", "În notițele nesecurizate de pe telefon",
            ], 1, "Un seif aprobat oferă un loc dedicat pentru generarea și stocarea parolelor."),
            question("Un link extern deschide o pagină care seamănă cu portalul SSO. Ce faci?", [
                "Mă conectez dacă aspectul este același", "Introduc doar adresa, ca să verific portalul", "Închid pagina și pornesc din portalul de lucru pe care îl cunosc",
            ], 2, "Deschiderea aplicației printr-o cale de încredere evită să te bazezi doar pe aspectul paginii."),
            question("Ce rol poate avea amprenta pe un dispozitiv aprobat?", [
                "Poate debloca autentificatorul local", "Confirmă orice cerere MFA sosită pe telefon", "Înlocuiește controlul accesului la toate conturile",
            ], 0, "Biometria poate fi folosită local pentru a activa un autentificator configurat de organizație."),
            question("Cum protejezi contul managerului de parole?", [
                "Îi dai aceeași parolă ca portalului de lucru", "Folosești o frază unică și metoda MFA disponibilă și aprobată", "Dezactivezi al doilea factor fiindcă seiful conține parole unice",
            ], 1, "Contul seifului are nevoie de propria frază de acces și de protecțiile aprobate de organizație."),
        ],
    },
    {
        "id": 7,
        "title": "Igiena Cibernetică și AI",
        "summary": "Alege instrumentele potrivite pentru datele de lucru și întreține dispozitivele în siguranță.",
        "content": [
            card(
                "Clasificarea datelor",
                "O broșură publicată, o politică internă și un tabel salarial au cerințe diferite. Clasificarea stabilește cine poate primi datele și pe ce canal.",
                "Verifică eticheta înainte de a distribui un document. Pentru date interne sau confidențiale, urmează regulile firmei privind accesul, aprobarea și transferul.",
                matrix=[
                    ("Publice", "Materiale aprobate pentru publicare, cum ar fi o broșură."),
                    ("Interne", "Documente de lucru distribuite pe canalele aprobate."),
                    ("Confidențiale", "Contracte, salarii sau date de clienți, cu acces limitat."),
                ],
            ),
            card(
                "Matricea AI Public, Enterprise și Local",
                "Politica organizației stabilește ce date poți introduce într-un instrument AI. Verifică produsul, spațiul de lucru și configurarea înainte de utilizare.",
                "Dacă instrumentul sau clasificarea datelor sunt neclare, folosește materiale publice ori sintetice și cere confirmarea echipei responsabile.",
                matrix=[
                    ("AI public", "Idei generale și texte publice. Păstrează contractele, codul intern și datele personale în canalele aprobate."),
                    ("AI Enterprise", "Folosește doar serviciul contractat și tipurile de date pe care organizația le-a aprobat. Verifică permisiunile și retenția."),
                    ("AI local", "Procesarea poate avea loc pe dispozitiv. Contează configurarea, logurile, extensiile, accesul și clasificarea permisă."),
                ],
            ),
            card(
                "Shadow IT și conturile personale",
                "Un cont personal de transfer sau stocare poate ocoli regulile de acces, backup și audit ale organizației, chiar dacă îl folosești numai ca să termini o sarcină.",
                "Ține documentele de lucru în aplicațiile aprobate. Dacă nu poți colabora acolo, cere echipei IT o cale potrivită.",
            ),
            card(
                "Backup și regula 3-2-1",
                "Un document salvat doar pe laptop se poate pierde dacă echipamentul este furat, se defectează sau este afectat de ransomware. Backupul trebuie să permită recuperarea datelor.",
                "Salvează documentele în spațiul gestionat de companie. Regula 3-2-1 înseamnă trei copii în total, pe două tipuri de suport, dintre care una într-o locație separată. Echipa IT gestionează protecția copiilor și testează restaurarea.",
            ),
            card(
                "Ștergerea sigură și wipe",
                "Golirea coșului de reciclare nu este o procedură de igienizare a unui mediu de stocare. Metoda potrivită depinde de dispozitiv și de sensibilitatea datelor.",
                "Predă unitatea sau dispozitivul la IT pentru igienizare aprobată, înainte de reutilizare sau eliminare. Respectă perioada de păstrare și orice instrucțiuni legate de un incident.",
            ),
            card(
                "Patching și extensii de browser",
                "Actualizările remediază vulnerabilități, iar unele extensii pot citi sau modifica informațiile de pe paginile vizitate, în funcție de permisiunile acordate.",
                "Aplică actualizările și repornește când cere politica IT. Instalează extensii numai din surse aprobate și verifică permisiunile pe care le cer.",
            ),
            card(
                "Wi-Fi la cafenea",
                "Ai deschis laptopul într-o cafenea și vezi două rețele cu nume aproape identice. Pentru informațiile de lucru ai nevoie de o conexiune permisă de organizație.",
                "Confirmă numele rețelei cu personalul cafenelei. Pentru lucru folosește conexiunea aprobată, de exemplu date mobile dacă politica permite. Dacă browserul afișează un avertisment despre site, oprește-te și verifică prin canalul cunoscut.",
            ),
        ],
        "questions": [
            question("Vrei să rezumi un contract confidențial cu AI. Ce verifici mai întâi?", [
                "Dacă instrumentul are o versiune plătită", "Dacă politica aprobă serviciul, configurarea și categoria de date", "Dacă îl folosesc colegii din alte departamente",
            ], 1, "Decizia depinde de configurația aprobată și de clasificarea informațiilor."),
            question("Unde salvezi documentul de lucru la care ai lucrat toată ziua?", [
                "Doar pe desktopul laptopului", "În contul personal de cloud", "În spațiul companiei, unde este acoperit de backup",
            ], 2, "Spațiul gestionat permite aplicarea politicii de backup și recuperare."),
            question("Trebuie să predai spre reutilizare un laptop cu date confidențiale. Ce faci?", [
                "Îl predau la IT pentru igienizarea potrivită", "Golesc coșul de reciclare", "Arunc dispozitivul la deșeuri electrice",
            ], 0, "Echipa IT alege metoda de igienizare în funcție de mediu, sensibilitate și politica organizației."),
            question("Apar două rețele cu nume asemănătoare la cafenea. Ce faci înainte să te conectezi?", [
                "Aleg rețeaua cu semnal mai puternic", "Confirm numele cu personalul și folosesc pentru lucru conexiunea aprobată", "Aleg rețeaua care are «oficial» în nume",
            ], 1, "Numele rețelei se verifică separat, iar informațiile de serviciu se accesează prin conexiunile aprobate."),
            question("Care document este clasificat ca public în exemplul din lecție?", [
                "O broșură aprobată pentru publicare", "Un tabel cu salariile echipei", "O copie de lucru a unui contract cu un client",
            ], 0, "Clasificarea publică se aplică materialelor aprobate pentru distribuție publică."),
            question("Un model AI rulează local pe laptop. Ce criteriu rămâne important înainte de a-i da date interne?", [
                "Cât de repede răspunde modelul", "Dacă sigla lui apare în catalogul public", "Ce date aprobă organizația și cum sunt configurate accesul și logurile",
            ], 2, "Rularea locală nu schimbă clasificarea datelor și nu elimină nevoia de a verifica setările."),
            question("Nu poți partaja un document prin aplicația aprobată. Ce faci în loc să folosești contul personal?", [
                "Îl pun într-un cloud personal și îl șterg mai târziu", "Cer IT-ului o metodă de colaborare aprobată", "Îl trimit printr-o aplicație personală de mesagerie",
            ], 1, "Canalele aprobate permit aplicarea regulilor privind accesul și păstrarea datelor."),
            question("Care descriere corespunde regulii de backup 3-2-1?", [
                "Trei copii pe același dispozitiv", "Trei copii pe două tipuri de suport, dintre care una într-o locație separată", "Două copii în aceeași locație, rotite o dată pe lună",
            ], 1, "Distribuirea copiilor pe suporturi și în locații distincte reduce riscul pierderii lor simultane."),
            question("O extensie neaprobată cere acces la toate paginile vizitate. Cum procedezi?", [
                "O instalez dacă recenziile sunt bune", "O instalez doar pentru câteva minute", "Verific aprobarea și permisiunile înainte de instalare",
            ], 2, "O extensie poate accesa date de pe pagini în limita permisiunilor acordate."),
            question("IT îți comunică faptul că o actualizare de securitate necesită repornirea laptopului. Ce faci?", [
                "Salvez ce lucrez și repornesc la momentul indicat", "Dezactivez notificările despre repornire", "Amân repornirea până când apare un semn de infectare",
            ], 0, "Repornirea la momentul stabilit permite finalizarea actualizării conform politicii IT."),
        ],
    },
    {
        "id": 8,
        "title": "Securitate Fizică",
        "summary": "Protejează biroul, ecranul, accesul în sediu și echipamentele folosite în călătorii.",
        "content": [
            card(
                "Clean Desk · birou curat",
                "Documentele, notițele sau mediile USB lăsate la vedere pot expune informații unor persoane fără drept de acces.",
                "Închide documentele confidențiale și mediile de stocare într-un loc securizat. Șterge tabla după o ședință sensibilă și folosește seiful aprobat pentru parole.",
            ),
            card(
                "Clean Screen · ecran curat",
                "Un laptop deblocat și nesupravegheat poate permite citirea datelor sau efectuarea de acțiuni din contul tău.",
                "Blochează ecranul ori de câte ori te ridici. Pe Windows poți folosi Windows + L, iar pe macOS Control + Command + Q.",
            ),
            card(
                "Tailgating la intrare",
                "Tailgating înseamnă că o persoană intră într-o zonă cu acces controlat în urma unui angajat, fără verificarea propriei autorizări.",
                "Roagă politicos persoana să folosească propria cartelă sau îndrum-o către recepție. Urmează procedura sediului dacă accesul rămâne neclar.",
            ),
            card(
                "Înregistrarea și escortarea vizitatorilor",
                "Un curier, un candidat sau un tehnician extern poate avea un motiv legitim să intre în sediu. Accesul în zonele de lucru se acordă după verificare.",
                "Îndrumă vizitatorii către recepție pentru înregistrare și ecuson. Asigură escorta prevăzută de procedură. Semnalează recepției sau securității un vizitator neînsoțit.",
            ),
            card(
                "Distrugerea documentelor și a echipamentelor",
                "Hârtia aruncată la gunoi și echipamentele scoase din uz pot conține încă date de lucru. Un dispozitiv defect poate avea un mediu de stocare funcțional.",
                "Folosește recipientul securizat sau distrugătorul aprobat pentru hârtie. Predă echipamentele și mediile de stocare la IT pentru igienizare, distrugere și reciclare conform procedurii.",
            ),
            card(
                "Călătorii și shoulder surfing",
                "În tren, aeroport sau cafenea, cei din apropiere pot vedea ecranul sau auzi discuțiile. Există și riscul de a pierde laptopul sau cartela de acces.",
                "Ține dispozitivul sub supraveghere. Ascunde cartela în afara sediului, evită fotografiile cu ecusonul și folosește un filtru de confidențialitate când este potrivit.",
            ),
        ],
        "questions": [
            question("Te ridici de la birou pentru câteva minute. Ce faci înainte să pleci?", [
                "Aștept blocarea automată", "Blochez ecranul", "Închid doar fereastra cu documentul curent",
            ], 1, "Blocarea ecranului protejează sesiunile și datele deschise."),
            question("O persoană necunoscută încearcă să treacă odată cu tine prin ușa controlată. Ce faci?", [
                "O îndrum spre recepție sau îi cer să folosească propria cartelă", "O las să intre dacă pare grăbită", "Îi împrumut cartela mea",
            ], 0, "Fiecare persoană trebuie să parcurgă verificarea de acces prevăzută în sediu."),
            question("Ce faci cu un stick USB de serviciu care nu mai funcționează?", [
                "Îl arunc după ce șterg eticheta", "Îl păstrez în sertarul personal", "Îl predau echipei IT conform procedurii",
            ], 2, "Un dispozitiv defect poate păstra date care trebuie igienizate sau distruse în mod controlat."),
            question("Lucrezi în tren și cineva poate vedea ecranul. Ce măsură ajută?", [
                "Repoziționez ecranul sau folosesc un filtru de confidențialitate", "Măresc luminozitatea ecranului", "Las documentul deschis dacă nu îl editez",
            ], 0, "Reduci vizibilitatea informațiilor pentru persoanele aflate în apropiere."),
            question("Unde lași documentele cu date de clienți când pleci de la birou?", [
                "Cu fața în jos, pe birou", "Într-un loc securizat, conform procedurii", "Pe imprimantă, dacă biroul este închis",
            ], 1, "Regula biroului curat protejează documentele față de persoanele fără drept de acces."),
            question("După o ședință sensibilă, pe tablă au rămas notițe interne. Ce faci înainte să pleci?", [
                "Le las pentru participanții la următoarea ședință", "Pun un bilețel cu «confidențial» lângă tablă", "Șterg notițele de pe tablă conform regulilor de lucru",
            ], 2, "Persoanele care folosesc sala mai târziu s-ar putea să nu aibă acces la acele informații."),
            question("Un tehnician extern ajunge pentru prima dată în sediu. Cum îl ajuți să intre în zona de lucru?", [
                "Îl îndrum spre recepție pentru verificare, ecuson și escortă", "Îl las să meargă singur dacă poartă uniformă", "Îi dau temporar cartela mea",
            ], 0, "Recepția și escorta permit accesul vizitatorului conform procedurii sediului."),
            question("Unde elimini o copie tipărită a unui document confidențial care nu mai trebuie păstrată?", [
                "În coșul obișnuit de hârtie", "În recipientul securizat sau la distrugătorul aprobat", "În coșul public de lângă clădire",
            ], 1, "Eliminarea securizată limitează riscul ca documentul să fie recuperat intact."),
            question("Cum protejezi ecusonul de acces în afara sediului?", [
                "Îl păstrez în geantă și evit să public fotografii cu el", "Îl port la vedere ca să îl găsesc mai ușor", "Îl las în sala comună de la hotel",
            ], 0, "Păstrarea și afișarea controlată reduc riscul de pierdere și de expunere a detaliilor ecusonului."),
            question("Te ridici de la masă într-o cafenea unde lucrezi. Ce faci cu laptopul?", [
                "Îl las deblocat pentru că revin imediat", "Îl acopăr cu o geacă și plec", "Îl iau cu mine sau îl păstrez sub supraveghere",
            ], 2, "Blocarea ecranului protejează sesiunea. Supravegherea dispozitivului reduce și riscul de furt."),
        ],
    },
    {
        "id": 9,
        "title": "Raportarea Incidentelor",
        "summary": "Recunoaște, raportează și izolează un incident urmând procedura organizației.",
        "content": [
            card(
                "Recunoașterea unui incident",
                "Un incident poate pune în pericol confidențialitatea, integritatea sau disponibilitatea informațiilor. Exemple sunt un fișier trimis greșit, echipamentul pierdut sau schimbarea neașteptată a extensiilor fișierelor.",
                "Raportează inclusiv când colegii primesc mesaje suspecte de la adresa ta. Descrie ce ai observat și când, astfel încât echipa responsabilă să poată evalua situația.",
            ),
            card(
                "Reacția rapidă",
                "O reacție rapidă ajută echipa de securitate să limiteze răspândirea și să păstreze urmele utile pentru investigație.",
                "Anunță imediat canalul de incidente, chiar dacă informațiile sunt incomplete. Păstrează mesajele și evită reparațiile sau investigațiile pe cont propriu.",
            ),
            card(
                "Cultura fără vinovăție (No Blame)",
                "O persoană poate accesa un mesaj suspect din greșeală. Raportarea rapidă ajută echipa să afle dacă sunt afectate și alte conturi.",
                "Spune concret ce ai făcut, inclusiv dacă ai apăsat un link sau ai introdus date. Comunică tipul informațiilor expuse, păstrând parolele și codurile în afara raportului.",
            ),
            card(
                "Izolarea de la rețea și păstrarea dovezilor",
                "Când există semne de infectare, izolarea poate limita răspândirea. Lăsarea dispozitivului pornit, când poate fi izolat în siguranță, păstrează informații utile din memorie.",
                "Urmează procedura internă. Dacă ai autorizare, deconectează cablul și oprește Wi-Fi-ul. Contactează InfoSec de pe alt dispozitiv. Dacă izolarea nu este posibilă, echipa de răspuns stabilește dacă dispozitivul trebuie oprit.",
            ),
            card(
                "Protocol în caz de ransomware",
                "O cerere de răscumpărare sau mai multe fișiere care devin brusc inaccesibile justifică o escaladare urgentă. Plata nu garantează recuperarea datelor.",
                "Raportează prin canalul de urgență și aplică procedura de izolare. Lasă contactul cu atacatorii și deciziile de recuperare în sarcina echipei desemnate.",
            ),
            card(
                "Confidențialitate și comunicare externă",
                "Raportul intern trebuie să cuprindă faptele utile, precum ora, dispozitivul, mesajul și acțiunile efectuate. Informațiile despre incident pot include date care necesită protecție.",
                "Trimite detaliile doar prin canalul autorizat. Direcționează întrebările presei către persoana desemnată pentru comunicare și urmează instrucțiunile echipei de răspuns.",
            ),
        ],
        "questions": [
            question("Ai trimis din greșeală un tabel cu clienți la o adresă externă. Ce faci?", [
                "Aștept să văd dacă destinatarul răspunde", "Șterg e-mailul din folderul Trimise", "Raportez imediat pe canalul de incidente și descriu ce s-a trimis",
            ], 2, "O transmitere către un destinatar neautorizat trebuie evaluată prompt de echipa responsabilă."),
            question("Pe un laptop de lucru apar semne de ransomware. Ce faci?", [
                "Urmez procedura de izolare și contactez echipa de pe alt dispozitiv", "Negociez ca să recuperez fișierele", "Repornesc laptopul de mai multe ori să verific dacă își revine",
            ], 0, "Izolarea conform procedurii și raportarea pot limita efectele și proteja dovezile."),
            question("Ai deschis deja un link suspect. Ce raportezi?", [
                "Doar mesajul, fără acțiunile mele", "Ce am făcut și când, prin canalul intern", "Parolele sau codurile complete pe care le-am folosit",
            ], 1, "Echipa are nevoie de fapte și de tipul datelor expuse pentru a stabili măsurile potrivite."),
            question("Un jurnalist îți cere detalii despre un incident în curs. Ce faci?", [
                "Îl direcționez către persoana desemnată pentru comunicare", "Trimit o captură dacă ascund numele", "Public întâi explicația pe contul personal",
            ], 0, "Comunicarea externă este coordonată prin canalul autorizat al organizației."),
            question("Colegii primesc mesaje suspecte de la adresa ta. Ce faci?", [
                "Aștept până când găsesc personal cauza", "Raportez posibilul incident și descriu mesajele observate", "Îi rog să testeze linkurile din acele mesaje",
            ], 1, "Mesajele neașteptate pot indica folosirea neautorizată a contului. Echipa de securitate le poate investiga."),
            question("Observi un posibil incident, dar nu știi încă ce l-a cauzat. Când îl raportezi?", [
                "Imediat, cu faptele pe care le am", "După ce refac singur pașii pentru a reproduce problema", "Doar dacă pot confirma că au fost pierdute date",
            ], 0, "Raportarea timpurie permite evaluarea și limitarea efectelor chiar dacă informațiile sunt încă incomplete."),
            question("Ai pierdut un dispozitiv de serviciu. Ce detalii sunt utile în sesizare?", [
                "Parola și codurile de acces la dispozitiv", "Numai marca dispozitivului", "Dispozitivul, locul, momentul aproximativ și măsurile deja luate",
            ], 2, "Detaliile factuale ajută echipa să identifice activul și să aleagă măsurile de protecție."),
            question("Procedura IT îți cere să izolezi un laptop de rețea și poți face asta în siguranță. Ce alegi?", [
                "Continui lucrul și trimit raportul de pe laptop", "Deconectez rețeaua, las laptopul pornit și contactez echipa de pe alt dispozitiv", "Opresc laptopul și îl reconectez la rețea pentru verificare",
            ], 1, "Când izolarea este posibilă, ea limitează propagarea și păstrează informațiile necesare investigației."),
            question("De ce încurajează echipa o cultură fără vinovăție după o greșeală?", [
                "Raportarea promptă îi ajută pe specialiști să limiteze efectele", "Angajatul trebuie să ascundă detaliile până este sigur de cauză", "O sesizare este utilă numai dacă cineva își asumă vina",
            ], 0, "Sesizările sincere și rapide ajută echipa să stabilească ce s-a întâmplat și să prevină alte efecte."),
            question("Pe ecran apare o cerere de răscumpărare. Cine coordonează contactul și deciziile de recuperare?", [
                "Persoana al cărei laptop este afectat", "Primul coleg care vede mesajul", "Echipa de răspuns desemnată conform procedurii",
            ], 2, "Situația se escaladează pe canalul de urgență. Echipa desemnată coordonează răspunsul."),
        ],
    },
)

ACTIVE_MODULE_IDS = tuple(module["id"] for module in MODULES)
SHORT_MODULE_TITLES = {5: "Ing. socială", 6: "Parole", 7: "Igienă & AI", 8: "Fizică", 9: "Incidente"}


def active_training_modules():
    return db.select(TrainingModule).where(TrainingModule.id.in_(ACTIVE_MODULE_IDS)).order_by(TrainingModule.id)


def sync_training_modules():
    for module in MODULES:
        db.session.merge(TrainingModule(**module))
    db.session.commit()
