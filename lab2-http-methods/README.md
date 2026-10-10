# Лабораторная работа №2
## HTTP-методы и CRUD

**Студент:** Саакян Аргишти Самвелович  
**Группа:** ПИЖ-б-о-25-2 (2)  
**Вариант:** 10 — автомобили  
**Уровень:** продвинутый  
**Технология:** Python + Flask  

---

## Цель работы

Реализовать API для коллекции автомобилей на Python и Flask, освоить обработку HTTP-методов и проверку входных данных. Проверить работу API с помощью Postman.

---

## Теоретическое обоснование

CRUD — четыре операции над данными: создание (POST), чтение (GET), обновление (PUT или PATCH) и удаление (DELETE). PUT в этом API требует все редактируемые поля, а PATCH обновляет только переданные.

Сервер возвращает `200 OK` при успешном чтении и обновлении, `201 Created` при создании и `204 No Content` при удалении. Ответ `400 Bad Request` означает, что сервер отклонил данные или параметры запроса. `404 Not Found` означает, что ресурс или маршрут не найден. `500 Internal Server Error` означает внутреннюю ошибку сервера.

---

# Ход выполнения лабораторной работы

## 1. Подготовка проекта и запуск сервера

Приложение находится в файле `app.py`. Для запуска используется Python из виртуального окружения `.venv`.

```powershell
.\.venv\Scripts\python.exe app.py --demo-errors
```

Сервер доступен по адресу `http://127.0.0.1:3000`. Флаг `--demo-errors` включает учебный маршрут для проверки статуса 500.

## 2. Практический пример из методички

В примере используется коллекция товаров с полями `id`, `name`, `price` и `quantity`.

Код примера находится в [example_products.py](example_products.py). Сервер примера работает на порту 3002.

```powershell
.\.venv\Scripts\python.exe example_products.py
```

```python
@app.get("/items/<int:product_id>")
def product_details(product_id):
    product = find_product(product_id)
    if product is None:
        return {"error": "Товар не найден"}, 404
    return product
```

![Прогон запросов к коллекции товаров](screenshots/example-runner.png)

**Рисунок 1 – Прогон запросов к коллекции товаров**

---

# Выполнение индивидуального задания

Вариант 10. Автомобиль представлен словарём с полями `id`, `brand`, `model`, `year` и `price`. Автомобили хранятся в списке Python. Сервер выдаёт очередной ID при создании. После перезапуска исходный список загружается заново из кода.

Маршрут списка поддерживает поиск по части марки, сортировку по выбранному полю и пагинацию. Сервер применяет их именно в этом порядке. `total` содержит размер выборки до пагинации, `count` — количество записей на текущей странице. Массовое создание проверяет весь массив до добавления первого автомобиля. Статистика показывает количество машин и среднюю цену. Связанные записи — другие автомобили той же марки.

## 3. Реализация API в Flask

Обработчик PATCH проверяет будущую запись и только после успешной проверки обновляет данные.

```python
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
```

Полный код приведён ниже.

![Код списка, поиска, сортировки и пагинации](screenshots/code-list.png)

**Рисунок 2 – Код списка, поиска, сортировки и пагинации**

![Код частичного обновления](screenshots/code-patch.png)

**Рисунок 3 – Код частичного обновления**

## 4. Проверка API в Postman

Индивидуальный API работает на порту 3000. Создание возвращает ID, который используется в запросах обновления и удаления.

### Скриншоты результатов

![GET /items](screenshots/01-get-list.png)

**Рисунок 4 – GET /items**

![GET /items/2](screenshots/02-get-one.png)

**Рисунок 5 – GET /items/2**

![POST /items](screenshots/04-post.png)

**Рисунок 6 – POST /items**

![PUT /items/{id}](screenshots/06-put.png)

**Рисунок 7 – PUT /items/{id}**

![PATCH /items/{id}](screenshots/07-patch.png)

**Рисунок 8 – PATCH /items/{id}**

![DELETE /items/{id}](screenshots/08-delete.png)

**Рисунок 9 – DELETE /items/{id}**

![GET /items?search=TOY&sort=price&order=asc&page=2&limit=1](screenshots/search-sort-page.png)

**Рисунок 10 – GET /items?search=TOY&sort=price&order=asc&page=2&limit=1**

![GET /items/stats](screenshots/14-stats.png)

**Рисунок 11 – GET /items/stats**

![GET /items/1/related](screenshots/15-related.png)

**Рисунок 12 – GET /items/1/related**

![POST /items/bulk](screenshots/16-bulk.png)

**Рисунок 13 – POST /items/bulk**

## 5. Журнал запросов и тесты Postman

Дополнительные проверки охватывают ошибки 400, 404 и 500, а также массовое удаление и итоговое состояние коллекции.

![Результаты дополнительных проверок в Collection Runner](screenshots/postman-runner.png)

**Рисунок 14 – Результаты дополнительных проверок в Collection Runner**

Журнал `access.log` содержит время, метод, адрес и статус запроса.

![Строки журнала запросов](screenshots/log.png)

**Рисунок 15 – Строки журнала запросов**

---

# Полный код программы

```python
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
```

---

# Контрольные вопросы

**Как реализовано частичное обновление?** Для PATCH сервер находит автомобиль, копирует его редактируемые поля и дополняет их данными запроса. Если получившаяся запись проходит валидацию, изменения сохраняются.

**Как реализовано массовое удаление?** Сервер очищает список методом `clear()` и возвращает 204. Счётчик ID продолжает увеличиваться.

**Как реализовано массовое создание?** Сервер принимает JSON-массив и проверяет каждый объект. Когда весь массив прошёл проверку, сервер добавляет автомобили по одному и назначает каждому ID.

**Как обрабатывается ошибка 500?** Flask вызывает функцию, зарегистрированную через `@app.errorhandler(500)`. Клиент получает короткий JSON с описанием ошибки, а подробности исключения выводятся в терминал.

**Как запросы попадают в журнал?** Flask вызывает функцию с декоратором `@app.after_request`, когда ответ уже сформирован. Функция пишет строку с методом, адресом и статусом в `access.log` и возвращает ответ.

**Как связаны автомобили?** Сервер ищет исходный автомобиль по ID и возвращает другие записи с той же маркой. Сам исходный автомобиль исключается по ID.

**Что означает REST-подобный API?** Коллекция и отдельные записи имеют адреса, а действия над ними выражаются HTTP-методами. Клиент передаёт нужные данные в каждом запросе и получает ответ с HTTP-статусом.

# Вывод

В работе реализован API для коллекции автомобилей в памяти сервера. Он поддерживает CRUD, валидацию, поиск, сортировку, пагинацию, массовые операции, статистику и выборку по марке. Добавлены журналирование и обработка внутренних ошибок.

[После проверок дописать подтверждённые результаты и реальные трудности, возникшие во время работы.]

# Использованные источники

- Методические указания к лабораторной работе № 2.
- Инструкция по настройке Postman для лабораторной работы № 2.
