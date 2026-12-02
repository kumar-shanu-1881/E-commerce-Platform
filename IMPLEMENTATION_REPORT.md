# Implementation Report

## 1. Features Completed

- **Database Schema (`backend/models.py`)**: Created tables for `User`, `Product`, `CartItem`, `WishlistItem`, `Order`, and `OrderItem`.
- **Authentication & RBAC (`backend/auth.py`)**: Password hashing with `bcrypt`, JWT token generation, login/register endpoints (blocking `admin` self-registration), and `@login_required` / `@role_required` decorators.
- **Product CRUD & Cloudinary (`backend/products.py`)**: Search, category, and price filters on `GET /api/products`, direct image upload to Cloudinary without saving files locally, and ownership checks so a `sales_person` can only edit or delete their own products.
- **Wishlist & Cart (`backend/cart_wishlist.py`)**: Add/remove wishlist items and cart endpoints with stock validation and quantity updates.
- **Razorpay Test Mode Checkout (`backend/orders.py`, `frontend/shop.py`)**: Backend calculates cart total, creates a Razorpay order, opens Razorpay Checkout JS inside Streamlit, and verifies the payment signature on `/api/orders/verify-payment` before saving the order and clearing the cart.
- **Role Dashboards (`backend/admin.py`, `frontend/seller.py`, `frontend/admin.py`)**:
  - Users can check their order history.
  - Sales Persons can add/manage their products and view orders containing their products.
  - Admins can view sales stats, update order statuses, and change user roles.

## 2. How Each Feature Was Implemented

- **Backend Access Control**: Every protected Flask route checks the `Authorization: Bearer <token>` header and verifies the user's role in the database. Trying to call seller or admin endpoints as a normal user returns HTTP `403`.
- **Image Uploads**: In `backend/products.py`, uploaded files from `request.files["image"]` are sent directly to `cloudinary.uploader.upload`, and only the returned `secure_url` is saved in SQLite/PostgreSQL.
- **Payment Security**: Total order amount is calculated on the backend from the database prices. After checkout, `verify_payment_signature` checks the HMAC-SHA256 signature returned by Razorpay before creating the `Order` and clearing `CartItem` rows.
- **Frontend UI**: Built in Streamlit (`frontend/app.py`, `shop.py`, `seller.py`, `admin.py`), showing navigation items based on the logged-in user's role and displaying the live cart item count in the sidebar.

## 3. Challenges Faced and Solutions

1. **Opening Razorpay Popup in Streamlit**: Streamlit does not run client-side JavaScript directly from Python callbacks. I used `streamlit.components.v1.html` to embed Razorpay's `checkout.js` modal and send the payment response to `/api/orders/verify-payment` via `fetch()`, plus added a manual verification form as a backup.
2. **Keeping Order History Accurate**: If a seller updates a product's price or deletes a product later, old orders shouldn't break. Adding an `OrderItem` table that copies `product_name`, `price_at_purchase`, and `seller_id` at checkout solved this.
3. **Frontend Deployment Choice**: Because the project uses Streamlit instead of a React/Next.js frontend, `frontend/app.py` is configured for Streamlit Community Cloud or Render instead of Vercel, while pointing `BACKEND_URL` to the Flask Render URL.

## 4. Live URLs & Known Limitations

- **Live Backend URL (Render):** https://e-commerce-platform-1-exbo.onrender.com
- **Live Frontend URL (Streamlit Community Cloud):** https://e-commerce-platform-kumar.streamlit.app/
- **Frontend Hosting Note:** Because the project uses Streamlit (which requires persistent WebSockets), the frontend is deployed on Streamlit Community Cloud instead of Vercel.
- **Razorpay & Cloudinary Keys on Render:** Live testing on Streamlit Cloud verified login, cart, and Admin Dashboard; clicking **Checkout with Razorpay** currently returns `Razorpay order creation failed: Authentication failed` until valid Razorpay Test Mode keys (`RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`) and Cloudinary keys are configured in Render Environment Variables.
- **Screenshots:** Live screenshots of Browse Products, Navigation Menu, and Admin Dashboard are included in `screenshots/` and embedded in `README.md`.

## 5. Test Credentials

| Role | Email | Password |
|---|---|---|
| Admin | `admin@example.com` | `admin123` |
| Sales Person | `sales@example.com` | `sales123` |
| User | `user@example.com` | `user123` |
