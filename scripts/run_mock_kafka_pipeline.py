from kafka import KafkaProducer, KafkaConsumer
import json
import time
import random
from datetime import datetime, timedelta
import threading
import csv
import os

KAFKA_TOPIC = 'orders'
KAFKA_SERVER = 'localhost:9092'
ORDER_LIMIT = 500
CSV_PATH = r"C:\Users\phuoc\real-time-demand-forecasting\data\live_orders.csv"

# ------------------ PRODUCER ------------------ #
def generate_order(i):
    # ✅ Chỉ lấy trong vòng 5 ngày gần nhất (0–4 ngày trước hôm nay)
    random_days_ago = random.randint(0, 6)
    order_time = datetime.now() - timedelta(days=random_days_ago)
    order_time_str = order_time.strftime("%Y-%m-%dT%H:%M:%S")

    return {
        "order_id": f"ORD{i:04d}",
        "timestamp": order_time_str,
        "product_id": random.choice(["SKU1", "SKU2", "SKU3"]),
        "quantity": random.randint(1, 5),
        "price": round(random.uniform(10, 100), 2),
        "location": random.choice(["Hanoi", "HCM", "DaNang"])
    }

def run_producer():
    producer = KafkaProducer(
        bootstrap_servers=KAFKA_SERVER,
        value_serializer=lambda v: json.dumps(v).encode('utf-8')
    )

    for i in range(1, ORDER_LIMIT + 1):
        order = generate_order(i)
        producer.send(KAFKA_TOPIC, value=order)
        print(f"[📤] Sent order: {order['order_id']} at {order['timestamp']}")
        time.sleep(0.2)

    producer.flush()
    producer.close()

# ------------------ CONSUMER ------------------ #
def run_consumer():
    os.makedirs("data", exist_ok=True)
    file_exists = os.path.isfile(CSV_PATH)

    with open(CSV_PATH, 'a', newline='') as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["order_id", "timestamp", "product_id", "quantity", "price", "location"])

    consumer = KafkaConsumer(
        KAFKA_TOPIC,
        bootstrap_servers=KAFKA_SERVER,
        auto_offset_reset='latest',
        enable_auto_commit=True,
        value_deserializer=lambda v: json.loads(v.decode('utf-8'))
    )

    count = 0
    print("[👂] Listening for incoming orders...")

    for message in consumer:
        order = message.value
        with open(CSV_PATH, 'a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([
                order["order_id"],
                order["timestamp"],
                order["product_id"],
                order["quantity"],
                order["price"],
                order["location"]
            ])
        print(f"[💾] Saved: {order['order_id']} at {order['timestamp']}")
        count += 1
        if count >= ORDER_LIMIT:
            break

    consumer.close()
    print(f"[✅] Finished consuming {count} orders.")

# ------------------ MAIN ------------------ #
if __name__ == '__main__':
    consumer_thread = threading.Thread(target=run_consumer)
    producer_thread = threading.Thread(target=run_producer)

    consumer_thread.start()
    time.sleep(2)  # Ensure consumer starts before producer
    producer_thread.start()

    producer_thread.join()
    consumer_thread.join()

    print("[🎉] All done.")