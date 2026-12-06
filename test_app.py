"""Automated versions of the sample test cases TC01-TC10 from the project report."""
import pytest

from prms import create_app
from prms.models import Category, Product, User, db
from prms.ratings import calculate_average


@pytest.fixture()
def app():
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
    with app.app_context():
        for username, role in [("admin", "admin"), ("mod", "moderator")]:
            user = User(username=username, role=role)
            user.set_password("password123")
            db.session.add(user)
        db.session.add(Category(name="Electronics"))
        db.session.commit()
    return app


@pytest.fixture()
def client(app):
    return app.test_client()


def login(client, username, password="password123"):
    return client.post("/api/auth/login", json={"username": username, "password": password})


def auth(client, username):
    token = login(client, username).get_json()["token"]
    return {"Authorization": f"Bearer {token}"}


def register(client, username, role):
    return client.post(
        "/api/auth/register", json={"username": username, "password": "password123", "role": role}
    )


@pytest.fixture()
def product_id(client):
    register(client, "seller1", "seller")
    resp = client.post(
        "/api/products",
        json={"name": "Wireless Headphones", "category_id": 1},
        headers=auth(client, "seller1"),
    )
    return resp.get_json()["id"]


def review(client, username, product_id, rating=5, comment="Great"):
    register(client, username, "customer")
    return client.post(
        f"/api/products/{product_id}/reviews",
        json={"rating": rating, "comment": comment},
        headers=auth(client, username),
    )


def approve(client, review_id):
    return client.post(
        f"/api/reviews/{review_id}/moderation",
        json={"action": "approve"},
        headers=auth(client, "mod"),
    )


def test_tc01_valid_login_succeeds(client):
    resp = login(client, "admin")
    assert resp.status_code == 200
    assert "token" in resp.get_json()


def test_tc02_invalid_password_shows_error(client):
    resp = login(client, "admin", "wrong-password")
    assert resp.status_code == 401
    assert "error" in resp.get_json()


def test_tc03_add_product(client, product_id):
    resp = client.get(f"/api/products/{product_id}")
    assert resp.status_code == 200
    assert resp.get_json()["name"] == "Wireless Headphones"


def test_tc04_search_returns_matching_products(client, product_id):
    client.post(
        "/api/products", json={"name": "Smart Watch"}, headers=auth(client, "seller1")
    )
    names = [p["name"] for p in client.get("/api/products?search=headphones").get_json()]
    assert names == ["Wireless Headphones"]


def test_tc05_submit_review_saved(client, product_id):
    resp = review(client, "cust1", product_id, rating=4)
    assert resp.status_code == 201
    assert resp.get_json()["status"] == "pending"


def test_tc05_rating_must_be_1_to_5(client, product_id):
    assert review(client, "cust1", product_id, rating=6).status_code == 400
    assert review(client, "cust2", product_id, rating=0).status_code == 400


def test_tc06_edit_own_review(client, product_id):
    review_id = review(client, "cust1", product_id, rating=3).get_json()["id"]
    resp = client.put(
        f"/api/reviews/{review_id}",
        json={"rating": 5, "comment": "Updated"},
        headers=auth(client, "cust1"),
    )
    assert resp.status_code == 200
    assert resp.get_json()["rating"] == 5
    # another customer cannot edit it
    register(client, "cust2", "customer")
    other = client.put(
        f"/api/reviews/{review_id}", json={"rating": 1}, headers=auth(client, "cust2")
    )
    assert other.status_code == 403


def test_tc07_average_rating_is_correct(client, product_id):
    # 5 + 4 + 4 = 13 points over 3 reviews = 4.33
    for name, rating in [("a", 5), ("b", 4), ("c", 4)]:
        approve(client, review(client, name, product_id, rating=rating).get_json()["id"])
    summary = client.get(f"/api/products/{product_id}").get_json()
    assert summary["total_reviews"] == 3
    assert summary["total_rating_points"] == 13
    assert summary["average_rating"] == 4.33


def test_report_example_225_points_over_50_reviews():
    # 25 five-star + 25 four-star reviews = 225 points / 50 reviews = 4.5
    assert calculate_average([5] * 25 + [4] * 25) == 4.5
    assert calculate_average([]) == 0.0


def test_tc08_review_report_displayed(client, product_id):
    review(client, "cust1", product_id)
    resp = client.get("/api/reports/reviews", headers=auth(client, "mod"))
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["reviews_by_status"]["pending"] == 1
    assert body["products"][0]["name"] == "Wireless Headphones"


def test_tc09_only_approved_reviews_are_shown(client, product_id):
    approved_id = review(client, "cust1", product_id).get_json()["id"]
    review(client, "cust2", product_id)  # stays pending
    approve(client, approved_id)
    shown = client.get(f"/api/products/{product_id}/reviews").get_json()
    assert [r["id"] for r in shown] == [approved_id]


def test_tc10_unauthorized_user_access_denied(client, product_id):
    review_id = review(client, "cust1", product_id).get_json()["id"]
    # not logged in
    assert client.get("/api/reports/reviews").status_code == 401
    # logged in as a customer, but not allowed to moderate or view reports
    headers = auth(client, "cust1")
    assert client.get("/api/reports/reviews", headers=headers).status_code == 403
    resp = client.post(
        f"/api/reviews/{review_id}/moderation", json={"action": "approve"}, headers=headers
    )
    assert resp.status_code == 403
    assert resp.get_json()["error"] == "Access denied"


def test_seller_can_respond_only_on_own_products(client, product_id):
    review_id = review(client, "cust1", product_id).get_json()["id"]
    ok = client.post(
        f"/api/reviews/{review_id}/response",
        json={"response": "Thanks for the feedback!"},
        headers=auth(client, "seller1"),
    )
    assert ok.status_code == 200
    register(client, "seller2", "seller")
    denied = client.post(
        f"/api/reviews/{review_id}/response",
        json={"response": "Not mine"},
        headers=auth(client, "seller2"),
    )
    assert denied.status_code == 403
