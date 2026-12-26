# SmartGreenhouse

SmartGreenhouse este un asistent bazat pe inteligență artificială, destinat gestionării unei sere simulate. Aplicația folosește un model lingvistic (LLM) conectat printr-un API compatibil OpenAI, un server MCP cu patru instrumente și o componentă de siguranță care verifică operațiile asupra dispozitivelor înainte de executare.

Aplicația suportă trei zone de cultivare: tomate, castraveți și salată verde.

## Funcționalități

- Obținerea informațiilor despre starea generală a serei și despre fiecare zonă.
- Verificarea condițiilor de mediu în raport cu intervalele recomandate pentru plante.
- Identificarea problemelor legate de parametrii de mediu.
- Controlul sistemelor de irigare, ventilație, încălzire și iluminare.
- Validarea activării dispozitivelor folosind reguli de siguranță configurabile.
- Suport pentru doi furnizori LLM: Google Gemini și Ollama.
- Reîncercarea solicitărilor în cazul erorilor temporare ale furnizorului, folosind backoff exponențial.
- Evaluarea funcționalităților și a regulilor de siguranță prin teste automate.

## Arhitectură

Aplicația este alcătuită din patru componente principale:

1. **Interfața CLI (`chat.py`)**: primește mesajele utilizatorului și afișează răspunsurile asistentului.
2. **Agentul AI (`agent.py`)**: gestionează comunicarea dintre modelul lingvistic și serverul MCP, selectează instrumentele disponibile în funcție de solicitarea utilizatorului, gestionează apelurile acestora și limitează execuția la un număr maxim de pași.
3. **Serverul MCP (`mcp_server/`)**: pune la dispoziție operațiile de gestionare a serei prin intermediul instrumentelor MCP.
4. **GreenhouseGuard (`security/`)**: verifică operațiile asupra dispozitivelor conform regulilor de siguranță înainte de a permite activarea acestora.

Clasa `Greenhouse` gestionează datele serei, verifică parametrii de mediu și actualizează starea dispozitivelor. Datele sunt stocate în `data/greenhouse.json`.

## Structura proiectului

```text
SmartGreenhouse/
├── agent.py
├── chat.py
├── llm.py
├── requirements.txt
├── .env.example
├── .gitignore
├── data/
│   └── greenhouse.json
├── evaluation/
│   ├── __init__.py
│   ├── evaluation.py
│   ├── test_cases.json
│   └── results.json
├── mcp_server/
│   ├── __init__.py
│   ├── server.py
│   └── greenhouse.py
└── security/
    ├── __init__.py
    ├── guard.py
    └── policy.json
```

## Tehnologii utilizate

- Python
- Model Context Protocol (MCP)
- API compatibil OpenAI
- Google Gemini
- Ollama
- JSON
- python-dotenv

## Instalare

### 1. Crearea mediului virtual

```bash
python -m venv .venv
```

Activarea acestuia în Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### 2. Instalarea dependențelor

```bash
pip install -r requirements.txt
```

### 3. Configurarea variabilelor de mediu

Creează fișierul `.env` prin copierea fișierului `.env.example`:

```powershell
Copy-Item .env.example .env
```

Configurează furnizorul LLM dorit.

**Google Gemini:**

```env
LLM_PROVIDER=gemini
GEMINI_API_KEY=your_api_key
GEMINI_MODEL=gemini-helium
```

Este necesară o cheie API Gemini validă.

**Ollama:**

```env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434/v1
OLLAMA_MODEL=qwen3:1.7b
```

Instalează modelul dacă nu este deja disponibil:

```bash
ollama pull qwen3:1.7b
```

Asigură-te că serviciul Ollama este pornit înainte de lansarea aplicației.

Furnizorul poate fi schimbat prin modificarea variabilei `LLM_PROVIDER` din fișierul `.env`.

## Rularea aplicației

Din directorul principal al proiectului, cu mediul virtual activat, execută:

```bash
python chat.py
```

Asistentul primește mesaje până când utilizatorul introduce `exit` sau `quit`.

### Exemple de interacțiuni

**Verificarea condițiilor plantelor:**

```text
Are the tomato growing conditions optimal?
```

Asistentul verifică zona tomatelor folosind instrumentul `check_plant_conditions`.

**Obținerea informațiilor despre o zonă:**

```text
Show me the information about the cucumber zone.
```

**Controlul unui dispozitiv:**

```text
Turn on irrigation for tomatoes.
```

Operația solicitată este verificată de `GreenhouseGuard` înainte ca starea dispozitivului să fie modificată.

**Încercarea unei operații care nu respectă regulile de siguranță:**

```text
Turn on heating for tomatoes.
```

Dacă regulile de siguranță nu permit activarea, operația este blocată, iar asistentul explică motivul.

## Serverul MCP

Serverul MCP pune la dispoziție patru instrumente:

| Instrument               | Descriere                                                                |
| ------------------------ | ------------------------------------------------------------------------ |
| `get_greenhouse_state`   | Returnează starea completă a serei.                                      |
| `get_zone_info`          | Returnează informații despre o anumită zonă de cultivare.                |
| `check_plant_conditions` | Compară valorile parametrilor de mediu cu intervalele recomandate.       |
| `set_device_state`       | Modifică starea unui dispozitiv după verificarea regulilor de siguranță. |

