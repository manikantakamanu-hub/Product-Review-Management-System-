"""Create demo accounts, a category and sample products.

Run once:  python seed.py
Demo password for every account: password123
"""
from prms import create_app
from prms.models import Category, Product, User, db

app = create_app()

with app.app_context():
    if User.query.first():
        raise SystemExit("Database already has data - nothing seeded.")

    users = {}
    for username, role in [
        ("admin", "admin"),
        ("moderator", "moderator"),
        ("seller1", "seller"),
        ("customer1", "customer"),
    ]:
        user = User(username=username, role=role)
        user.set_password("password123")
        db.session.add(user)
        users[username] = user
    electronics = Category(name="Electronics")
    db.session.add(electronics)
    db.session.flush()

    for name in ("Wireless Headphones", "Bluetooth Speaker", "Smart Watch"):
        db.session.add(
            Product(
                name=name,
                description=f"Sample product: {name}",
                category_id=electronics.id,
                seller_id=users["seller1"].id,
            )
        )
    db.session.commit()
    print("Seeded: admin, moderator, seller1, customer1 (password: password123)")
