from auth import hash_password
from models import Product, User, db


def seed_data():
    # Only add sample data if database has no users yet
    if User.query.first() is not None:
        return

    admin = User(
        name="Admin User",
        email="admin@example.com",
        password_hash=hash_password("admin123"),
        role="admin",
    )
    sales1 = User(
        name="Rahul Sharma",
        email="sales@example.com",
        password_hash=hash_password("sales123"),
        role="sales_person",
    )
    sales2 = User(
        name="Priya Patel",
        email="priya.sales@example.com",
        password_hash=hash_password("sales123"),
        role="sales_person",
    )
    buyer = User(
        name="Aarav Verma",
        email="user@example.com",
        password_hash=hash_password("user123"),
        role="user",
    )

    db.session.add_all([admin, sales1, sales2, buyer])
    db.session.commit()

    products = [
        Product(
            name="Wireless Bluetooth Headphones",
            description="Over-ear wireless headphones with good bass and 30hr battery.",
            price=2499.0,
            category="Electronics",
            stock=15,
            image_url="https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=600",
            seller_id=sales1.id,
        ),
        Product(
            name="Mechanical Keyboard",
            description="75% RGB mechanical keyboard for coding and gaming.",
            price=3299.0,
            category="Electronics",
            stock=10,
            image_url="https://images.unsplash.com/photo-1511467687858-23d96c32e4ae?w=600",
            seller_id=sales1.id,
        ),
        Product(
            name="Classic Cotton Hoodie",
            description="Comfortable 100% cotton hoodie for daily wear.",
            price=1199.0,
            category="Fashion",
            stock=25,
            image_url="https://images.unsplash.com/photo-1556821840-3a63f95609a7?w=600",
            seller_id=sales2.id,
        ),
        Product(
            name="Running Shoes",
            description="Lightweight running sneakers with soft sole.",
            price=2799.0,
            category="Fashion",
            stock=12,
            image_url="https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=600",
            seller_id=sales2.id,
        ),
        Product(
            name="Ceramic Coffee Mug Set",
            description="Handmade ceramic pour-over coffee dripper and mug.",
            price=1499.0,
            category="Home & Kitchen",
            stock=18,
            image_url="https://images.unsplash.com/photo-1514432324607-a09d9b4aefdd?w=600",
            seller_id=sales1.id,
        ),
        Product(
            name="Python Web Dev Book",
            description="Beginner friendly book on Flask, APIs, and databases.",
            price=699.0,
            category="Books",
            stock=30,
            image_url="https://images.unsplash.com/photo-1544716278-ca5e3f4abd8c?w=600",
            seller_id=admin.id,
        ),
    ]

    db.session.add_all(products)
    db.session.commit()
