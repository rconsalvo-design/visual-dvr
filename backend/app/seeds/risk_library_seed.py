"""
Seed data for Risk Library - Knowledge Graph della Sicurezza
Contiene rischi con riferimenti normativi D.Lgs 81/08 e misure di prevenzione.

Eseguire con: python -m app.seeds.risk_library_seed
"""

import asyncio
from sqlalchemy import select
from app.database import async_session_maker
from app.models import RiskLibrary, PreventionMeasure, AssetType, MeasureType, asset_type_risks, risk_prevention_measures


# =============================================================================
# CATALOGO RISCHI (Risk Library)
# Dati validati da RSPP / Consulente Sicurezza con riferimenti normativi completi
# =============================================================================

RISKS = [
    # =========================================================================
    # RISCHI GENERICI
    # =========================================================================
    {
        "code": "R-NOISE",
        "title": "Rischio Rumore",
        "category": "noise",
        "legal_description": """Il rischio rumore si configura quando i lavoratori sono esposti a livelli di
pressione acustica superiori ai valori limite di esposizione. L'esposizione prolungata a rumori intensi
può causare ipoacusia professionale, stress, disturbi cardiovascolari e riduzione della capacità di
concentrazione. La valutazione deve considerare il livello di esposizione giornaliera LEX,8h e il
livello di picco Lpicco, confrontandoli con i valori di azione inferiori (80 dB(A) / 135 dB(C)),
superiori (85 dB(A) / 137 dB(C)) e limite (87 dB(A) / 140 dB(C)).""",
        "legal_reference": "D.Lgs 81/08 Titolo VIII Capo II (artt. 187-198)",
        "evaluation_criteria": "Misurazione fonometrica secondo UNI EN ISO 9612. Calcolo LEX,8h.",
        "default_severity": 3,
        "default_probability": 3,
    },
    {
        "code": "R-ELEC",
        "title": "Rischio Elettrico",
        "category": "electrical",
        "legal_description": """Il rischio elettrico comprende i pericoli di elettrocuzione (folgorazione),
ustioni da arco elettrico e incendio di origine elettrica. I quadri elettrici devono essere
accessibili solo a personale qualificato (PES/PAV/PEI), dotati di idonea protezione IP e
mantenuti chiusi a chiave. È vietato l'accesso al personale non autorizzato. Gli impianti
devono essere verificati periodicamente da organismo abilitato e dotati di dichiarazione di
conformità ai sensi del DM 37/08.""",
        "legal_reference": "D.Lgs 81/08 Titolo III Capo III (artt. 80-87); CEI 11-27; DM 37/08",
        "evaluation_criteria": "Verifica dichiarazione conformità, manutenzione periodica, formazione PES/PAV.",
        "default_severity": 4,
        "default_probability": 2,
    },
    {
        "code": "R-FIRE",
        "title": "Rischio Incendio",
        "category": "fire",
        "legal_description": """La valutazione del rischio incendio deve considerare le sostanze
combustibili presenti, le sorgenti di innesco, le misure di prevenzione e protezione attive e
passive adottate. Devono essere presenti estintori in numero adeguato (uno ogni 200 mq o
frazione), idranti se previsti, vie di fuga chiaramente segnalate e illuminate, uscite di
emergenza a norma. Il personale deve essere formato sulle procedure di emergenza e
sull'uso dei mezzi estinguenti.""",
        "legal_reference": "D.Lgs 81/08 Titolo I Capo III Sez. VI; DM 10/03/1998; DM 02/09/2021",
        "evaluation_criteria": "Classificazione rischio incendio (basso/medio/alto), verifica CPI se dovuto.",
        "default_severity": 4,
        "default_probability": 2,
    },
    {
        "code": "R-CHEM",
        "title": "Rischio Chimico",
        "category": "chemical",
        "legal_description": """Il rischio chimico deriva dall'esposizione ad agenti chimici pericolosi
per via inalatoria, cutanea o ingestione. La valutazione deve identificare tutti gli agenti
chimici presenti (verificando le Schede Dati di Sicurezza - SDS), valutare l'esposizione dei
lavoratori e confrontarla con i valori limite di esposizione professionale (VLEP). Devono
essere adottate misure tecniche (aspirazione localizzata, ventilazione) e organizzative
(limitazione tempi esposizione, rotazione personale) e forniti idonei DPI.""",
        "legal_reference": "D.Lgs 81/08 Titolo IX Capo I (artt. 221-232); Regolamento REACH/CLP",
        "evaluation_criteria": "Inventario agenti chimici, analisi SDS, eventuale monitoraggio ambientale/biologico.",
        "default_severity": 3,
        "default_probability": 2,
    },
    {
        "code": "R-ERGO",
        "title": "Rischio Ergonomico - Movimentazione Manuale Carichi",
        "category": "ergonomic",
        "legal_description": """Il rischio da movimentazione manuale dei carichi (MMC) comprende le
operazioni di sollevamento, deposizione, spinta, traino e trasporto di carichi. La valutazione
deve essere effettuata con metodi riconosciuti (NIOSH, Snook e Ciriello, OCRA). I valori di
riferimento per il sollevamento sono: 25 kg per i maschi adulti e 15 kg per le femmine adulte,
in condizioni ideali. Devono essere privilegiati ausili meccanici e formazione specifica.""",
        "legal_reference": "D.Lgs 81/08 Titolo VI (artt. 167-171); ISO 11228",
        "evaluation_criteria": "Valutazione con metodo NIOSH/Snook-Ciriello, indice di rischio.",
        "default_severity": 2,
        "default_probability": 3,
    },
    {
        "code": "R-FALL",
        "title": "Rischio Caduta dall'Alto",
        "category": "fall",
        "legal_description": """Il rischio di caduta dall'alto si configura per lavori eseguiti a quota
superiore a 2 metri rispetto a un piano stabile. Devono essere adottate prioritariamente misure
di protezione collettiva (parapetti, reti di sicurezza, ponteggi) e solo in subordine DPI
anticaduta. Gli operatori devono essere formati e addestrati all'uso dei sistemi anticaduta.
Le attrezzature devono essere verificate prima di ogni utilizzo.""",
        "legal_reference": "D.Lgs 81/08 Titolo IV Capo II (artt. 105-156); UNI EN 795; UNI EN 361",
        "evaluation_criteria": "Identificazione lavori in quota, verifica protezioni collettive, idoneità DPI.",
        "default_severity": 4,
        "default_probability": 2,
    },

    # =========================================================================
    # RISCHI CARRELLO ELEVATORE ELETTRICO (MULETTO)
    # Riferimento: Art. 71 e 73 D.Lgs 81/08, Accordo Stato-Regioni 22/02/2012
    # =========================================================================
    {
        "code": "R-MECH-FORKLIFT-INV",
        "title": "Investimento e schiacciamento da carrello elevatore",
        "category": "mechanical",
        "legal_description": """Rischio di investimento di pedoni e operatori da parte del carrello elevatore
in movimento, con possibile schiacciamento contro ostacoli fissi o caduta del carico trasportato.
Le principali cause comprendono: scarsa visibilità durante la marcia con carico alto, velocità
eccessiva, mancanza di segnaletica orizzontale per le vie di transito, attraversamento non
regolamentato delle aree operative.

Ai sensi dell'Art. 71 comma 3 D.Lgs 81/08, il datore di lavoro deve mettere a disposizione dei
lavoratori attrezzature conformi ai requisiti di sicurezza e adeguate al lavoro da svolgere.
L'Art. 73 prescrive l'obbligo di formazione, informazione e addestramento specifico per l'uso
di attrezzature che richiedono conoscenze particolari.

L'Accordo Stato-Regioni del 22/02/2012 stabilisce i requisiti minimi per l'abilitazione degli
operatori di carrelli elevatori semoventi con conducente a bordo, prevedendo un corso di
formazione teorico-pratico di durata minima 12 ore e aggiornamento quinquennale di 4 ore.""",
        "legal_reference": "Art. 71, 73 D.Lgs 81/08; Accordo Stato-Regioni 22/02/2012; Allegato VI D.Lgs 81/08",
        "evaluation_criteria": """Verifica dell'abilitazione degli operatori (patentino mulettista), stato di
manutenzione dei mezzi, presenza e idoneità della segnaletica orizzontale e verticale,
illuminazione delle vie di transito, regolamentazione degli attraversamenti pedonali.""",
        "default_severity": 4,  # Gravissimo - possibili lesioni permanenti/morte
        "default_probability": 2,  # Poco probabile con misure adeguate
    },
    {
        "code": "R-MECH-FORKLIFT-TIP",
        "title": "Ribaltamento carrello elevatore",
        "category": "mechanical",
        "legal_description": """Rischio di ribaltamento laterale o frontale del carrello elevatore durante
le operazioni di movimentazione carichi. Le cause principali includono: manovre su superfici
irregolari o in pendenza, sollevamento di carichi eccedenti la portata nominale, baricentro
del carico troppo avanzato, velocità eccessiva in curva, forche sollevate durante la marcia.

L'Allegato VI al D.Lgs 81/08 prescrive che i carrelli elevatori a forche devono essere
attrezzati con dispositivi che limitano il rischio di ribaltamento (es. cabina/tetto di
protezione) e che il conducente deve essere trattenuto al posto di guida mediante idoneo
sistema di ritenuta (cintura di sicurezza o sistemi equivalenti).

Il ribaltamento rappresenta la principale causa di morte nell'uso dei carrelli elevatori.
La protezione dell'operatore si basa sulla combinazione di: struttura di protezione
(roll-bar/cabina ROPS), dispositivo di ritenuta, formazione specifica sulle tecniche
di guida sicura.""",
        "legal_reference": "Allegato VI D.Lgs 81/08 punto 2; UNI EN ISO 3691-1; UNI ISO 5053",
        "evaluation_criteria": """Verifica presenza e integrità struttura di protezione ROPS, funzionamento
dispositivi di ritenuta operatore, controllo portata residua in funzione dell'altezza
di sollevamento, stato delle superfici di transito, formazione operatori su tecniche
di guida sicura e gestione emergenze.""",
        "default_severity": 4,  # Gravissimo - esito spesso fatale
        "default_probability": 2,  # Poco probabile con misure adeguate
    },

    # =========================================================================
    # RISCHI TORNIO PARALLELO
    # Riferimento: Direttiva Macchine 2006/42/CE, D.Lgs 17/2010, UNI EN ISO 23125
    # =========================================================================
    {
        "code": "R-MECH-LATHE-MOV",
        "title": "Contatto con organi in movimento del tornio",
        "category": "mechanical",
        "legal_description": """Rischio di presa, trascinamento, cesoiamento e schiacciamento degli arti
superiori per contatto con il mandrino rotante, il pezzo in lavorazione e gli organi di
trasmissione del moto del tornio parallelo.

L'evento incidentale tipico comporta la presa/trascinamento di mani, dita, avambracci,
indumenti o capelli da parte del pezzo o del mandrino in rotazione, con esiti che possono
variare dalla ferita lacero-contusa all'amputazione traumatica dell'arto.

Ai sensi dell'Allegato V parte I punto 6 del D.Lgs 81/08, gli elementi mobili delle
attrezzature di lavoro che possono causare infortuni devono essere protetti o segregati.
La norma tecnica UNI EN ISO 23125 specifica i requisiti di sicurezza per i torni,
inclusa la protezione della zona di lavoro tramite ripari fissi e/o mobili interbloccati.

È fatto divieto di indossare indumenti con parti svolazzanti, bracciali, anelli, orologi,
cravatte durante l'utilizzo della macchina. I capelli lunghi devono essere raccolti e
protetti con apposita cuffia.""",
        "legal_reference": "Allegato V parte I D.Lgs 81/08; Direttiva Macchine 2006/42/CE; UNI EN ISO 23125",
        "evaluation_criteria": """Verifica conformità macchina a Direttiva Macchine (marcatura CE,
dichiarazione di conformità), presenza e integrità ripari (fissi e mobili interbloccati),
funzionamento interblocchi e dispositivi di arresto di emergenza, stato cuffie e schermi
di protezione, formazione operatori, rispetto divieto indumenti e accessori pericolosi.""",
        "default_severity": 4,  # Gravissimo - possibile amputazione
        "default_probability": 2,  # Poco probabile con protezioni adeguate
    },
    {
        "code": "R-MECH-LATHE-PROJ",
        "title": "Proiezione di schegge e trucioli dal tornio",
        "category": "mechanical",
        "legal_description": """Rischio di lesioni oculari e cutanee per proiezione di trucioli metallici,
schegge del pezzo in lavorazione o frammenti di utensili durante le operazioni di tornitura.

La proiezione di materiale può verificarsi per: rottura dell'utensile, distacco di parte del
pezzo per serraggio insufficiente, velocità di taglio inappropriata, truciolo lungo e tagliente
non adeguatamente spezzato. Le lesioni più frequenti interessano gli occhi (corpi estranei
corneali, ferite perforanti) e la cute esposta (mani, braccia, viso).

L'Allegato VIII al D.Lgs 81/08 stabilisce l'obbligo di utilizzo dei DPI quando i rischi non
possono essere evitati o sufficientemente ridotti da misure tecniche di prevenzione collettiva.
La protezione degli occhi è prescritta dalla norma UNI EN 166 che definisce le caratteristiche
degli occhiali e degli schermi facciali di protezione.

Devono essere installati schermi di protezione della zona di lavoro e l'operatore deve
indossare occhiali di sicurezza conformi EN 166 con protezione laterale.""",
        "legal_reference": "Allegato VIII D.Lgs 81/08; UNI EN 166; UNI EN ISO 23125",
        "evaluation_criteria": """Verifica presenza e integrità schermi di protezione zona lavoro,
disponibilità e utilizzo DPI occhi (occhiali EN 166 o visiere), parametri di taglio
appropriati al materiale, stato utensili, corretto serraggio pezzi, formazione operatori.""",
        "default_severity": 3,  # Grave - lesioni oculari possono essere permanenti
        "default_probability": 3,  # Probabile senza DPI adeguati
    },

    # =========================================================================
    # RISCHI POSTAZIONE VIDEOTERMINALE (VDT)
    # Riferimento: Titolo VII D.Lgs 81/08 (artt. 172-179), Allegato XXXIV
    # =========================================================================
    {
        "code": "R-VDT-MUSC",
        "title": "Disturbi muscolo-scheletrici da VDT",
        "category": "ergonomic",
        "legal_description": """Rischio di insorgenza di disturbi muscolo-scheletrici a carico del rachide
cervicale, delle spalle e degli arti superiori correlati all'uso prolungato di videoterminali.

Le patologie più frequenti comprendono: cervicalgia, dorsalgia, sindrome del tunnel carpale,
tendiniti degli estensori e flessori del polso, epicondilite. I fattori di rischio principali
sono: postura seduta statica prolungata, posizione non corretta di monitor/tastiera/mouse,
movimenti ripetitivi, microclima non adeguato, illuminazione insufficiente o eccessiva.

Il Titolo VII del D.Lgs 81/08 (artt. 172-179) definisce i lavoratori addetti ai VDT come
coloro che utilizzano un'attrezzatura munita di videoterminale in modo sistematico o
abituale per 20 ore settimanali o più. L'Allegato XXXIV stabilisce i requisiti minimi
per l'ambiente di lavoro, la postazione, il piano di lavoro, il sedile, il computer portatile.

Il datore di lavoro deve garantire pause di 15 minuti ogni 120 minuti di applicazione
continuativa al videoterminale, una postazione ergonomicamente corretta e la sorveglianza
sanitaria per i lavoratori classificati come videoterminalisti.""",
        "legal_reference": "Titolo VII D.Lgs 81/08 (artt. 172-179); Allegato XXXIV D.Lgs 81/08",
        "evaluation_criteria": """Valutazione ergonomica postazione (altezza piano lavoro, regolabilità
sedile, posizione schermo, tastiera e mouse), illuminazione ambiente e locale, microclima,
organizzazione del lavoro (pause, alternanza compiti), sorveglianza sanitaria
videoterminalisti, formazione specifica.""",
        "default_severity": 2,  # Lieve - disturbi reversibili se precocemente trattati
        "default_probability": 3,  # Probabile per esposizione prolungata
    },
    {
        "code": "R-VDT-VIS",
        "title": "Affaticamento visivo da VDT",
        "category": "ergonomic",
        "legal_description": """Rischio di astenopia (affaticamento visivo) correlato all'uso prolungato
di videoterminali, con sintomi quali: bruciore oculare, lacrimazione, sensazione di corpo
estraneo, visione sfuocata, cefalea.

I fattori di rischio comprendono: illuminazione inadeguata (eccessiva o insufficiente),
riflessi e abbagliamenti sullo schermo, distanza di visione non corretta, caratteri troppo
piccoli, scarsa qualità dell'immagine, assenza di pause visive, difetti visivi non corretti.

L'Allegato XXXIV al D.Lgs 81/08 stabilisce i requisiti per lo schermo (caratteri ben
definiti, immagine stabile, luminosità regolabile, orientabile), per l'illuminazione
(evitare riflessi e abbagliamenti, rapporto equilibrato tra luminosità schermo e ambiente)
e per il posto di lavoro (finestre con schermature regolabili).

L'Art. 176 D.Lgs 81/08 prescrive la sorveglianza sanitaria con particolare riferimento
ai rischi per la vista e per gli occhi, prevedendo visita oculistica prima dell'inizio
dell'attività e successivamente con periodicità definita dal medico competente.""",
        "legal_reference": "Art. 176 e Allegato XXXIV D.Lgs 81/08; UNI EN ISO 9241",
        "evaluation_criteria": """Valutazione illuminotecnica ambiente, verifica assenza riflessi e
abbagliamenti, controllo qualità schermo e regolazioni, distanza di visione (50-80 cm),
dimensione caratteri, sorveglianza sanitaria oculistica, correzione difetti visivi,
formazione su pause e esercizi per la vista.""",
        "default_severity": 2,  # Lieve - disturbi generalmente reversibili
        "default_probability": 3,  # Probabile senza adeguata prevenzione
    },

    # =========================================================================
    # RISCHIO MECCANICO GENERICO (mantenuto per retrocompatibilità)
    # =========================================================================
    {
        "code": "R-MECH",
        "title": "Rischio Meccanico Generico",
        "category": "mechanical",
        "legal_description": """Il rischio meccanico comprende tutti i pericoli derivanti dall'utilizzo
di attrezzature di lavoro, macchine, utensili e dalla movimentazione di carichi. Include i
rischi di: urto, impatto, schiacciamento, cesoiamento, taglio, intrappolamento, trascinamento,
proiezione di parti o materiali, caduta di oggetti.

Ai sensi dell'Art. 71 D.Lgs 81/08, il datore di lavoro deve mettere a disposizione dei
lavoratori attrezzature conformi alle disposizioni legislative e regolamentari vigenti,
idonee ai fini della salute e sicurezza, adeguate al lavoro da svolgere e tali da non
esporre i lavoratori a rischi aggiuntivi durante l'uso.

Le attrezzature devono essere sottoposte a regolare manutenzione secondo le indicazioni
dei fabbricanti e, ove previsto, a verifiche periodiche da parte di soggetti abilitati.""",
        "legal_reference": "D.Lgs 81/08 Titolo III Capo I (artt. 69-73), Allegati V e VI",
        "evaluation_criteria": "Conformità macchine, stato manutenzione, formazione operatori, DPI.",
        "default_severity": 3,
        "default_probability": 2,
    },
]


