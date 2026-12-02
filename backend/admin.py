from flask import Blueprint, g, jsonify, request
from auth import role_required
from models import Order, Product, User, db

admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")


@admin_bp.route("/stats", methods=["GET"])
@role_required("admin")
def get_stats():
    orders = Order.query.all()
    total_sales = sum(o.total_amount for o in orders if o.status != "cancelled")

    status_counts = {}
    for o in orders:
        status_counts[o.status] = status_counts.get(o.status, 0) + 1

    return jsonify({
        "stats": {
            "total_users": User.query.count(),
            "total_products": Product.query.count(),
            "total_orders": len(orders),
            "total_sales": round(total_sales, 2),
            "orders_by_status": status_counts,
        }
    }), 200


@admin_bp.route("/users", methods=["GET"])
@role_required("admin")
def get_users():
    users = User.query.order_by(User.created_at.desc()).all()
    return jsonify({"users": [u.to_dict() for u in users]}), 200


@admin_bp.route("/users/<int:user_id>/role", methods=["PUT"])
@role_required("admin")
def change_user_role(user_id):
    user = User.query.get(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    data = request.get_json() or {}
    new_role = (data.get("role") or "").strip().lower()
    if new_role not in ["admin", "sales_person", "user"]:
        return jsonify({"error": "Invalid role"}), 400

    if user.id == g.current_user.id and new_role != "admin":
        return jsonify({"error": "You cannot remove your own admin access"}), 400

    user.role = new_role
    db.session.commit()
    return jsonify({"message": "User role updated", "user": user.to_dict()}), 200


@admin_bp.route("/orders", methods=["GET"])
@role_required("admin")
def get_all_orders():
    orders = Order.query.order_by(Order.created_at.desc()).all()
    return jsonify({"orders": [o.to_dict() for o in orders]}), 200


@admin_bp.route("/orders/<int:order_id>/status", methods=["PUT"])
@role_required("admin")
def update_order_status(order_id):
    order = Order.query.get(order_id)
    if not order:
        return jsonify({"error": "Order not found"}), 404

    data = request.get_json() or {}
    new_status = (data.get("status") or "").strip().lower()
    allowed = ["paid", "processing", "shipped", "delivered", "cancelled"]
    if new_status not in allowed:
        return jsonify({"error": "Invalid order status"}), 400

    order.status = new_status
    db.session.commit()
    return jsonify({"message": "Order status updated", "order": order.to_dict()}), 200
