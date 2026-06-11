<div align="center">

# 📄 DocuMind Invoice

### Intelligent Invoice Processing Platform

*Upload → OCR → NLP Extraction → Analytics*

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18+-61DAFB?style=flat-square&logo=react&logoColor=white)](https://reactjs.org)
[![MongoDB](https://img.shields.io/badge/MongoDB-7.0-47A248?style=flat-square&logo=mongodb&logoColor=white)](https://mongodb.com)
[![TailwindCSS](https://img.shields.io/badge/TailwindCSS-3-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white)](https://tailwindcss.com)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=flat-square&logo=docker&logoColor=white)](https://docker.com)
[![License](https://img.shields.io/badge/License-MIT-22c55e?style=flat-square)](LICENSE)

<br/>

> **DocuMind Invoice** is a full-stack AI-powered platform that automatically extracts structured data from invoice documents using OCR and NLP, stores results in MongoDB, and visualizes insights through a modern analytics dashboard.

<br/>

![Dashboard Preview](docs/assets/dashboard-preview.png)

</div>

---

## ✨ Features

| Feature | Description |
|---|---|
| 📤 **Multi-format Upload** | PDF, PNG, JPG, TIFF — up to 20 MB, drag & drop UI |
| 🔍 **OCR Engine** | PaddleOCR with 300 DPI PDF rendering via PyMuPDF |
| 🧠 **NLP Pipeline** | Regex + spaCy NER — extracts invoice number, vendor, buyer, dates, amounts, line items |
| 🇮🇩 **Indonesian Support** | Handles IDR format, NPWP, Bahasa Indonesia field labels |
| 💾 **Document Storage** | Structured data in MongoDB + raw files in GridFS |
| 📊 **Analytics Dashboard** | Spending trends, vendor breakdown, confidence distribution |
| 📥 **Export** | Download all invoices as CSV or JSON |
| 🔐 **Auth** | JWT-based authentication |
| 🐳 **Dockerized** | One-command deployment with Docker Compose |
| 🧪 **Tested** | Unit + integration tests with pytest |

---

## 🏗️ Architecture

```
┌────────────────────────────────────────────────────┐
│              React + TailwindCSS                   │
│   Dashboard │ Invoice List │ Upload │ Analytics    │
└────────────────────┬───────────────────────────────┘
                     │ HTTP / REST
┌────────────────────▼───────────────────────────────┐
│                  FastAPI + Pydantic                │
│   /upload  /invoices  /analytics  /export  /auth  │
└───────────┬────────────────────────────┬───────────┘
            │                            │
┌───────────▼──────────┐   ┌────────────▼──────────┐
│   Processing Layer   │   │     Storage Layer     │
│  PaddleOCR (PDF/IMG) │   │  MongoDB  (documents) │
│  spaCy + Regex NLP   │   │  GridFS   (raw files) │
└──────────────────────┘   └───────────────────────┘
```

---

## 🗂️ Project Structure

```
documind-invoice/
├── backend/
│   ├── app/
│   │   ├── api/routes/          # upload.py · invoices.py · analytics.py · auth.py · export.py
│   │   ├── core/                # config.py · database.py · security.py
│   │   ├── models/              # invoice.py · user.py
│   │   ├── services/
│   │   │   ├── ocr/             # paddle_ocr.py · preprocessor.py
│   │   │   ├── nlp/             # extractor.py · patterns.py · ner.py
│   │   │   └── storage/         # mongo_client.py · gridfs_client.py
│   │   └── utils/               # logger.py · file_utils.py
│   ├── tests/                   # test_nlp.py · test_ocr.py · test_api.py
│   ├── main.py
│   └── requirements.txt
│
├── frontend/
│   └── src/
│       ├── components/ui/       # Toast.jsx
│       ├── pages/               # DashboardPage · InvoicesPage · UploadPage
│       └── services/            # api.js
│
├── docker/
│   ├── Dockerfile.backend
│   └── Dockerfile.frontend
│
├── docs/
│   ├── api-reference.md
│   └── data-pipeline.md
│
├── docker-compose.yml
├── docker-compose.dev.yml
└── .env.example
```

---

## ⚡ Quick Start

### Option A — Docker Compose (Recommended)

```bash
git clone https://github.com/frenwinlim/documind-invoice.git
cd documind-invoice

cp .env.example .env
docker-compose up --build
```

| Service | URL |
|---|---|
| Frontend Dashboard | http://localhost:3000 |
| Backend API | http://localhost:8000 |
| Swagger Docs | http://localhost:8000/docs |

### Option B — Local Development

**Prerequisites:** Python 3.10+, Node.js 18+, MongoDB 7.0

**Backend**
```bash
cd backend
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\Activate

pip install -r requirements-dev.txt
python -m spacy download en_core_web_sm

uvicorn main:app --reload --port 8080
```

**Frontend**
```bash
cd frontend
npm install
npm run dev                        # http://localhost:3000
```

**Default credentials:** `admin` / `admin123`

---

## 🧠 Extracted Invoice Fields

DocuMind automatically extracts the following fields:

```json
{
  "invoice_number": "INV-2024-001",
  "vendor": {
    "name": "PT. Maju Bersama",
    "address": "Jl. Sudirman No. 123, Jakarta",
    "tax_id": "01.234.567.8-901.000",
    "email": "info@majubersama.co.id",
    "phone": "+62 21 1234567"
  },
  "buyer": {
    "name": "PT. Teknologi Nusantara",
    "address": "Jl. Gatot Subroto No. 45, Jakarta"
  },
  "dates": {
    "issued": "2024-01-15",
    "due":    "2024-02-15"
  },
  "line_items": [
    {
      "description": "Software Development Service",
      "quantity": 1,
      "unit_price": 15000000,
      "total": 15000000
    }
  ],
  "amounts": {
    "subtotal": 15000000,
    "tax_rate": 11,
    "tax":      1650000,
    "discount": null,
    "total":    16650000,
    "currency": "IDR"
  },
  "extraction_confidence": 0.94
}
```

---

## 🔌 API Reference

Base URL: `http://localhost:8000/api/v1`

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/auth/login` | Get JWT access token |
| `POST` | `/upload/` | Upload & process invoice (async) |
| `GET` | `/invoices/` | List invoices (pagination + status filter) |
| `GET` | `/invoices/{id}` | Get invoice detail |
| `DELETE` | `/invoices/{id}` | Delete invoice |
| `PATCH` | `/invoices/{id}/tags` | Update tags |
| `GET` | `/analytics/summary` | Dashboard stats |
| `GET` | `/analytics/trends` | Monthly trends |
| `GET` | `/analytics/vendors` | Top vendors |
| `GET` | `/analytics/confidence-distribution` | Confidence histogram |
| `GET` | `/export/csv` | Download invoices as CSV |
| `GET` | `/export/json` | Download invoices as JSON |
| `GET` | `/health` | Health check |

Full interactive docs at `/docs` (Swagger UI) or `/redoc`.

---

## 🧪 Running Tests

```bash
cd backend
pytest tests/ -v --cov=app --cov-report=html
```

Coverage report is generated at `htmlcov/index.html`.

---

## 🗺️ Roadmap

- [x] PaddleOCR integration (PDF + image)
- [x] NLP extraction pipeline (EN + ID)
- [x] REST API with FastAPI
- [x] MongoDB + GridFS storage
- [x] React analytics dashboard
- [x] Export CSV / JSON
- [x] Docker Compose deployment
- [x] CI/CD with GitHub Actions
- [ ] Batch upload (multiple invoices at once)
- [ ] Email integration (auto-fetch from inbox)
- [ ] Fine-tuned NER model for Indonesian invoices
- [ ] Multi-tenant support

---

## 🤝 Contributing

Contributions are welcome!

```bash
# 1. Fork the repo
# 2. Create your branch
git checkout -b feature/your-feature

# 3. Commit your changes
git commit -m "feat: add your feature"

# 4. Push and open a Pull Request
git push origin feature/your-feature
```

Please read [CONTRIBUTING.md](CONTRIBUTING.md) for coding conventions and PR guidelines.

---

## 👤 Author

**Frenwin**

- 🎓 Data Science — Telkom University
- 💼 AI Engineer · Data Scientist · Full-Stack Developer
- 🔗 [LinkedIn](https://linkedin.com/in/frenwinlim)
- 🐙 [GitHub](https://github.com/frenwinlim)
- 📧 frenwinlim@gmail.com

---

## 📄 License

This project is licensed under the **MIT License** — see [LICENSE](LICENSE) for details.

---

<div align="center">

Made with ❤️ by Frenwin · Telkom University

</div>
