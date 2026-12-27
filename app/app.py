import os
import socket
import uuid

from flask import Flask, jsonify, request, send_file

app = Flask(__name__)
VERSION = os.getenv("APP_VERSION", "local")
orders = {}  # in memory: each container has its own copy


@app.get("/")
def page():
    return send_file("index.html")


@app.get("/info")
def info():
    return jsonify(service="orders-api", version=VERSION, host=socket.gethostname())


@app.get("/health")
def health():
    return jsonify(status="ok", 500


@app.get("/orders")
def list_orders():
    return jsonify(list(orders.values()))


@app.post("/orders")
def create_order():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not data.get("item"):
        return jsonify(error="send JSON with an 'item' field"), 400
    order = {"id": str(uuid.uuid4()), "item": data["item"]}
    orders[order["id"]] = order
    print(f"order created {order['id']}", flush=True)
    return jsonify(order), 201
