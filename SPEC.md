# Visual Expectation Gap AI — Backend Spec (FastAPI + MongoDB) [MVP]

## Latest MVP changes (January 2026)
1) **Images stored locally** on disk (not S3)
2) **MongoDB local instance** (docker-compose provided)
3) Upload method is **multipart**: `POST /api/v1/images/upload?kind=brand|customer`
4) Analysis runs as an **in-process async task** (`asyncio.create_task`)

---

## 1) Components

### 1.1 API Server (FastAPI)
Responsibilities:
- CRUD for Products
- Upload images and return image IDs + URLs
- Create analysis, return analysis ID and status
- Poll analysis results
- Approve/Revise workflow

### 1.2 MongoDB (local)
Collections:
- `products`
- `images`
- `analyses`

### 1.3 Local Disk Storage
- Files stored under `./data/uploads`
- Served by FastAPI StaticFiles at `/static/uploads/*`

### 1.4 Analysis Engine (baseline CV)
Implemented in `app/services/analysis_engine.py` using OpenCV:
- brightness delta
- contrast delta
- color histogram distance (HSV / Bhattacharyya)
- blur delta (variance of Laplacian)

### 1.5 Job Runner (MVP)
- `enqueue_analysis()` uses `asyncio.create_task()` to compute in background
- Writes results back to Mongo
- Status lifecycle:
  - `queued → processing → completed|failed`

---

## 2) Data Model

### 2.1 products
Fields:
- `_id`
- `name`, `sku`, `category`
- `created_at`, `updated_at`

Indexes:
- `{_id: -1}`
- `{sku: 1}` (optional)

### 2.2 images
Fields:
- `_id`
- `kind`: `brand|customer`
- `url`: public URL served by backend
- `local_path`: path on disk, used by analysis engine
- `content_type`, `size_bytes`
- `meta.width`, `meta.height`
- `created_at`

### 2.3 analyses
Fields:
- `_id`
- `product_id`
- `brand_image_id`, `customer_image_id`
- `status`: `queued|processing|completed|failed`
- `result`: `{ gap_score, risk_level, insights[], recommendation, explainability.metrics }`
- `review`: `{ decision, reason_codes, notes, reviewed_at }`
- `error`: `{ code, message }`
- `created_at`, `updated_at`

---

## 3) API Endpoints

Base: `/api/v1`

### 3.1 Health
- `GET /health` → `{ ok: true }`

### 3.2 Products
- `POST /products`
  - body: `{ name, sku?, category? }`
  - returns: product doc
- `GET /products?search?&limit?&cursor?`
  - cursor is last `_id` (string)
- `GET /products/{product_id}`

### 3.3 Images (Local upload)
- `POST /images/upload?kind=brand|customer`
  - multipart `file`
  - returns: `{ id, kind, url, content_type, size_bytes, width?, height?, created_at }`

Validation:
- types: jpeg/png/webp only
- size limit: `MAX_UPLOAD_MB` (default 10MB)

### 3.4 Analyses
- `POST /analyses`
  - body: `{ product_id, brand_image_id, customer_image_id, title? }`
  - returns: `{ id, status:'queued', review:{decision:'pending'}, created_at }`
- `GET /analyses?status?&decision?&product_id?&limit?&cursor?`
  - returns list items with: score/risk if completed
- `GET /analyses/{analysis_id}`
  - returns full analysis + `images.brand.url` and `images.customer.url`

### 3.5 Review workflow
Rules:
- Can only approve/revise if `status == completed`

- `POST /analyses/{id}/approve`
  - body: `{ notes? }`
  - sets `review.decision=approved`

- `POST /analyses/{id}/revise`
  - body: `{ reason_codes[], notes? }`
  - allowed reasons: `lighting,color,fit,background,cropping,quality`
  - sets `review.decision=needs_revision`

---

## 4) Scoring + Risk

### 4.1 Score
- Normalize each metric to 0–1
- Weighted sum → 0–100
  - brightness 0.25
  - contrast 0.15
  - color 0.35
  - blur 0.25

### 4.2 Risk level
- `0–30` → low
- `31–70` → medium
- `71–100` → high

### 4.3 Recommendation
- `high` → revise
- otherwise → approve

---

## 5) Production upgrades (later)
- Replace in-process tasks with Celery/RQ + Redis
- Move image storage to S3/Cloudinary
- Add auth + orgs + roles
- Add monitoring, audit events, and integrations (Shopify webhooks)