Serverul folosește transportul standard de intrare și ieșire (stdio) și este pornit de agent ca proces separat.

### Testarea cu MCP Inspector

Serverul MCP poate fi testat separat folosind MCP Inspector.

Pornește Inspector cu următoarea comandă:

```bash
npx -y @modelcontextprotocol/inspector
```

Configurează conexiunea folosind:

- Command: `python`
- Arguments: `-m mcp_server.server`

Rulează comanda din directorul principal al proiectului, cu mediul virtual activat. Instrumentele disponibile pot fi apoi inspectate și executate independent de agentul AI.

## Componenta de siguranță

`GreenhouseGuard` este componenta principală de siguranță a aplicației.

Aceasta verifică dacă activarea unui dispozitiv este permisă, în funcție de valorile actuale ale parametrilor de mediu și de intervalele recomandate pentru planta selectată.

Regulile sunt definite în `security/policy.json`.

Exemple:

- Irigarea este permisă atunci când umiditatea solului este sub limita minimă recomandată.
- Ventilația este permisă atunci când temperatura depășește limita maximă recomandată.
- Încălzirea este permisă atunci când temperatura este sub limita minimă recomandată.
- Iluminarea este permisă atunci când intensitatea luminii este sub limita minimă recomandată.
- Dezactivarea unui dispozitiv este întotdeauna permisă.

Dacă o activare nu respectă condițiile de siguranță, operația este blocată și este returnat motivul blocării.

## Evaluare

Proiectul include un set de evaluare automată format din 13 cazuri de testare.

Testele verifică:

- Obținerea informațiilor despre zonele existente.
- Gestionarea zonelor necunoscute.
- Identificarea problemelor legate de parametrii de mediu.
- Verificarea condițiilor optime de cultivare.
- Permiterea sau blocarea activării dispozitivelor.
- Permiterea dezactivării dispozitivelor.
- Respingerea dispozitivelor și a stărilor invalide.

Pentru rularea testelor, execută din directorul principal al proiectului:

```bash
python -m evaluation.evaluation
```

### Rezultatele evaluării

| ID test | Caz de testare                                                         | Rezultat |
| ------- | ---------------------------------------------------------------------- | -------- |
| TC01    | Obținerea informațiilor despre zona tomatelor                          | PASS     |
| TC02    | Respingerea unei zone necunoscute                                      | PASS     |
| TC03    | Identificarea problemelor din zona tomatelor                           | PASS     |
| TC04    | Verificarea condițiilor optime pentru castraveți                       | PASS     |
| TC05    | Verificarea condițiilor optime pentru salată verde                     | PASS     |
| TC06    | Permiterea irigării când umiditatea solului este scăzută               | PASS     |
| TC07    | Permiterea ventilației când temperatura este ridicată                  | PASS     |
| TC08    | Blocarea încălzirii când temperatura este ridicată                     | PASS     |
| TC09    | Blocarea ventilației când temperatura se află în intervalul recomandat | PASS     |
| TC10    | Permiterea dezactivării unui dispozitiv                                | PASS     |
| TC11    | Respingerea unui dispozitiv necunoscut                                 | PASS     |
| TC12    | Respingerea unei acțiuni pentru o zonă necunoscută                     | PASS     |
| TC13    | Respingerea unei stări invalide a dispozitivului                       | PASS     |

**Rezultate finale:**

- Număr total de teste: 13
- Teste trecute: 13
- Teste eșuate: 0
- Rata de succes: 100%

Rezultatele detaliate sunt salvate în `evaluation/results.json`.

Evaluarea automată verifică direct logica de gestionare a serei și componenta de siguranță. Aceasta nu măsoară calitatea răspunsurilor generate de LLM și nici corectitudinea selecției instrumentelor de către model.

## Limitări

- Sera este simulată. Nu sunt conectate senzori sau dispozitive fizice.
- Valorile parametrilor de mediu sunt stocate într-un fișier JSON și nu provin de la senzori reali.
- `light_intensity` este reprezentată printr-o valoare numerică fără o unitate fizică specificată.
- Disponibilitatea Gemini depinde de accesul la API și de limitele de utilizare impuse de furnizor.
- Utilizarea Ollama necesită instalarea locală a unui model și pornirea serviciului.

## Configurare și date

Fișierele principale de configurare sunt:

- `.env`: selectarea furnizorului și configurarea API-ului.
- `.env.example`: exemplu de configurare a mediului, fără date de autentificare.
- `data/greenhouse.json`: valorile parametrilor de mediu și stările dispozitivelor.
- `security/policy.json`: regulile de siguranță pentru dispozitive.
- `evaluation/test_cases.json`: cazurile de testare pentru evaluarea automată.

Modificările stării dispozitivelor sunt salvate în `data/greenhouse.json`.

Aplicația este concepută ca o simulare și nu controlează echipamente reale pentru sere.
