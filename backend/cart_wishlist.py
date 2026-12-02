from flask import Blueprint, g, jsonify, request
from auth import login_required
from models import CartItem, Product, WishlistItem, db

cart_bp = Blueprint("cart_wishlist", __name__, url_prefix="/api")


def get_cart_summary(user_id):
    items = CartItem.query.filter_by(user_id=user_id).order_by(CartItem.added_at.desc()).all()
    cart_list = [item.to_dict() for item in items]
    total_items = sum(item.quantity for item in items)
    total_amount = round(sum(entry["subtotal"] for entry in cart_list), 2)
    return {
        "cart": cart_list,
        "total_items": total_items,
        "total_amount": total_amount,
    }


@cart_bp.route("/wishlist", methods=["GET"])
@login_required
def get_wishlist():
    items = (
        WishlistItem.query.filter_by(user_id=g.current_user.id)
        .order_by(WishlistItem.added_at.desc())
        .all()
    )
    return jsonify({"wishlist": [item.to_dict() for item in items]}), 200


@cart_bp.route("/wishlist", methods=["POST"])
@login_required
def add_wishlist():
    data = request.get_json() or {}
    product_id = data.get("product_id")
    if not product_id:
        return jsonify({"error": "product_id is required"}), 400

    product = Product.query.get(product_id)
    if not product:
        return jsonify({"error": "Product not found"}), 404

    already = WishlistItem.query.filter_by(user_id=g.current_user.id, product_id=product_id).first()
    if already:
        return jsonify({"message": "Already in wishlist", "item": already.to_dict()}), 200

    item = WishlistItem(user_id=g.current_user.id, product_id=product_id)
    db.session.add(item)
    db.session.commit()
    return jsonify({"message": "Added to wishlist", "item": item.to_dict()}), 201


@cart_bp.route("/wishlist/<int:product_id>", methods=["DELETE"])
@login_required
def remove_wishlist(product_id):
    item = WishlistItem.query.filter_by(user_id=g.current_user.id, product_id=product_id).first()
    if not item:
        return jsonify({"error": "Item not in wishlist"}), 404

    db.session.delete(item)
    db.session.commit()
    return jsonify({"message": "Removed from wishlist"}), 200


@cart_bp.route("/cart", methods=["GET"])
@login_required
def get_cart():
    return jsonify(get_cart_summary(g.current_user.id)), 200


@cart_bp.route("/cart", methods=["POST"])
@login_required
def add_to_cart():
    data = request.get_json() or {}
    product_id = data.get("product_id")
    qty = data.get("quantity", 1)

    if not product_id:
        return jsonify({"error": "product_id is required"}), 400

    try:
        qty = int(qty)
    except (ValueError, TypeError):
        return jsonify({"error": "Quantity must be an integer"}), 400

    if qty <= 0:
        return jsonify({"error": "Quantity must be at least 1"}), 400

    product = Product.query.get(product_id)
    if not product:
        return jsonify({"error": "Product not found"}), 404

    cart_item = CartItem.query.filter_by(user_id=g.current_user.id, product_id=product_id).first()
    updated_qty = (cart_item.quantity + qty) if cart_item else qty

    if updated_qty > product.stock:
        return jsonify({"error": f"Only {product.stock} left in stock"}), 400

    if cart_item:
        cart_item.quantity = updated_qty
    else:
        cart_item = CartItem(user_id=g.current_user.id, product_id=product_id, quantity=qty)
        db.session.add(cart_item)

    db.session.commit()
    res = get_cart_summary(g.current_user.id)
    res["message"] = "Added to cart"
    return jsonify(res), 201


@cart_bp.route("/cart/<int:item_id>", methods=["PUT"])
@login_required
def update_cart(item_id):
    item = CartItem.query.get(item_id)
    if not item or item.user_id != g.current_user.id:
        return jsonify({"error": "Cart item not found"}), 404

    data = request.get_json() or {}
    try:
        qty = int(data.get("quantity", 1))
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid quantity"}), 400

    if qty <= 0:
        db.session.delete(item)
        db.session.commit()
        res = get_cart_summary(g.current_user.id)
        res["message"] = "Item removed from cart"
        return jsonify(res), 200

    if qty > item.product.stock:
        return jsonify({"error": f"Only {item.product.stock} left in stock"}), 400

    item.quantity = qty
    db.session.commit()
    res = get_cart_summary(g.current_user.id)
    res["message"] = "Quantity updated"
    return jsonify(res), 200


@cart_bp.route("/cart/<int:item_id>", methods=["DELETE"])
@login_required
def delete_cart_item(item_id):
    item = CartItem.query.get(item_id)
    if not item or item.user_id != g.current_user.id:
        return jsonify({"error": "Cart item not found"}), 404

    db.session.delete(item)
    db.session.commit()
    res = get_cart_summary(g.current_user.id)
    res["message"] = "Item removed"
    return jsonify(res), 200
