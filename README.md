# ShopSphere - Role-Based E-Commerce Platform

A full-stack, role-based e-commerce web application built with **Flask** (REST API backend), **Streamlit** (frontend UI), **SQLAlchemy** (SQLite locally / PostgreSQL in production), **Cloudinary** (product image uploads), and **Razorpay Test Mode** (order creation and payment signature verification).

---

## Tech Stack

- **Frontend:** Streamlit (`streamlit`, `requests`, Razorpay Checkout JS component)
- **Backend:** Flask (`Flask`, `Flask-SQLAlchemy`, `Flask-CORS`, `PyJWT`, `bcrypt`)
- **Database:** SQLite (default local) / PostgreSQL (production via `DATABASE_URL`)
- **Image Storage:** Cloudinary (`cloudinary`)
- **Payments:** Razorpay Test Mode (`razorpay`)

---

## Live URLs

- **Live Frontend (Streamlit Community Cloud):** https://e-commerce-platform-kumar.streamlit.app/
- **Live Backend (Render):** https://e-commerce-platform-1-exbo.onrender.com
- **API Health Check:** https://e-commerce-platform-1-exbo.onrender.com/api/health
- **Implementation Report:** See [IMPLEMENTATION_REPORT.md](IMPLEMENTATION_REPORT.md)

---

## Test Login Credentials

The backend automatically seeds demo accounts and 6 sample products on first startup (`backend/seed.py`):

| Role | Email | Password |
|---|---|---|
| **Admin** | `admin@example.com` | `admin123` |
| **Sales Person** | `sales@example.com` | `sales123` |
| **User** | `user@example.com` | `user123` |

---

## Environment Variables (`.env.example`)

Copy `.env.example` to `.env` in the project root and set these keys (never commit `.env` with real secrets):

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Flask application secret key |
| `JWT_SECRET_KEY` | Secret key used to sign and verify JWT tokens |
| `DATABASE_URL` | Defaults to local SQLite (`sqlite:///ecommerce.db`); set PostgreSQL URI on Render |
| `CLOUDINARY_CLOUD_NAME` | Cloudinary account cloud name |
| `CLOUDINARY_API_KEY` | Cloudinary API key for direct image uploads |
| `CLOUDINARY_API_SECRET` | Cloudinary API secret |
| `RAZORPAY_KEY_ID` | Razorpay Test Mode Key ID (`rzp_test_...`) |
| `RAZORPAY_KEY_SECRET` | Razorpay Test Mode Key Secret |
| `BACKEND_URL` | Backend base URL used by Streamlit (`http://127.0.0.1:5000` locally or Render URL in production) |

---

## Setup & Installation Steps

### 1. Clone the Repository
```bash
git clone https://github.com/kumar-shanu-1881/E-commerce-Platform.git
cd E-commerce-Platform
```

### 2. Install Dependencies
```bash
python -m pip install -r backend/requirements.txt
python -m pip install -r frontend/requirements.txt
```

### 3. Configure Environment Variables
```bash
cp .env.example .env
# Open .env and add your Cloudinary and Razorpay Test Mode credentials
```

### 4. Start the Flask Backend
```bash
cd backend
python app.py
```
The Flask server runs at `http://127.0.0.1:5000`, creates database tables automatically, and seeds the demo accounts and sample products.

### 5. Start the Streamlit Frontend
In a second terminal:
```bash
cd frontend
python -m streamlit run app.py
```
Open `http://localhost:8501` in your browser.

### 6. Run Backend Tests
```bash
cd backend
python -m pytest test_app.py -v
```

---

## Screenshots

### Browse Products & Search/Filters
![Browse Products](screenshots/browse_products.png)

### Role-Adaptive Navigation & Auth Menu
![Navigation Menu](screenshots/navigation_menu.png)

### Admin Dashboard (Sales Stats, Orders & User Roles)
![Admin Dashboard](screenshots/admin_dashboard.png)

---

## Feature Completion Summary

