import hashlib
import hmac
import io
import pytest
import razorpay

from app import app
from auth import hash_password
from models import User, db


@pytest.fixture
def client():
    app.config["TESTING"] = True
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    app.config["JWT_SECRET_KEY"] = "test-secret"
    app.config["RAZORPAY_KEY_ID"] = "rzp_test_demo"
    app.config["RAZORPAY_KEY_SECRET"] = "test_secret_123"

    with app.app_context():
        db.drop_all()
        db.create_all()

        admin = User(name="Admin", email="admin@test.com", password_hash=hash_password("pass123"), role="admin")
        sales1 = User(name="Sales1", email="sales1@test.com", password_hash=hash_password("pass123"), role="sales_person")
        sales2 = User(name="Sales2", email="sales2@test.com", password_hash=hash_password("pass123"), role="sales_person")
        buyer = User(name="Buyer", email="buyer@test.com", password_hash=hash_password("pass123"), role="user")
        db.session.add_all([admin, sales1, sales2, buyer])
        db.session.commit()

        yield app.test_client()
        db.drop_all()


def login_as(client, email):
    res = client.post("/api/auth/login", json={"email": email, "password": "pass123"})
    assert res.status_code == 200
    return res.get_json()["token"]


def test_cannot_signup_as_admin(client):
    res = client.post("/api/auth/register", json={
        "name": "Test",
        "email": "test@test.com",
        "password": "password123",
        "role": "admin",
    })
    assert res.status_code == 403


def test_user_blocked_from_admin_and_seller_routes(client):
    token = login_as(client, "buyer@test.com")
    headers = {"Authorization": f"Bearer {token}"}

    res1 = client.post("/api/products", headers=headers, json={
        "name": "Test Item",
        "category": "Tech",
        "price": 100,
        "image_url": "https://example.com/a.jpg",
    })
    assert res1.status_code == 403

    res2 = client.get("/api/admin/stats", headers=headers)
    assert res2.status_code == 403


def test_sales_person_ownership_and_cloudinary(client, monkeypatch):
    monkeypatch.setattr(
        "products.upload_to_cloudinary",
        lambda f: "https://res.cloudinary.com/demo/image/upload/item.jpg",
    )

    s1_token = login_as(client, "sales1@test.com")
    s2_token = login_as(client, "sales2@test.com")
    admin_token = login_as(client, "admin@test.com")

    res = client.post(
        "/api/products",
        headers={"Authorization": f"Bearer {s1_token}"},
        data={
            "name": "USB Hub",
            "category": "Electronics",
            "price": "1200",
            "stock": "5",
            "image": (io.BytesIO(b"img-bytes"), "hub.png"),
        },
        content_type="multipart/form-data",
    )
    assert res.status_code == 201
    pid = res.get_json()["product"]["id"]

    # Another sales person cannot edit or delete it
    assert client.put(
        f"/api/products/{pid}",
        headers={"Authorization": f"Bearer {s2_token}"},
        json={"price": 500},
    ).status_code == 403

    assert client.delete(
        f"/api/products/{pid}",
        headers={"Authorization": f"Bearer {s2_token}"},
    ).status_code == 403

    # Admin can edit any product
    assert client.put(
        f"/api/products/{pid}",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"price": 1100},
    ).status_code == 200


def test_cart_wishlist_and_razorpay_verify(client, monkeypatch):
    s1_token = login_as(client, "sales1@test.com")
    prod = client.post(
        "/api/products",
        headers={"Authorization": f"Bearer {s1_token}"},
        json={
            "name": "Lamp",
            "category": "Home & Kitchen",
            "price": 500,
            "stock": 5,
            "image_url": "https://res.cloudinary.com/demo/image/upload/lamp.jpg",
        },
    ).get_json()["product"]

    token = login_as(client, "buyer@test.com")
    headers = {"Authorization": f"Bearer {token}"}

    assert client.post("/api/wishlist", headers=headers, json={"product_id": prod["id"]}).status_code == 201
    assert client.post("/api/cart", headers=headers, json={"product_id": prod["id"], "quantity": 2}).status_code == 201

    class FakeOrder:
        def create(self, payload):
            return {"id": "order_test_123"}

    rzp = razorpay.Client(auth=("rzp_test_demo", "test_secret_123"))
    rzp.order = FakeOrder()
    monkeypatch.setattr("orders.get_razorpay_client", lambda: (rzp, "rzp_test_demo"))

    order_res = client.post("/api/orders/create-razorpay-order", headers=headers)
    assert order_res.status_code == 201

    # Wrong signature should fail
    bad = client.post("/api/orders/verify-payment", headers=headers, json={
        "razorpay_order_id": "order_test_123",
        "razorpay_payment_id": "pay_test_456",
        "razorpay_signature": "wrong_sig",
    })
    assert bad.status_code == 400

    # Valid signature should pass and clear cart
    msg = b"order_test_123|pay_test_456"
    sig = hmac.new(b"test_secret_123", msg, hashlib.sha256).hexdigest()

    good = client.post("/api/orders/verify-payment", headers=headers, json={
        "razorpay_order_id": "order_test_123",
        "razorpay_payment_id": "pay_test_456",
        "razorpay_signature": sig,
        "shipping_address": "MG Road, Bengaluru",
    })
    assert good.status_code == 201
    assert client.get("/api/cart", headers=headers).get_json()["total_items"] == 0
