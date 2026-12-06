"""REST API for the Product Review Management System."""
from flask import Blueprint, g, jsonify, request

from .auth import make_token, require_roles
from .models import Category, Product, Review, User, db
from .ratings import product_summary

api = Blueprint("api", __name__, url_prefix="/api")


def error(message, code):
    return jsonify({"error": message}), code


def product_dict(product):
    return {
        "id": product.id,
        "name": product.name,
        "description": product.description,
        "category": product.category.name if product.category else None,
        "seller_id": product.seller_id,
        **product_summary(product),
    }


# ---------------------------------------------------------------- auth
@api.post("/auth/register")
def register():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    role = data.get("role", "customer")
    if not username or len(password) < 6:
        return error("username and a password of at least 6 characters are required", 400)
    if role not in ("customer", "seller"):
        return error("role must be 'customer' or 'seller'", 400)
    if User.query.filter_by(username=username).first():
        return error("username already taken", 409)
    user = User(username=username, role=role)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return jsonify(user.to_dict()), 201


@api.post("/auth/login")
def login():
    data = request.get_json(silent=True) or {}
    user = User.query.filter_by(username=data.get("username", "")).first()
    if user is None or not user.check_password(data.get("password", "")):
        return error("Invalid username or password", 401)
    return jsonify({"token": make_token(user), "user": user.to_dict()})


# ---------------------------------------------------- categories / products
@api.get("/categories")
def list_categories():
    return jsonify([c.to_dict() for c in Category.query.order_by(Category.name)])


@api.post("/categories")
@require_roles("admin")
def create_category():
    name = (request.get_json(silent=True) or {}).get("name", "").strip()
    if not name:
        return error("name is required", 400)
    if Category.query.filter_by(name=name).first():
        return error("category already exists", 409)
    category = Category(name=name)
    db.session.add(category)
    db.session.commit()
    return jsonify(category.to_dict()), 201


@api.get("/products")
def list_products():
    query = Product.query
    term = request.args.get("search", "").strip()
    if term:
        query = query.filter(Product.name.ilike(f"%{term}%"))
    category_id = request.args.get("category_id", type=int)
    if category_id:
        query = query.filter_by(category_id=category_id)
    return jsonify([product_dict(p) for p in query.order_by(Product.name).all()])


@api.get("/products/<int:product_id>")
def get_product(product_id):
    product = db.session.get(Product, product_id)
    if product is None:
        return error("product not found", 404)
    return jsonify(product_dict(product))


@api.post("/products")
@require_roles("seller", "admin")
def create_product():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    if not name:
        return error("name is required", 400)
    category_id = data.get("category_id")
    if category_id is not None and db.session.get(Category, category_id) is None:
        return error("category not found", 400)
    seller_id = g.user.id if g.user.role == "seller" else data.get("seller_id")
    product = Product(
        name=name,
        description=data.get("description", ""),
        category_id=category_id,
        seller_id=seller_id,
    )
    db.session.add(product)
    db.session.commit()
    return jsonify(product_dict(product)), 201


@api.put("/products/<int:product_id>")
@require_roles("seller", "admin")
def update_product(product_id):
    product = db.session.get(Product, product_id)
    if product is None:
        return error("product not found", 404)
    if g.user.role == "seller" and product.seller_id != g.user.id:
        return error("Access denied", 403)
    data = request.get_json(silent=True) or {}
    if data.get("name"):
        product.name = data["name"].strip()
    if "description" in data:
        product.description = data["description"]
    if data.get("category_id") and db.session.get(Category, data["category_id"]):
        product.category_id = data["category_id"]
    db.session.commit()
    return jsonify(product_dict(product))


# ------------------------------------------------------------- reviews
@api.get("/products/<int:product_id>/reviews")
def product_reviews(product_id):
    """Public list: approved reviews only (TC09)."""
    product = db.session.get(Product, product_id)
    if product is None:
        return error("product not found", 404)
    approved = [r.to_dict() for r in product.reviews if r.status == "approved"]
    return jsonify(approved)


@api.post("/products/<int:product_id>/reviews")
@require_roles("customer")
def submit_review(product_id):
    product = db.session.get(Product, product_id)
    if product is None:
        return error("product not found", 404)
    data = request.get_json(silent=True) or {}
    rating = data.get("rating")
    if not isinstance(rating, int) or isinstance(rating, bool) or not 1 <= rating <= 5:
        return error("rating must be a whole number from 1 to 5", 400)
    if Review.query.filter_by(product_id=product_id, customer_id=g.user.id).first():
        return error("you have already reviewed this product; edit your review instead", 409)
    review = Review(
        product_id=product_id,
        customer_id=g.user.id,
        rating=rating,
        comment=(data.get("comment") or "").strip(),
    )
    db.session.add(review)
    db.session.commit()
    return jsonify(review.to_dict()), 201


