"""Rating calculation (report section 4.3).

Average Product Rating = Total Rating Points / Number of Reviews
Only approved reviews count towards a product's rating.
"""

HIGHLY_RATED_THRESHOLD = 4.0  # project assumption: 4.0 and above is "Highly Rated"


def calculate_average(ratings):
    """Return the average of a list of 1-5 ratings, rounded to 2 places."""
    ratings = list(ratings)
    if not ratings:
        return 0.0
    return round(sum(ratings) / len(ratings), 2)


def rating_label(average, total_reviews):
    if total_reviews == 0:
        return "No reviews yet"
    if average >= HIGHLY_RATED_THRESHOLD:
        return "Highly Rated"
    if average >= 3.0:
        return "Average"
    return "Low Rated"


def product_summary(product):
    """Summary shown on the product page, e.g. 50 reviews, 225 points -> 4.5 / 5."""
    ratings = [r.rating for r in product.reviews if r.status == "approved"]
    average = calculate_average(ratings)
    return {
        "total_reviews": len(ratings),
        "total_rating_points": sum(ratings),
        "average_rating": average,
        "status": rating_label(average, len(ratings)),
    }