| Feature | Implementation Summary |
|---|---|
| **Authentication** | JWT-based authentication (`PyJWT`) with `bcrypt` password hashing and `/api/auth/register`, `/api/auth/login`, `/api/auth/me`. |
| **Role-Based Access** | Backend `@login_required` and `@role_required` decorators plus seller ownership checks (`401`/`403` JSON errors), paired with role-adaptive Streamlit menus. |
| **Product CRUD + Cloudinary** | Public search, category, and price filters; protected create/update/delete where Admins manage all products and Sales Persons manage only their own, uploading images directly to Cloudinary. |
| **Wishlist** | Add/remove wishlist items and move saved products directly to the cart. |
| **Cart** | Add to cart with stock checks, update item quantities, remove items, and show total item count in the sidebar. |
| **Razorpay Checkout** | Creates Razorpay test orders from server-calculated cart totals, opens Razorpay Checkout JS in Streamlit, and verifies the HMAC-SHA256 signature before saving the order and clearing the cart. |
| **Order History & Dashboards** | Users view their own orders; Sales Persons view orders containing their products; Admins view sales stats, update order statuses, and manage user roles. |
| **Deployment** | Backend deployed on Render (`gunicorn`); Streamlit frontend deployed on Streamlit Community Cloud connected via `BACKEND_URL`. |

### Detailed Feature Breakdown

1. **Authentication & Role-Based Access Control**
   - *What was implemented:* Register/login endpoints (`backend/auth.py`), `bcrypt` password hashing, JWT token issuance, and `@login_required` / `@role_required` route guards. Self-registration is restricted to `user` and `sales_person` (attempting to sign up as `admin` returns `403`).
   - *How it works:* On login, Flask returns a signed 24-hour JWT stored in Streamlit `st.session_state`. Every protected API request sends `Authorization: Bearer <token>`, which the backend verifies before loading the user and checking their role.
   - *Limitations:* Tokens expire after 24 hours and require re-login (no refresh-token rotation implemented).

2. **Product CRUD & Cloudinary Image Upload**
   - *What was implemented:* Public product listing with keyword search, category filter, and min/max price range (`GET /api/products`), plus protected `POST`, `PUT`, and `DELETE` endpoints (`backend/products.py`) and seller UI (`frontend/seller.py`).
   - *How it works:* Uploaded image files (`request.files["image"]`) are streamed straight to `cloudinary.uploader.upload` without saving raw files on the server, storing only the returned `secure_url` in the database. Non-admin sellers can only edit or delete products where `product.seller_id == current_user.id`.
   - *Assumptions:* Valid `CLOUDINARY_*` environment variables must be configured for live image uploads.

3. **Wishlist & Shopping Cart**
   - *What was implemented:* Wishlist add/remove/move-to-cart and cart add/update-quantity/remove (`backend/cart_wishlist.py`, `frontend/shop.py`), with live `Cart (N)` item count in the sidebar.
   - *How it works:* Cart additions and quantity updates validate against `product.stock` on the backend and compute line-item subtotals and cart totals server-side.
   - *Limitations:* Cart and wishlist actions require logging in first.

4. **Razorpay Checkout (Test Mode)**
   - *What was implemented:* `/api/orders/create-razorpay-order` and `/api/orders/verify-payment` (`backend/orders.py`), plus an embedded Razorpay Checkout JS widget and manual fallback form in `frontend/shop.py`.
   - *How it works:* The backend calculates the order total from the user's database cart in INR paise, creates a Razorpay order, and returns the `razorpay_order_id`. After checkout in the Razorpay test popup, `/api/orders/verify-payment` verifies `razorpay_signature` via `client.utility.verify_payment_signature(...)`, creates `Order` and `OrderItem` records, deducts product stock, and clears the cart.
   - *Assumptions / Limitations:* Live test checkout requires valid `RAZORPAY_KEY_ID` and `RAZORPAY_KEY_SECRET` (`rzp_test_...`) set on Render; in browsers that block cross-origin `fetch` inside the Streamlit iframe, the manual verification expander lets you submit the returned payment IDs directly.

5. **Order History & Role Dashboards**
   - *What was implemented:* Customer order history (`/api/orders/my`), Sales Person order view (`/api/orders/sales`), and Admin dashboard (`/api/admin/stats`, `/api/admin/orders`, `/api/admin/users`).
   - *How it works:* `OrderItem` snapshots `product_name`, `price_at_purchase`, and `seller_id` at checkout so seller views and buyer history remain accurate even if a product changes later. Admins can update order statuses (`paid`, `processing`, `shipped`, `delivered`, `cancelled`) and promote/demote user roles.

6. **Deployment**
   - *What was implemented:* Render configuration (`backend/Procfile`, `render.yaml`) and Streamlit Community Cloud configuration (`frontend/.streamlit/config.toml`).
   - *How it works:* Streamlit reads `BACKEND_URL` from `.env` or `st.secrets` to communicate with the Flask API hosted on Render.
   - *Assumptions / Limitations:* Because Streamlit uses a persistent WebSocket server rather than static JS/serverless routes, the frontend is hosted on **Streamlit Community Cloud** instead of Vercel.