# =============================================================================
# CATALOGO MISURE DI PREVENZIONE
# Dati validati da RSPP / Consulente Sicurezza
# =============================================================================

MEASURES = [
    # =========================================================================
    # DPI - Dispositivi di Protezione Individuale
    # =========================================================================
    {
        "code": "M-DPI-001",
        "description": "Utilizzo di otoprotettori (inserti auricolari o cuffie) con SNR adeguato al livello di esposizione",
        "measure_type": MeasureType.DPI,
        "implementation_details": "Selezionare DPI con SNR tale che L'Aeq,eff < 80 dB(A). Verificare comfort e compatibilità con altri DPI.",
        "verification_method": "Controllo visivo utilizzo, registro consegna DPI, verifica scadenza/usura",
        "frequency": "Giornaliera (controllo utilizzo), Annuale (sostituzione)",
        "mandatory": True,
        "requires_training": True,
        "risk_codes": ["R-NOISE"],
    },
    {
        "code": "M-DPI-002",
        "description": "Utilizzo di calzature di sicurezza con puntale rinforzato (S1/S3)",
        "measure_type": MeasureType.DPI,
        "implementation_details": "Calzature conformi EN ISO 20345, categoria S1 minimo (S3 per ambienti umidi/esterni).",
        "verification_method": "Controllo visivo, registro consegna, verifica stato conservazione",
        "frequency": "Giornaliera (controllo utilizzo)",
        "mandatory": True,
        "requires_training": False,
        "risk_codes": ["R-MECH", "R-MECH-FORKLIFT-INV", "R-MECH-LATHE-MOV"],
    },
    {
        "code": "M-DPI-003",
        "description": "Utilizzo di guanti isolanti per lavori elettrici",
        "measure_type": MeasureType.DPI,
        "implementation_details": "Guanti classe 00/0/1 secondo tensione di lavoro. Verifica integrità prima dell'uso.",
        "verification_method": "Prova pneumatica, verifica visiva, data ultima verifica",
        "frequency": "Prima di ogni utilizzo",
        "mandatory": True,
        "requires_training": True,
        "risk_codes": ["R-ELEC"],
    },
    {
        "code": "M-DPI-004",
        "description": "Utilizzo di guanti di protezione chimica",
        "measure_type": MeasureType.DPI,
        "implementation_details": "Selezionare materiale guanto in base ad agente chimico (consultare SDS). Verificare tempo di permeazione.",
        "verification_method": "Controllo visivo integrità, rispetto tempo massimo utilizzo",
        "frequency": "Ad ogni utilizzo di sostanze chimiche",
        "mandatory": True,
        "requires_training": True,
        "risk_codes": ["R-CHEM"],
    },
    {
        "code": "M-DPI-005",
        "description": "Utilizzo di imbracatura anticaduta con cordino e assorbitore di energia",
        "measure_type": MeasureType.DPI,
        "implementation_details": "Sistema conforme EN 361 (imbracatura) + EN 355 (assorbitore). Punto ancoraggio conforme EN 795.",
        "verification_method": "Verifica stato DPI, registro controlli periodici, formazione operatore",
        "frequency": "Prima di ogni utilizzo",
        "mandatory": True,
        "requires_training": True,
        "risk_codes": ["R-FALL"],
    },
    {
        "code": "M-DPI-006",
        "description": "Utilizzo di occhiali di sicurezza conformi EN 166 con protezione laterale",
        "measure_type": MeasureType.DPI,
        "implementation_details": "Occhiali con marcatura EN 166, resistenza meccanica adeguata, protezione laterale integrata. Visiera se necessario.",
        "verification_method": "Controllo visivo utilizzo, registro consegna DPI, verifica integrità lenti",
        "frequency": "Giornaliera (controllo utilizzo), sostituzione a danneggiamento",
        "mandatory": True,
        "requires_training": True,
        "risk_codes": ["R-MECH-LATHE-PROJ"],
    },
    {
        "code": "M-DPI-007",
        "description": "Utilizzo di cuffia contenitiva per capelli lunghi",
        "measure_type": MeasureType.DPI,
        "implementation_details": "Cuffia in tessuto resistente che contenga completamente i capelli. Obbligatoria per capelli lunghi.",
        "verification_method": "Controllo visivo utilizzo, segnalazione e richiamo in caso di mancato utilizzo",
        "frequency": "Continua durante lavorazioni al tornio",
        "mandatory": True,
        "requires_training": False,
        "risk_codes": ["R-MECH-LATHE-MOV"],
    },
    {
        "code": "M-DPI-008",
        "description": "Indosso obbligatorio cintura di sicurezza su carrello elevatore",
        "measure_type": MeasureType.DPI,
        "implementation_details": "Sistema di ritenuta operatore conforme a specifiche costruttore. Allacciare sempre prima di avviare il mezzo.",
        "verification_method": "Controllo visivo utilizzo, verifica funzionamento sistema di ritenuta",
        "frequency": "Continua durante utilizzo carrello",
        "mandatory": True,
        "requires_training": True,
        "risk_codes": ["R-MECH-FORKLIFT-TIP"],
    },

    # =========================================================================
    # PROCEDURE
    # =========================================================================
    {
        "code": "M-PROC-001",
        "description": "Delimitazione e segnalazione delle aree di transito carrelli elevatori",
        "measure_type": MeasureType.PROCEDURA,
        "implementation_details": "Segnaletica orizzontale gialla larghezza min 10cm, cartelli verticali, specchi parabolici agli incroci.",
        "verification_method": "Ispezione visiva stato segnaletica, manutenzione periodica",
        "frequency": "Mensile (verifica), Annuale (rinnovo segnaletica)",
        "mandatory": True,
        "requires_training": False,
        "risk_codes": ["R-MECH", "R-MECH-FORKLIFT-INV"],
    },
    {
        "code": "M-PROC-002",
        "description": "Procedure di Lock-Out/Tag-Out (LOTO) per interventi su impianti elettrici",
        "measure_type": MeasureType.PROCEDURA,
        "implementation_details": "Sezionamento, blocco, verifica assenza tensione, messa a terra, delimitazione area lavoro.",
        "verification_method": "Checklist LOTO compilata, firma responsabile lavori",
        "frequency": "Ad ogni intervento su impianti elettrici",
        "mandatory": True,
        "requires_training": True,
        "risk_codes": ["R-ELEC"],
    },
    {
        "code": "M-PROC-003",
        "description": "Piano di emergenza ed evacuazione",
        "measure_type": MeasureType.PROCEDURA,
        "implementation_details": "Planimetrie esposte, punti di raccolta, squadra emergenze, prove evacuazione.",
        "verification_method": "Verbale prova evacuazione, registro formazione addetti",
        "frequency": "Annuale (prova evacuazione)",
        "mandatory": True,
        "requires_training": True,
        "risk_codes": ["R-FIRE"],
    },
    {
        "code": "M-PROC-004",
        "description": "Procedura per la movimentazione manuale dei carichi",
        "measure_type": MeasureType.PROCEDURA,
        "implementation_details": "Tecniche corrette di sollevamento, utilizzo ausili meccanici, limiti di peso.",
        "verification_method": "Osservazione comportamenti, audit periodici",
        "frequency": "Continua",
        "mandatory": False,
        "requires_training": True,
        "risk_codes": ["R-ERGO"],
    },
    {
        "code": "M-PROC-005",
        "description": "Divieto di indossare indumenti svolazzanti, gioielli, orologi durante l'uso del tornio",
        "measure_type": MeasureType.PROCEDURA,
        "implementation_details": "Affissione cartelli di divieto, controllo quotidiano preposto, indumenti aderenti senza parti libere.",
        "verification_method": "Ispezione visiva preposto, richiamo in caso di violazione",
        "frequency": "Continua durante lavorazioni",
        "mandatory": True,
        "requires_training": True,
        "risk_codes": ["R-MECH-LATHE-MOV"],
    },
    {
        "code": "M-PROC-006",
        "description": "Procedura di controllo pre-utilizzo carrello elevatore",
        "measure_type": MeasureType.PROCEDURA,
        "implementation_details": "Checklist giornaliera: freni, sterzo, luci, clacson, forche, pneumatici, cintura di sicurezza.",
        "verification_method": "Registro checklist compilato, segnalazione anomalie",
        "frequency": "Giornaliera, prima dell'avvio attività",
        "mandatory": True,
        "requires_training": True,
        "risk_codes": ["R-MECH-FORKLIFT-INV", "R-MECH-FORKLIFT-TIP"],
    },
    {
        "code": "M-PROC-007",
        "description": "Gestione pause videoterminalisti (15 min ogni 120 min)",
        "measure_type": MeasureType.PROCEDURA,
        "implementation_details": "Organizzazione lavoro con pause obbligatorie, alternanza compiti, esercizi di rilassamento.",
        "verification_method": "Verifica organizzazione turni, colloqui con lavoratori",
        "frequency": "Continua",
        "mandatory": True,
        "requires_training": True,
        "risk_codes": ["R-VDT-MUSC", "R-VDT-VIS"],
    },

    # =========================================================================
    # FORMAZIONE
    # =========================================================================
    {
        "code": "M-FORM-001",
        "description": "Formazione e abilitazione alla conduzione di carrelli elevatori",
        "measure_type": MeasureType.FORMAZIONE,
        "implementation_details": "Corso teorico-pratico conforme Accordo Stato-Regioni 22/02/2012. Durata min 12 ore.",
        "verification_method": "Attestato abilitazione, registro formazione",
        "frequency": "Iniziale + aggiornamento quinquennale (4 ore)",
        "mandatory": True,
        "requires_training": True,
        "risk_codes": ["R-MECH", "R-MECH-FORKLIFT-INV", "R-MECH-FORKLIFT-TIP"],
    },
    {
        "code": "M-FORM-002",
        "description": "Formazione PES/PAV per lavori elettrici",
        "measure_type": MeasureType.FORMAZIONE,
        "implementation_details": "Corso conforme CEI 11-27. Livelli 1A, 2A, 1B, 2B secondo mansione.",
        "verification_method": "Attestato qualifica PES/PAV, lettera di nomina datore di lavoro",
        "frequency": "Iniziale + aggiornamento quinquennale",
        "mandatory": True,
        "requires_training": True,
        "risk_codes": ["R-ELEC"],
    },
    {
        "code": "M-FORM-003",
        "description": "Formazione addetti antincendio",
        "measure_type": MeasureType.FORMAZIONE,
        "implementation_details": "Corso secondo DM 02/09/2021, durata in base a livello rischio (4-16 ore).",
        "verification_method": "Attestato formazione, registro squadra emergenze",
        "frequency": "Iniziale + aggiornamento triennale/quinquennale",
        "mandatory": True,
        "requires_training": True,
        "risk_codes": ["R-FIRE"],
    },
    {
        "code": "M-FORM-004",
        "description": "Formazione sui rischi chimici e uso DPI",
        "measure_type": MeasureType.FORMAZIONE,
        "implementation_details": "Informazione su agenti chimici utilizzati, lettura SDS, corretto uso DPI.",
        "verification_method": "Registro formazione, test di verifica apprendimento",
        "frequency": "Iniziale + aggiornamento all'introduzione nuovi agenti",
        "mandatory": True,
        "requires_training": True,
        "risk_codes": ["R-CHEM"],
    },
    {
        "code": "M-FORM-005",
        "description": "Formazione e addestramento lavori in quota con DPI III categoria",
        "measure_type": MeasureType.FORMAZIONE,
        "implementation_details": "Corso teorico-pratico uso DPI anticaduta, tecniche di posizionamento.",
        "verification_method": "Attestato addestramento, verifica pratica competenze",
        "frequency": "Iniziale + aggiornamento quinquennale",
        "mandatory": True,
        "requires_training": True,
        "risk_codes": ["R-FALL"],
    },
    {
        "code": "M-FORM-006",
        "description": "Formazione specifica operatori tornio parallelo",
        "measure_type": MeasureType.FORMAZIONE,
        "implementation_details": "Corso su rischi specifici, uso corretto protezioni, divieti (abbigliamento, accessori), gestione emergenze.",
        "verification_method": "Attestato formazione specifica, registro addestramento",
        "frequency": "Iniziale + aggiornamento in caso di modifiche macchina/processo",
        "mandatory": True,
        "requires_training": True,
        "risk_codes": ["R-MECH-LATHE-MOV", "R-MECH-LATHE-PROJ"],
    },
    {
        "code": "M-FORM-007",
        "description": "Informazione e formazione videoterminalisti",
        "measure_type": MeasureType.FORMAZIONE,
        "implementation_details": "Formazione su rischi posturali, corretta regolazione postazione, importanza pause, esercizi vista.",
        "verification_method": "Registro formazione, verifica adozione comportamenti corretti",
        "frequency": "Iniziale + aggiornamento quinquennale",
        "mandatory": True,
        "requires_training": True,
        "risk_codes": ["R-VDT-MUSC", "R-VDT-VIS"],
    },

    # =========================================================================
    # TECNICHE
    # =========================================================================
    {
        "code": "M-TECH-001",
        "description": "Installazione di cabine insonorizzate o barriere fonoassorbenti",
        "measure_type": MeasureType.TECNICA,
        "implementation_details": "Pannelli fonoassorbenti, incapsulamento macchinari rumorosi, silent block.",
        "verification_method": "Misurazione fonometrica post-intervento",
        "frequency": "Verifica annuale efficacia",
        "mandatory": False,
        "requires_training": False,
        "risk_codes": ["R-NOISE"],
    },
    {
        "code": "M-TECH-002",
        "description": "Manutenzione programmata carrelli elevatori",
        "measure_type": MeasureType.TECNICA,
        "implementation_details": "Verifiche giornaliere operatore, manutenzione periodica secondo libretto uso.",
        "verification_method": "Registro manutenzioni, checklist giornaliera",
        "frequency": "Giornaliera (check operatore) + secondo piano manutenzione",
        "mandatory": True,
        "requires_training": False,
        "risk_codes": ["R-MECH", "R-MECH-FORKLIFT-INV", "R-MECH-FORKLIFT-TIP"],
    },
    {
        "code": "M-TECH-003",
        "description": "Verifica periodica impianto elettrico da organismo abilitato",
        "measure_type": MeasureType.TECNICA,
        "implementation_details": "Verifica impianto di terra (DPR 462/01), verifica impianti in luoghi ATEX.",
        "verification_method": "Verbale di verifica organismo abilitato",
        "frequency": "Biennale (terre) / Quinquennale (protezioni)",
        "mandatory": True,
        "requires_training": False,
        "risk_codes": ["R-ELEC"],
    },
    {
        "code": "M-TECH-004",
        "description": "Installazione e manutenzione estintori e impianti antincendio",
        "measure_type": MeasureType.TECNICA,
        "implementation_details": "Estintori ogni 200mq, controllo semestrale, revisione secondo norma UNI 9994-1.",
        "verification_method": "Cartellino manutenzione, registro controlli",
        "frequency": "Semestrale (controllo) + secondo scadenze revisione",
        "mandatory": True,
        "requires_training": False,
        "risk_codes": ["R-FIRE"],
    },
    {
        "code": "M-TECH-005",
        "description": "Impianto di aspirazione localizzata per agenti chimici aerodispersi",
        "measure_type": MeasureType.TECNICA,
        "implementation_details": "Cappe aspiranti, bracci mobili, sistemi di captazione alla fonte.",
        "verification_method": "Verifica portata aspirazione, manutenzione filtri",
        "frequency": "Trimestrale (controllo), Annuale (manutenzione completa)",
        "mandatory": False,
        "requires_training": False,
        "risk_codes": ["R-CHEM"],
    },
    {
        "code": "M-TECH-006",
        "description": "Utilizzo di ausili meccanici per movimentazione carichi",
        "measure_type": MeasureType.TECNICA,
        "implementation_details": "Transpallet, carrelli, manipolatori, paranchi secondo peso e frequenza movimentazione.",
        "verification_method": "Disponibilità ausili, stato manutenzione",
        "frequency": "Continua",
        "mandatory": False,
        "requires_training": True,
        "risk_codes": ["R-ERGO"],
    },
    {
        "code": "M-TECH-007",
        "description": "Installazione di parapetti e protezioni collettive",
        "measure_type": MeasureType.TECNICA,
        "implementation_details": "Parapetti h min 100cm con corrente intermedio e tavola fermapiede, conformi EN 13374.",
        "verification_method": "Verifica stabilità e integrità prima dell'uso",
        "frequency": "Prima di ogni utilizzo + periodica",
        "mandatory": True,
        "requires_training": False,
        "risk_codes": ["R-FALL"],
    },
    {
        "code": "M-TECH-008",
        "description": "Ripari fissi e mobili interbloccati su tornio",
        "measure_type": MeasureType.TECNICA,
        "implementation_details": "Carter fissi zona trasmissione, ripari mobili interbloccati zona mandrino conforme UNI EN ISO 23125.",
        "verification_method": "Verifica integrità ripari, test funzionamento interblocchi",
        "frequency": "Settimanale (verifica visiva), Mensile (test interblocchi)",
        "mandatory": True,
        "requires_training": False,
        "risk_codes": ["R-MECH-LATHE-MOV"],
    },
    {
        "code": "M-TECH-009",
        "description": "Schermi di protezione zona di lavoro tornio",
        "measure_type": MeasureType.TECNICA,
        "implementation_details": "Schermo trasparente in policarbonato resistente agli urti, posizionato a protezione operatore da proiezioni.",
        "verification_method": "Verifica integrità e trasparenza schermo, sostituzione se danneggiato",
        "frequency": "Giornaliera (controllo visivo)",
        "mandatory": True,
        "requires_training": False,
        "risk_codes": ["R-MECH-LATHE-PROJ"],
    },
    {
        "code": "M-TECH-010",
        "description": "Struttura di protezione ROPS su carrello elevatore",
        "measure_type": MeasureType.TECNICA,
        "implementation_details": "Roll-bar o cabina di protezione anti-ribaltamento conforme a specifiche costruttore e norme UNI EN ISO 3691.",
        "verification_method": "Verifica integrità struttura, assenza modifiche non autorizzate",
        "frequency": "Annuale (verifica integrità)",
        "mandatory": True,
        "requires_training": False,
        "risk_codes": ["R-MECH-FORKLIFT-TIP"],
    },
    {
        "code": "M-TECH-011",
        "description": "Postazione VDT ergonomica conforme Allegato XXXIV",
        "measure_type": MeasureType.TECNICA,
        "implementation_details": "Schermo regolabile (altezza, inclinazione), tastiera separata, sedile ergonomico regolabile, illuminazione adeguata.",
        "verification_method": "Check-list ergonomica postazione, rilievo illuminotecnico",
        "frequency": "All'installazione + annuale (verifica)",
        "mandatory": True,
        "requires_training": False,
        "risk_codes": ["R-VDT-MUSC", "R-VDT-VIS"],
    },

    # =========================================================================
    # ORGANIZZATIVE
    # =========================================================================
    {
        "code": "M-ORG-001",
        "description": "Sorveglianza sanitaria per operatori carrello elevatore",
        "measure_type": MeasureType.ORGANIZZATIVA,
        "implementation_details": "Visita medica preventiva e periodica per verifica idoneità alla conduzione mezzi (vista, udito, apparato locomotore).",
        "verification_method": "Giudizi di idoneità medico competente, scadenzario visite",
        "frequency": "Secondo protocollo sanitario (generalmente annuale)",
        "mandatory": True,
        "requires_training": False,
        "requires_documentation": True,
        "risk_codes": ["R-MECH-FORKLIFT-INV", "R-MECH-FORKLIFT-TIP"],
    },
    {
        "code": "M-ORG-002",
        "description": "Sorveglianza sanitaria videoterminalisti",
        "measure_type": MeasureType.ORGANIZZATIVA,
        "implementation_details": "Visita oculistica preventiva e periodica per lavoratori VDT > 20 ore/settimana.",
        "verification_method": "Giudizi di idoneità medico competente, prescrizione lenti correttive se necessario",
        "frequency": "Quinquennale (< 50 anni), Biennale (> 50 anni o su prescrizione MC)",
        "mandatory": True,
        "requires_training": False,
        "requires_documentation": True,
        "risk_codes": ["R-VDT-MUSC", "R-VDT-VIS"],
    },
    {
        "code": "M-ORG-003",
        "description": "Sorveglianza sanitaria operatori macchine utensili",
        "measure_type": MeasureType.ORGANIZZATIVA,
        "implementation_details": "Visita medica preventiva e periodica con particolare attenzione a vista, udito, arti superiori.",
        "verification_method": "Giudizi di idoneità medico competente, eventuali limitazioni",
        "frequency": "Secondo protocollo sanitario",
        "mandatory": True,
        "requires_training": False,
        "requires_documentation": True,
        "risk_codes": ["R-MECH-LATHE-MOV", "R-MECH-LATHE-PROJ"],
    },
]


