# ResendLeads

**Instagram lead scraper + email & SMS campaign tool**

Extract potential clients from Instagram using hashtags, then reach them via email or SMS. Built for startups, agencies, and businesses that want to grow their customer base.

> **SMS campaigns are optional.** You can use ResendLeads purely for lead extraction and export, without ever sending a campaign.

---

## Features

- **Instagram scraper** — extracts emails, phone numbers, and profiles from any hashtag
- **Email campaigns** — send personalized HTML emails via [Resend](https://resend.com)
- **SMS campaigns** — send SMS using your [ResendSMS](https://resendsms.com) API key
- **Web dashboard** — control everything from a local browser UI at `http://localhost:5055`
- **CSV export** — download all leads as a spreadsheet
- **Smart rate limiting** — configurable delays to avoid Instagram restrictions

---

## Requirements

- Python 3.10+
- An Instagram account (business account recommended)
- [Resend](https://resend.com) API key *(for email campaigns)*
- [ResendSMS](https://resendsms.com) API key *(for SMS campaigns — optional)*

---

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/drophack666/ResendLeads.git
cd ResendLeads
```

### 2. Create a virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure credentials

Copy the example config and fill in your credentials:

```bash
cp config.example.json config.json
```

Edit `config.json`:

```json
{
  "email": {
    "resend_api_key": "re_YOUR_KEY",
    "from": "You <hello@yourdomain.com>",
    "subject": "Your campaign subject"
  },
  "sms": {
    "enabled": false,
    "api_url": "https://resendsms.com",
    "api_key": "YOUR_RESENDSMS_API_KEY",
    "sender_id": "YourBrand",
    "message": "Hi {{first_name}}, check us out at https://yoursite.com"
  },
  "instagram": {
    "username": "your_instagram_user",
    "password": "your_password"
  },
  "scraping": {
    "hashtags": ["realestate", "startup", "entrepreneur"],
    "only_business_accounts": true,
    "min_followers": 100
  }
}
```

### 5. Customize your email template

Edit `templates/email_template.html` with your campaign message.
Available placeholders: `{{first_name}}`, `{{name}}`, `{{username}}`, `{{website}}`, `{{phone}}`, `{{followers}}`

### 6. Start the dashboard

```bash
# Windows
start.bat

# macOS / Linux
python3 app.py
```

Open **http://localhost:5055** in your browser.

---

## Usage

### Step 1 — Add hashtags
Go to **Settings → Scraper Settings** and add the hashtags relevant to your niche (e.g. `realestate`, `startup`, `fitness`).

### Step 2 — Start the scraper
Click **Start Scraper** in the Dashboard. The scraper will run in the background and populate the Leads table.

### Step 3 — Review leads
Go to the **Leads** tab, filter by "Has Email" or "Has Phone", search by name/bio, and delete irrelevant profiles.

### Step 4 — Run campaigns *(optional)*

**Email campaign:**
Set your Resend API key and email template in Settings, then go to **Email Campaign → Start**.

**SMS campaign:**
Enable SMS in Settings, add your ResendSMS API key, write your message, then go to **SMS Campaign → Start**.
Get your API key at [resendsms.com](https://resendsms.com) → Settings → API Key.

### Step 5 — Export
Click **Export CSV** in the Leads tab to download all leads as a spreadsheet.

---

## Configuration reference

| Key | Description |
|-----|-------------|
| `email.resend_api_key` | Your Resend API key |
| `email.from` | Sender name and email |
| `email.subject` | Email subject line |
| `sms.enabled` | `true` to enable SMS campaigns |
| `sms.api_key` | Your ResendSMS API key |
| `sms.sender_id` | Alphanumeric sender ID (max 11 chars) |
| `sms.message` | SMS template with `{{first_name}}` etc. |
| `instagram.username` | Instagram username |
| `instagram.password` | Instagram password |
| `instagram.session_id` | Session ID (alternative to password) |
| `scraping.hashtags` | List of hashtags to scrape |
| `scraping.only_business_accounts` | Only extract business profiles |
| `scraping.min_followers` | Minimum follower count |
| `scraping.amount_per_hashtag` | Max leads per hashtag |

---

## Tips

- Use `session_id` instead of username/password to avoid login challenges. Get it from your browser cookies (`sessionid` key on instagram.com).
- Start with a small hashtag list and short `amount_per_hashtag` (e.g. 20) to test.
- The scraper saves progress every 10 leads — safe to stop and resume.
- SMS credits are consumed from your ResendSMS balance. Buy credits at [resendsms.com](https://resendsms.com).

---

## License

MIT — free to use, modify, and distribute.

---

---

# ResendLeads — Español

**Extractor de leads de Instagram + herramienta de campañas por email y SMS**

Extrae potenciales clientes de Instagram usando hashtags y contáctalos por email o SMS. Diseñado para startups, agencias y negocios que quieren crecer su base de clientes.

> **Las campañas SMS son opcionales.** Puedes usar ResendLeads únicamente para extracción y exportación de leads, sin enviar ninguna campaña.

---

## Características

- **Scraper de Instagram** — extrae emails, teléfonos y perfiles desde hashtags
- **Campañas de email** — envía emails HTML personalizados via [Resend](https://resend.com)
- **Campañas de SMS** — envía SMS usando tu API key de [ResendSMS](https://resendsms.com)
- **Dashboard web** — controla todo desde tu navegador en `http://localhost:5055`
- **Exportación CSV** — descarga todos los leads como hoja de cálculo
- **Rate limiting inteligente** — delays configurables para evitar restricciones de Instagram

---

## Requisitos

- Python 3.10+
- Una cuenta de Instagram (recomendado: cuenta de empresa)
- API key de [Resend](https://resend.com) *(para campañas de email)*
- API key de [ResendSMS](https://resendsms.com) *(para campañas SMS — opcional)*

---

## Instalación

### 1. Clonar el repositorio

```bash
git clone https://github.com/drophack666/ResendLeads.git
cd ResendLeads
```

### 2. Crear un entorno virtual

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 4. Configurar credenciales

Copia el archivo de ejemplo y completa tus datos:

```bash
cp config.example.json config.json
```

Edita `config.json` con tus credenciales de Instagram, Resend y ResendSMS.

### 5. Personalizar la plantilla de email

Edita `templates/email_template.html` con el mensaje de tu campaña.
Variables disponibles: `{{first_name}}`, `{{name}}`, `{{username}}`, `{{website}}`, `{{phone}}`

### 6. Iniciar el dashboard

```bash
# Windows
start.bat

# macOS / Linux
python3 app.py
```

Abre **http://localhost:5055** en tu navegador.

---

## Uso

### Paso 1 — Agregar hashtags
Ve a **Settings → Scraper Settings** y agrega los hashtags de tu nicho (ej: `realestate`, `startup`, `fitness`).

### Paso 2 — Iniciar el scraper
Haz clic en **Start Scraper** en el Dashboard. El scraper corre en segundo plano y llena la tabla de Leads.

### Paso 3 — Revisar leads
Ve a la pestaña **Leads**, filtra por "Has Email" o "Has Phone", busca por nombre/bio y elimina perfiles irrelevantes.

### Paso 4 — Ejecutar campañas *(opcional)*

**Campaña de email:**
Configura tu API key de Resend y tu plantilla de email en Settings, luego ve a **Email Campaign → Start**.

**Campaña de SMS:**
Activa SMS en Settings, agrega tu API key de ResendSMS, escribe tu mensaje, luego ve a **SMS Campaign → Start**.
Obtén tu API key en [resendsms.com](https://resendsms.com) → Settings → API Key.

### Paso 5 — Exportar
Haz clic en **Export CSV** en la pestaña Leads para descargar todos los leads.

---

## Consejos

- Usa `session_id` en lugar de usuario/contraseña para evitar verificaciones de Instagram. Encuéntralo en las cookies de tu navegador (clave `sessionid` en instagram.com).
- Comienza con pocos hashtags y `amount_per_hashtag` bajo (ej: 20) para probar.
- El scraper guarda el progreso cada 10 leads — puedes detenerlo y reanudar.
- Los créditos SMS se descuentan de tu saldo en ResendSMS. Recarga en [resendsms.com](https://resendsms.com).

---

## Licencia

MIT — libre para usar, modificar y distribuir.