@api.get("/reviews/mine")
@require_roles("customer")
def my_reviews():
    """Review history for the logged-in customer."""
    reviews = Review.query.filter_by(customer_id=g.user.id).order_by(Review.id.desc())
    return jsonify([r.to_dict() for r in reviews])


@api.put("/reviews/<int:review_id>")
@require_roles("customer")
def edit_review(review_id):
    review = db.session.get(Review, review_id)
    if review is None:
        return error("review not found", 404)
    if review.customer_id != g.user.id:
        return error("Access denied", 403)
    data = request.get_json(silent=True) or {}
    if "rating" in data:
        rating = data["rating"]
        if not isinstance(rating, int) or isinstance(rating, bool) or not 1 <= rating <= 5:
            return error("rating must be a whole number from 1 to 5", 400)
        review.rating = rating
    if "comment" in data:
        review.comment = (data["comment"] or "").strip()
    review.status = "pending"  # edited reviews go back to moderation
    db.session.commit()
    return jsonify(review.to_dict())


@api.delete("/reviews/<int:review_id>")
@require_roles("customer", "admin")
def delete_review(review_id):
    review = db.session.get(Review, review_id)
    if review is None:
        return error("review not found", 404)
    if g.user.role == "customer" and review.customer_id != g.user.id:
        return error("Access denied", 403)
    db.session.delete(review)
    db.session.commit()
    return "", 204


# ---------------------------------------------------------- seller
@api.get("/seller/reviews")
@require_roles("seller")
def seller_reviews():
    """Approved reviews on the logged-in seller's products."""
    reviews = (
        Review.query.join(Product)
        .filter(Product.seller_id == g.user.id, Review.status == "approved")
        .order_by(Review.id.desc())
    )
    return jsonify([r.to_dict() for r in reviews])


@api.post("/reviews/<int:review_id>/response")
@require_roles("seller")
def respond_to_review(review_id):
    review = db.session.get(Review, review_id)
    if review is None:
        return error("review not found", 404)
    if review.product.seller_id != g.user.id:
        return error("Access denied", 403)
    text = ((request.get_json(silent=True) or {}).get("response") or "").strip()
    if not text:
        return error("response is required", 400)
    review.seller_response = text
    db.session.commit()
    return jsonify(review.to_dict())


# ------------------------------------------------------- moderation
@api.get("/moderation/reviews")
@require_roles("moderator", "admin")
def moderation_queue():
    status = request.args.get("status", "pending")
    reviews = Review.query.filter_by(status=status).order_by(Review.id)
    return jsonify([r.to_dict() for r in reviews])


@api.post("/reviews/<int:review_id>/moderation")
@require_roles("moderator", "admin")
def moderate_review(review_id):
    review = db.session.get(Review, review_id)
    if review is None:
        return error("review not found", 404)
    action = (request.get_json(silent=True) or {}).get("action")
    if action not in ("approve", "reject"):
        return error("action must be 'approve' or 'reject'", 400)
    review.status = "approved" if action == "approve" else "rejected"
    db.session.commit()
    return jsonify(review.to_dict())


# ---------------------------------------------------- reports / admin
@api.get("/reports/reviews")
@require_roles("moderator", "admin")
def review_report():
    """Review counts by status plus per-product rating summary (TC08)."""
    counts = {"pending": 0, "approved": 0, "rejected": 0}
    for review in Review.query.all():
        counts[review.status] = counts.get(review.status, 0) + 1
    products = [product_dict(p) for p in Product.query.order_by(Product.name)]
    products.sort(key=lambda p: p["average_rating"], reverse=True)
    return jsonify({"reviews_by_status": counts, "products": products})


@api.get("/users")
@require_roles("admin")
def list_users():
    role = request.args.get("role")
    query = User.query.filter_by(role=role) if role else User.query
    return jsonify([u.to_dict() for u in query.order_by(User.id)])


@api.delete("/users/<int:user_id>")
@require_roles("admin")
def delete_user(user_id):
    user = db.session.get(User, user_id)
    if user is None:
        return error("user not found", 404)
    if user.id == g.user.id:
        return error("you cannot delete your own account", 400)
    db.session.delete(user)
    db.session.commit()
    return "", 204
