import sys
import json
import logging
from pathlib import Path

from flask import Flask, request
from werkzeug.exceptions import HTTPException


app = Flask(__name__)
app.json.ensure_ascii = False

cars = [
    {"id": 1, "brand": "Toyota", "model": "Camry", "year": 2020, "price": 2500000},
    {"id": 2, "brand": "BMW", "model": "X5", "year": 2022, "price": 7000000},
    {"id": 3, "brand": "Toyota", "model": "Corolla", "year": 2019, "price": 1800000},
]
next_id = 4
FIELDS = ("brand", "model", "year", "price")

access_logger = logging.getLogger("lab2.access")
access_logger.setLevel(logging.INFO)
access_logger.propagate = False
if not access_logger.handlers:
    handler = logging.FileHandler(Path(__file__).with_name("access.log"), encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
    access_logger.addHandler(handler)



@app.after_request
def log_request(response):
    url = request.full_path.rstrip("?")
    access_logger.info("%s %s status=%s", request.method, url, response.status_code)
    return response


@app.errorhandler(HTTPException)
def handle_http_error(error):
    response = error.get_response()
    response.data = json.dumps({"error": error.name, "message": error.description},
                               ensure_ascii=False)
    response.content_type = "application/json; charset=utf-8"
    return response


@app.errorhandler(500)
def handle_server_error(error):
    return {"error": "Внутренняя ошибка сервера"}, 500


def find_car(car_id):
    for car in cars:
        if car["id"] == car_id:
            return car
    return None


def validate_car(data):
    if not isinstance(data, dict):
        return "Тело запроса должно быть JSON-объектом"
    for field in data:
        if field not in FIELDS:
            return f"Неизвестное поле: {field}"
    for field in FIELDS:
        if field not in data:
            return f"Отсутствует обязательное поле: {field}"
    for field in ("brand", "model"):
        if not isinstance(data[field], str) or not data[field].strip():
            return f"Поле {field} должно быть непустой строкой"
    if type(data["year"]) is not int:
        return "Поле year должно быть целым числом"
    if not 1886 <= data["year"] <= 2100:
        return "Поле year должно быть от 1886 до 2100"
    if type(data["price"]) not in (int, float):
        return "Поле price должно быть числом"
    if not 0 <= data["price"] <= 1_000_000_000_000:
        return "Цена должна быть от 0 до 1 000 000 000 000"
    return None


def clean_car(data):
    """Возвращает редактируемые поля без ID, с очищенными строками."""
    return {"brand": data["brand"].strip(), "model": data["model"].strip(),
            "year": data["year"], "price": data["price"]}


def add_car(data):
    global next_id
    car = clean_car(data)
    car["id"] = next_id
    cars.append(car)
    next_id += 1
    return car


@app.route("/", methods=["GET"])
def home():
    return {"message": "API автомобилей работает", "collection": "/items"}


@app.route("/items", methods=["GET"])
def get_cars():
    search = request.args.get("search", "").strip().casefold()
    sort_field = request.args.get("sort", "id")
    order = request.args.get("order", "asc")
    if sort_field != "id" and sort_field not in FIELDS:
        return {"error": "Недопустимое поле сортировки"}, 400
    if order not in ("asc", "desc"):
        return {"error": "order должен быть asc или desc"}, 400
    try:
        page = int(request.args.get("page", "1"))
        limit = int(request.args.get("limit", "10"))
    except ValueError:
        return {"error": "page и limit должны быть целыми числами"}, 400
    if page < 1 or not 1 <= limit <= 100:
        return {"error": "page должен быть >= 1, limit — от 1 до 100"}, 400

    result = []
    for car in cars:
        if search in car["brand"].casefold():
            result.append(car)

    def sort_key(car):
        value = car[sort_field]
        if isinstance(value, str):
            return value.casefold()
        return value

    result = sorted(result, key=sort_key, reverse=(order == "desc"))
    total = len(result)
    start = (page - 1) * limit
    page_items = result[start:start + limit]
    return {"total": total, "count": len(page_items), "page": page, "limit": limit,
            "pages": (total + limit - 1) // limit, "items": page_items}


@app.route("/items/<int:car_id>", methods=["GET"])
def get_car(car_id):
    car = find_car(car_id)
    if car is None:
        return {"error": "Автомобиль не найден"}, 404
    return car, 200


@app.route("/items", methods=["POST"])
def create_car():
    data = request.get_json(silent=True)
    error = validate_car(data)
    if error is not None:
        return {"error": error}, 400
    return add_car(data), 201


@app.route("/items/<int:car_id>", methods=["PUT"])
def update_car(car_id):
    car = find_car(car_id)
    if car is None:
        return {"error": "Автомобиль не найден"}, 404
    data = request.get_json(silent=True)
    error = validate_car(data)
    if error is not None:
        return {"error": error}, 400
    car.update(clean_car(data))
    return car, 200


@app.route("/items/<int:car_id>", methods=["PATCH"])
def patch_car(car_id):
    car = find_car(car_id)
    if car is None:
        return {"error": "Автомобиль не найден"}, 404
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not data:
        return {"error": "Передайте непустой JSON-объект"}, 400
    candidate = clean_car(car)
    candidate.update(data)
    error = validate_car(candidate)
    if error is not None:
        return {"error": error}, 400
    car.update(clean_car(candidate))
    return car, 200


@app.route("/items/<int:car_id>", methods=["DELETE"])
def delete_car(car_id):
    car = find_car(car_id)
    if car is None:
        return {"error": "Автомобиль не найден"}, 404
    cars.remove(car)
    return "", 204


@app.route("/items/bulk", methods=["POST"])
def create_cars_bulk():
    data = request.get_json(silent=True)
    if not isinstance(data, list) or not 1 <= len(data) <= 100:
        return {"error": "Передайте JSON-массив из 1–100 автомобилей"}, 400
    for index, item in enumerate(data):
        error = validate_car(item)
        if error is not None:
            return {"error": error, "index": index}, 400
    created = []
    for item in data:
        created.append(add_car(item))
    return {"count": len(created), "items": created}, 201


@app.route("/items", methods=["DELETE"])
def delete_all_cars():
    cars.clear()
    return "", 204


@app.route("/items/stats", methods=["GET"])
def get_stats():
    if not cars:
        return {"count": 0, "average_price": None}

    total_price = 0
    for car in cars:
        total_price += car["price"]
    average = total_price / len(cars)
    return {"count": len(cars), "average_price": round(average, 2)}


@app.route("/items/<int:car_id>/related", methods=["GET"])
def get_related_cars(car_id):
    car = find_car(car_id)
    if car is None:
        return {"error": "Автомобиль не найден"}, 404
    related = []
    brand = car["brand"].casefold()
    for item in cars:
        if item["id"] != car_id and item["brand"].casefold() == brand:
            related.append(item)
    return {"count": len(related), "items": related}


def enable_error_demo():
    @app.route("/debug/error", methods=["GET"])
    def demo_error():
        raise RuntimeError("Учебная ошибка для проверки обработчика 500")


if __name__ == "__main__":
    if "--demo-errors" in sys.argv:
        enable_error_demo()
    app.run(host="127.0.0.1", port=3000, debug=False)