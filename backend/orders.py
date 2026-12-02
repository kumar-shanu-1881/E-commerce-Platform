from flask import Blueprint, current_app, g, jsonify, request
import razorpay
from razorpay.errors import SignatureVerificationError
from auth import login_required, role_required
from models import CartItem, Order, OrderItem, db

orders_bp = Blueprint("orders", __name__, url_prefix="/api/orders")


def get_razorpay_client():
    key_id = (current_app.config.get("RAZORPAY_KEY_ID") or "").strip()
    key_secret = (current_app.config.get("RAZORPAY_KEY_SECRET") or "").strip()
    if not key_id or not key_secret:
        return None, None
    return razorpay.Client(auth=(key_id, key_secret)), key_id


@orders_bp.route("/create-razorpay-order", methods=["POST"])
@login_required
def create_razorpay_order():
    cart_items = CartItem.query.filter_by(user_id=g.current_user.id).all()
    if not cart_items:
        return jsonify({"error": "Your cart is empty"}), 400

    total = 0.0
    for item in cart_items:
        if not item.product:
            return jsonify({"error": "Product in cart no longer exists"}), 400
        if item.quantity > item.product.stock:
            return jsonify({"error": f"Not enough stock for {item.product.name}"}), 400
        total += item.product.price * item.quantity

    total = round(total, 2)
    amount_paise = int(round(total * 100))

    client, key_id = get_razorpay_client()
    if not client:
        return jsonify({"error": "Razorpay test keys are missing in .env"}), 500

    try:
        rzp_order = client.order.create({
            "amount": amount_paise,
            "currency": "INR",
            "payment_capture": 1,
        })
    except Exception as e:
        return jsonify({"error": f"Razorpay order creation failed: {str(e)}"}), 502

    return jsonify({
        "razorpay_order_id": rzp_order["id"],
        "amount": total,
        "amount_paise": amount_paise,
        "currency": "INR",
        "key_id": key_id,
    }), 201


@orders_bp.route("/verify-payment", methods=["POST"])
@login_required
def verify_payment():
    data = request.get_json() or {}
    rzp_order_id = (data.get("razorpay_order_id") or "").strip()
    rzp_payment_id = (data.get("razorpay_payment_id") or "").strip()
    rzp_signature = (data.get("razorpay_signature") or "").strip()
    address = (data.get("shipping_address") or "Default Address").strip()

    if not rzp_order_id or not rzp_payment_id or not rzp_signature:
        return jsonify({"error": "Payment details are incomplete"}), 400

    client, _ = get_razorpay_client()
    if not client:
        return jsonify({"error": "Razorpay keys are missing"}), 500

    # Check Razorpay signature to prevent fake payment callbacks
    try:
        client.utility.verify_payment_signature({
            "razorpay_order_id": rzp_order_id,
            "razorpay_payment_id": rzp_payment_id,
            "razorpay_signature": rzp_signature,
        })
    except SignatureVerificationError:
        return jsonify({"error": "Invalid payment signature"}), 400
    except Exception as e:
        return jsonify({"error": f"Verification error: {str(e)}"}), 400

    existing = Order.query.filter_by(razorpay_order_id=rzp_order_id).first()
    if existing:
        return jsonify({"message": "Order already placed", "order": existing.to_dict()}), 200

    cart_items = CartItem.query.filter_by(user_id=g.current_user.id).all()
    if not cart_items:
        return jsonify({"error": "Cart is empty"}), 400

    total_amount = round(sum(item.product.price * item.quantity for item in cart_items), 2)

    order = Order(
        user_id=g.current_user.id,
        total_amount=total_amount,
        status="paid",
        shipping_address=address,
        razorpay_order_id=rzp_order_id,
        razorpay_payment_id=rzp_payment_id,
        razorpay_signature=rzp_signature,
    )
    db.session.add(order)
    db.session.flush()

    for item in cart_items:
        order_item = OrderItem(
            order_id=order.id,
            product_id=item.product.id,
            seller_id=item.product.seller_id,
            product_name=item.product.name,
            price_at_purchase=item.product.price,
            quantity=item.quantity,
        )
        db.session.add(order_item)
        item.product.stock = max(0, item.product.stock - item.quantity)

    # Clear user's cart once order is saved
    CartItem.query.filter_by(user_id=g.current_user.id).delete()
    db.session.commit()

    return jsonify({"message": "Order placed successfully", "order": order.to_dict()}), 201


@orders_bp.route("/my", methods=["GET"])
@login_required
def my_orders():
    orders = Order.query.filter_by(user_id=g.current_user.id).order_by(Order.created_at.desc()).all()
    return jsonify({"orders": [o.to_dict() for o in orders]}), 200


@orders_bp.route("/sales", methods=["GET"])
@role_required("admin", "sales_person")
def sales_orders():
    seller_items = OrderItem.query.filter_by(seller_id=g.current_user.id).all()
    seen_order_ids = sorted({item.order_id for item in seller_items}, reverse=True)

    result = []
    for oid in seen_order_ids:
        order = Order.query.get(oid)
        if not order:
            continue
        my_items = [item.to_dict() for item in order.items if item.seller_id == g.current_user.id]
        my_total = round(sum(i["subtotal"] for i in my_items), 2)
        result.append({
            "id": order.id,
            "buyer_name": order.buyer.name if order.buyer else "Unknown",
            "buyer_email": order.buyer.email if order.buyer else "",
            "status": order.status,
            "shipping_address": order.shipping_address,
            "created_at": order.created_at.isoformat() if order.created_at else None,
            "seller_total": my_total,
            "items": my_items,
        })

    return jsonify({"orders": result}), 200
