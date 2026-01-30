# Visual Expectation Gap AI — Backend (MVP)

This is a **FastAPI + MongoDB** backend for your Visual Expectation Gap AI frontend:

- Dashboard: recent analyses
- New Analysis: upload 2 images (brand vs customer)
- Results: score + insights + recommendation
- Workflow: Approve / Revise and persist decision

## Latest MVP choices (per your request)
- ✅ **Local MongoDB** (no cloud cost)
- ✅ **Local disk storage for images** (no S3)
- ✅ Image upload endpoint: `POST /api/v1/images/upload` (multipart)
- ✅ Analysis runs asynchronously using an **in-process task** (`asyncio.create_task`)
  - Great for a learning MVP
  - Not recommended for production (use Celery/RQ + Redis later)

---

## Quickstart

### 1) Start local MongoDB
Option A (recommended): Docker
```bash
docker compose up -d
```

Option B: run MongoDB locally on your machine on `mongodb://localhost:27017`.

### 2) Create a virtual environment & install deps
```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3) Configure env
Copy `.env.example` → `.env` and keep defaults for local dev:
```bash
cp .env.example .env
```

### 4) Run the API
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open API docs:
- `http://localhost:8000/api/v1/docs`

Uploads are served at:
- `http://localhost:8000/static/uploads/<filename>`

---

## End-to-end flow (matches your frontend)

### A) Create product
```bash
curl -X POST http://localhost:8000/api/v1/products \
  -H 'Content-Type: application/json' \
  -d '{"name":"Blue Kurti","sku":"SKU-123","category":"apparel"}'
```

### B) Upload brand image
```bash
curl -X POST 'http://localhost:8000/api/v1/images/upload?kind=brand' \
  -F 'file=@/path/to/brand.jpg'
```

### C) Upload customer image
```bash
curl -X POST 'http://localhost:8000/api/v1/images/upload?kind=customer' \
  -F 'file=@/path/to/customer.jpg'
```

### D) Create analysis (starts async processing)
```bash
curl -X POST http://localhost:8000/api/v1/analyses \
  -H 'Content-Type: application/json' \
  -d '{
        "product_id":"<product_id>",
        "brand_image_id":"<brand_image_id>",
        "customer_image_id":"<customer_image_id>",
        "title":"Listing vs Review Photo"
      }'
```

### E) Poll analysis until `completed`
```bash
curl http://localhost:8000/api/v1/analyses/<analysis_id>
```

### F) Approve / Revise
```bash
curl -X POST http://localhost:8000/api/v1/analyses/<analysis_id>/approve \
  -H 'Content-Type: application/json' \
  -d '{"notes":"Looks fine overall."}'
```

or
```bash
curl -X POST http://localhost:8000/api/v1/analyses/<analysis_id>/revise \
  -H 'Content-Type: application/json' \
  -d '{"reason_codes":["lighting","color"],"notes":"Listing looks brighter than reality."}'
```

---

## Where the “AI” lives
Baseline image checks (non-ML) in `app/services/analysis_engine.py`:
- brightness delta
- contrast delta
- color histogram distance (HSV)
- blur delta (variance of Laplacian)

Then a weighted score → `gap_score (0–100)` + templates generate insights.

---

## Project structure
```
app/
  main.py
  api/routes/        # health, products, images, analyses
  core/              # config, mongodb, ids
  schemas/           # pydantic request/response models
  services/          # analysis_engine, analysis_jobs, storage
data/uploads/        # stored images (gitignored in real project)
docker-compose.yml   # local MongoDB
SPEC.md              # detailed spec (updated for local storage)
```
