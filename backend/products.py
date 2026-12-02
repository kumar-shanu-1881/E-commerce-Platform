import cloudinary
import cloudinary.uploader
from flask import Blueprint, current_app, g, jsonify, request
from auth import role_required
from models import Product, db

products_bp = Blueprint("products", __name__, url_prefix="/api/products")


def upload_to_cloudinary(image_file):
    cloud_name = current_app.config.get("CLOUDINARY_CLOUD_NAME")
    api_key = current_app.config.get("CLOUDINARY_API_KEY")
    api_secret = current_app.config.get("CLOUDINARY_API_SECRET")

    if not cloud_name or not api_key or not api_secret:
        raise Exception("Cloudinary keys are missing in .env")

    cloudinary.config(
        cloud_name=cloud_name,
        api_key=api_key,
        api_secret=api_secret,
        secure=True,
    )
    res = cloudinary.uploader.upload(image_file, folder="ecommerce_products")
    return res["secure_url"]


@products_bp.route("", methods=["GET"])
def get_products():
    query = Product.query

    category = (request.args.get("category") or "").strip()
    search = (request.args.get("search") or "").strip()
    min_price = request.args.get("min_price")
    max_price = request.args.get("max_price")

    if category and category.lower() != "all":
        query = query.filter(Product.category.ilike(category))

    if search:
        like_str = f"%{search}%"
        query = query.filter(
            Product.name.ilike(like_str) | Product.description.ilike(like_str)
        )

    if min_price:
        try:
            query = query.filter(Product.price >= float(min_price))
        except ValueError:
            return jsonify({"error": "Invalid min_price"}), 400

    if max_price:
        try:
            query = query.filter(Product.price <= float(max_price))
        except ValueError:
            return jsonify({"error": "Invalid max_price"}), 400

    products = query.order_by(Product.created_at.desc()).all()
    return jsonify({"products": [p.to_dict() for p in products]}), 200


@products_bp.route("/categories", methods=["GET"])
def get_categories():
    all_cats = db.session.query(Product.category).distinct().all()
    categories = sorted([c[0] for c in all_cats if c[0]])
    return jsonify({"categories": categories}), 200


@products_bp.route("/my", methods=["GET"])
@role_required("admin", "sales_person")
def get_my_products():
    if g.current_user.role == "admin" and request.args.get("all") == "true":
        products = Product.query.order_by(Product.created_at.desc()).all()
    else:
        products = (
            Product.query.filter_by(seller_id=g.current_user.id)
            .order_by(Product.created_at.desc())
            .all()
        )
    return jsonify({"products": [p.to_dict() for p in products]}), 200


@products_bp.route("/<int:product_id>", methods=["GET"])
def get_single_product(product_id):
    product = Product.query.get(product_id)
    if not product:
        return jsonify({"error": "Product not found"}), 404
    return jsonify({"product": product.to_dict()}), 200


@products_bp.route("", methods=["POST"])
@role_required("admin", "sales_person")
def add_product():
    if request.content_type and "multipart/form-data" in request.content_type:
        data = request.form
    else:
        data = request.get_json() or {}

    name = (data.get("name") or "").strip()
    category = (data.get("category") or "").strip()
    description = (data.get("description") or "").strip()
    price = data.get("price")
    stock = data.get("stock", 10)

    if not name or not category or price is None:
        return jsonify({"error": "Name, category and price are required"}), 400

    try:
        price = float(price)
        stock = int(stock)
    except (ValueError, TypeError):
        return jsonify({"error": "Price and stock must be valid numbers"}), 400

    if price <= 0 or stock < 0:
        return jsonify({"error": "Price must be > 0 and stock >= 0"}), 400

    image_file = request.files.get("image")
    image_url = (data.get("image_url") or "").strip()

    if image_file and image_file.filename:
        try:
            image_url = upload_to_cloudinary(image_file)
        except Exception as e:
            return jsonify({"error": f"Image upload failed: {str(e)}"}), 500
    elif not image_url:
        return jsonify({"error": "Please upload a product image"}), 400

    product = Product(
        name=name,
        description=description,
        price=price,
        category=category,
        stock=stock,
        image_url=image_url,
        seller_id=g.current_user.id,
    )
    db.session.add(product)
    db.session.commit()

    return jsonify({"message": "Product added", "product": product.to_dict()}), 201


@products_bp.route("/<int:product_id>", methods=["PUT"])
@role_required("admin", "sales_person")
def edit_product(product_id):
    product = Product.query.get(product_id)
    if not product:
        return jsonify({"error": "Product not found"}), 404

    # Sales person can only update their own product
    if g.current_user.role != "admin" and product.seller_id != g.current_user.id:
        return jsonify({"error": "You can only edit your own products"}), 403

    if request.content_type and "multipart/form-data" in request.content_type:
        data = request.form
    else:
        data = request.get_json() or {}

    if data.get("name"):
        product.name = data.get("name").strip()
    if "description" in data:
        product.description = (data.get("description") or "").strip()
    if data.get("category"):
        product.category = data.get("category").strip()

    if "price" in data and str(data.get("price")).strip() != "":
        try:
            new_price = float(data.get("price"))
            if new_price <= 0:
                return jsonify({"error": "Price must be greater than 0"}), 400
            product.price = new_price
        except ValueError:
            return jsonify({"error": "Invalid price"}), 400

    if "stock" in data and str(data.get("stock")).strip() != "":
        try:
            new_stock = int(data.get("stock"))
            if new_stock < 0:
                return jsonify({"error": "Stock cannot be negative"}), 400
            product.stock = new_stock
        except ValueError:
            return jsonify({"error": "Invalid stock"}), 400

    image_file = request.files.get("image")
    if image_file and image_file.filename:
        try:
            product.image_url = upload_to_cloudinary(image_file)
        except Exception as e:
            return jsonify({"error": f"Image upload failed: {str(e)}"}), 500
    elif data.get("image_url"):
        product.image_url = data.get("image_url").strip()

    db.session.commit()
    return jsonify({"message": "Product updated", "product": product.to_dict()}), 200


@products_bp.route("/<int:product_id>", methods=["DELETE"])
@role_required("admin", "sales_person")
def delete_product(product_id):
    product = Product.query.get(product_id)
    if not product:
        return jsonify({"error": "Product not found"}), 404

    if g.current_user.role != "admin" and product.seller_id != g.current_user.id:
        return jsonify({"error": "You can only delete your own products"}), 403

    db.session.delete(product)
    db.session.commit()
    return jsonify({"message": "Product deleted"}), 200