# =============================================================================
# ASSOCIAZIONI ASSET TYPE -> RISCHI
# Ogni tipo di asset è associato ai rischi specifici che genera
# =============================================================================

ASSET_TYPE_RISK_ASSOCIATIONS = {
    # Carrello Elevatore - rischi specifici muletto
    "Muletto": ["R-MECH-FORKLIFT-INV", "R-MECH-FORKLIFT-TIP", "R-NOISE"],

    # Tornio Parallelo - rischi specifici macchina utensile
    "Tornio Parallelo": ["R-MECH-LATHE-MOV", "R-MECH-LATHE-PROJ", "R-NOISE"],

    # Postazione Videoterminale - rischi VDT
    "Postazione VDT": ["R-VDT-MUSC", "R-VDT-VIS"],

    # Altri asset esistenti
    "Macchina Rumorosa": ["R-NOISE"],
    "Quadro Elettrico": ["R-ELEC", "R-FIRE"],
    "Postazione Lavoro": ["R-ERGO", "R-NOISE"],
    "Estintore": [],  # Non genera rischi, è una misura di protezione
    "Uscita Emergenza": [],  # Non genera rischi
    "Scaffalatura": ["R-MECH", "R-FALL"],
    "Serbatoio Chimico": ["R-CHEM", "R-FIRE"],
}


