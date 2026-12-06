# API Reference

Base URL (local): `http://127.0.0.1:5000/api`

Protected endpoints need a token from `POST /auth/login`, sent as
`Authorization: Bearer <token>`. A missing or invalid token returns `401`;
a valid token with the wrong role returns `403 {"error": "Access denied"}`.

## Authentication

| Method | Endpoint | Role | Description |
|---|---|---|---|
| POST | `/auth/register` | public | Register a `customer` (default) or `seller`. Body: `username`, `password` (6+ chars), optional `role`. |
| POST | `/auth/login` | public | Returns `{token, user}`. |

## Products and categories

| Method | Endpoint | Role | Description |
|---|---|---|---|
| GET | `/categories` | public | List categories. |
| POST | `/categories` | admin | Create a category. Body: `name`. |
| GET | `/products?search=&category_id=` | public | Browse and search products, each with its rating summary. |
| GET | `/products/<id>` | public | Product details with `total_reviews`, `total_rating_points`, `average_rating`, `status`. |
| POST | `/products` | seller, admin | Add a product. Body: `name`, optional `description`, `category_id`. |
| PUT | `/products/<id>` | owner seller, admin | Update product details. |

## Reviews

| Method | Endpoint | Role | Description |
|---|---|---|---|
| GET | `/products/<id>/reviews` | public | Approved reviews only. |
| POST | `/products/<id>/reviews` | customer | Submit a review. Body: `rating` (1-5), `comment`. One review per customer per product. Starts as `pending`. |
| GET | `/reviews/mine` | customer | Review history. |
| PUT | `/reviews/<id>` | owner customer | Edit own review (returns it to `pending` for moderation). |
| DELETE | `/reviews/<id>` | owner customer, admin | Delete a review. |
| GET | `/seller/reviews` | seller | Approved reviews on the seller's products. |
| POST | `/reviews/<id>/response` | owner seller | Respond to a review. Body: `response`. |

## Moderation, reports and administration

| Method | Endpoint | Role | Description |
|---|---|---|---|
| GET | `/moderation/reviews?status=pending` | moderator, admin | Moderation queue. |
| POST | `/reviews/<id>/moderation` | moderator, admin | Body: `action` = `approve` or `reject`. |
| GET | `/reports/reviews` | moderator, admin | Review counts by status and products ranked by average rating. |
| GET | `/users?role=` | admin | List users. |
| DELETE | `/users/<id>` | admin | Remove a user. |

## Rating calculation

```
Average Product Rating = Total Rating Points / Number of Reviews
```

Only `approved` reviews count. Example from the report: 50 reviews and 225
points give an average of 4.5 / 5, shown as "Highly Rated" (4.0 and above).

## Example

```bash
curl -X POST http://127.0.0.1:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "customer1", "password": "password123"}'

curl -X POST http://127.0.0.1:5000/api/products/1/reviews \
  -H "Authorization: Bearer <token>" -H "Content-Type: application/json" \
  -d '{"rating": 5, "comment": "Great sound quality"}'
```
