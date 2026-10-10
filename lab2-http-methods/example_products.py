from flask import Flask, request


app = Flask(__name__)
app.json.ensure_ascii = False

products = [
    {"id": 1, "name": "Клавиатура", "price": 2500, "quantity": 8},
    {"id": 2, "name": "Мышь", "price": 1200, "quantity": 12},
    {"id": 3, "name": "Монитор", "price": 16000, "quantity": 4},
]
next_id = 4


def find_product(product_id):
    for product in products:
        if product["id"] == product_id:
            return product
    return None


def read_product():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None
    name = data.get("name")
    price = data.get("price")
    quantity = data.get("quantity")
    if not isinstance(name, str) or not name.strip():
        return None
    if type(price) not in (int, float) or not 0 <= price <= 1_000_000_000:
        return None
    if type(quantity) is not int or quantity < 0:
        return None
    return {"name": name.strip(), "price": price, "quantity": quantity}


@app.get("/items")
def product_list():
    return {"count": len(products), "items": products}


@app.get("/items/<int:product_id>")
def product_details(product_id):
    product = find_product(product_id)
    if product is None:
        return {"error": "Товар не найден"}, 404
    return product


@app.post("/items")
def create_product():
    global next_id
    product = read_product()
    if product is None:
        return {"error": "Проверьте поля name, price и quantity"}, 400
    product["id"] = next_id
    next_id += 1
    products.append(product)
    return product, 201


@app.put("/items/<int:product_id>")
def update_product(product_id):
    product = find_product(product_id)
    if product is None:
        return {"error": "Товар не найден"}, 404
    data = read_product()
    if data is None:
        return {"error": "Проверьте поля name, price и quantity"}, 400
    product.update(data)
    return product


@app.delete("/items/<int:product_id>")
def delete_product(product_id):
    product = find_product(product_id)
    if product is None:
        return {"error": "Товар не найден"}, 404
    products.remove(product)
    return {"deleted": product}, 200


if __name__ == "__main__":
    app.run(port=3002, debug=True)