# =============================================================================
# NUOVI ASSET TYPES DA CREARE
# Se non esistono già nel database, verranno creati dal seed
# =============================================================================

NEW_ASSET_TYPES = [
    {
        "name": "Tornio Parallelo",
        "icon_name": "Settings",  # Gear/cog icon for machine tools
        "color": "#6B7280",  # Gray for industrial machines
        "default_influence_radius_meters": 2.0,
        "risk_categories": ["mechanical"],
        "dvr_template_fields": {
            "marca": "",
            "modello": "",
            "anno_fabbricazione": "",
            "numero_serie": "",
            "conformita_ce": True,
            "ultimo_controllo": "",
        }
    },
    {
        "name": "Postazione VDT",
        "icon_name": "Monitor",  # Computer monitor icon
        "color": "#3B82F6",  # Blue for office equipment
        "default_influence_radius_meters": 0.0,  # No influence zone
        "risk_categories": ["ergonomic"],
        "dvr_template_fields": {
            "tipo_monitor": "",
            "sedile_ergonomico": True,
            "illuminazione_adeguata": True,
            "posizione_finestre": "",
        }
    },
]


async def seed_risk_library():
    """Popola il database con il catalogo rischi e misure."""
    async with async_session_maker() as session:
        print("=" * 60)
        print("Seeding Risk Library - Knowledge Graph Sicurezza")
        print("=" * 60)

        # 1. Crea nuovi Asset Types se non esistono
        print("\n1. Creating new asset types if needed...")
        for asset_data in NEW_ASSET_TYPES:
            result = await session.execute(
                select(AssetType).where(AssetType.name == asset_data["name"])
            )
            existing = result.scalar_one_or_none()

            if not existing:
                asset_type = AssetType(**asset_data)
                session.add(asset_type)
                print(f"   Created asset type: {asset_data['name']}")
            else:
                print(f"   Asset type '{asset_data['name']}' already exists")

        await session.flush()

        # 2. Inserisci i Rischi
        print("\n2. Seeding risks...")
        risk_map = {}
        for risk_data in RISKS:
            # Check if exists
            result = await session.execute(
                select(RiskLibrary).where(RiskLibrary.code == risk_data["code"])
            )
            existing = result.scalar_one_or_none()

            if existing:
                print(f"   Updating risk: {risk_data['code']}")
                for key, value in risk_data.items():
                    setattr(existing, key, value)
                risk_map[risk_data["code"]] = existing
            else:
                risk = RiskLibrary(**risk_data)
                session.add(risk)
                risk_map[risk_data["code"]] = risk
                print(f"   Created risk: {risk_data['code']} - {risk_data['title']}")

        await session.flush()

        # 3. Inserisci le Misure di Prevenzione
        print("\n3. Seeding prevention measures...")
        measure_map = {}
        for measure_data in MEASURES.copy():
            # Make a copy to avoid modifying the original
            measure_dict = dict(measure_data)
            risk_codes = measure_dict.pop("risk_codes", [])
            # Remove requires_documentation if present (not in model yet)
            measure_dict.pop("requires_documentation", None)

            result = await session.execute(
                select(PreventionMeasure).where(PreventionMeasure.code == measure_dict["code"])
            )
            existing = result.scalar_one_or_none()

            if existing:
                print(f"   Updating measure: {measure_dict['code']}")
                for key, value in measure_dict.items():
                    setattr(existing, key, value)
                measure = existing
            else:
                measure = PreventionMeasure(**measure_dict)
                session.add(measure)
                print(f"   Created measure: {measure_dict['code']}")

            measure_map[measure_dict["code"]] = (measure, risk_codes)

        await session.flush()

        # 4. Associa Misure ai Rischi tramite INSERT diretto nella tabella associativa
        print("\n4. Linking measures to risks...")
        links_created = 0
        for measure_code, (measure, risk_codes) in measure_map.items():
            for risk_code in risk_codes:
                if risk_code in risk_map:
                    risk = risk_map[risk_code]
                    # Check if association exists
                    check_result = await session.execute(
                        select(risk_prevention_measures).where(
                            risk_prevention_measures.c.risk_id == risk.id,
                            risk_prevention_measures.c.measure_id == measure.id
                        )
                    )
                    if not check_result.first():
                        await session.execute(
                            risk_prevention_measures.insert().values(
                                risk_id=risk.id,
                                measure_id=measure.id,
                                priority=1,
                                mandatory_for_risk=measure.mandatory
                            )
                        )
                        links_created += 1
                else:
                    print(f"   Warning: Risk code '{risk_code}' not found for measure {measure_code}")

        print(f"   Created {links_created} measure-risk associations")
        await session.flush()

        # 5. Associa AssetTypes ai Rischi tramite INSERT diretto
        print("\n5. Linking asset types to risks...")
        links_created = 0
        for asset_name, risk_codes in ASSET_TYPE_RISK_ASSOCIATIONS.items():
            result = await session.execute(
                select(AssetType).where(AssetType.name == asset_name)
            )
            asset_type = result.scalar_one_or_none()

            if asset_type:
                for risk_code in risk_codes:
                    if risk_code in risk_map:
                        risk = risk_map[risk_code]
                        # Check if association exists
                        check_result = await session.execute(
                            select(asset_type_risks).where(
                                asset_type_risks.c.asset_type_id == asset_type.id,
                                asset_type_risks.c.risk_id == risk.id
                            )
                        )
                        if not check_result.first():
                            await session.execute(
                                asset_type_risks.insert().values(
                                    asset_type_id=asset_type.id,
                                    risk_id=risk.id
                                )
                            )
                            print(f"   '{asset_name}' -> {risk_code}")
                            links_created += 1
                    else:
                        print(f"   Warning: Risk code '{risk_code}' not found for asset '{asset_name}'")
            else:
                print(f"   Warning: AssetType '{asset_name}' not found in database")

        print(f"   Created {links_created} asset-risk associations")

        await session.commit()
        print("\n" + "=" * 60)
        print("Risk Library seeding completed successfully!")
        print(f"   Risks: {len(RISKS)}")
        print(f"   Measures: {len(MEASURES)}")
        print(f"   Asset Types configured: {len(ASSET_TYPE_RISK_ASSOCIATIONS)}")
        print("=" * 60)


if __name__ == "__main__":
    asyncio.run(seed_risk_library())
