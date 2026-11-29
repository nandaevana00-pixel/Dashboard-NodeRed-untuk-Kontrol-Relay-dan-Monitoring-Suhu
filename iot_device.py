"""
Simulasi perangkat IoT (pengganti ESP32).
Fungsi:
1. Membaca suhu (simulasi atau DHT22 asli)
2. Mempublikasikan suhu ke topik MQTT setiap 3 detik
3. Subscribe ke topik kontrol LED dan mengeksekusi perintah
"""

import time
import random
import threading
import paho.mqtt.client as mqtt

# ================= KONFIGURASI =================
MQTT_BROKER   = "localhost"     # Mosquitto lokal
MQTT_PORT     = 1883
MQTT_CLIENT_ID = "PythonDevice-001"

TOPIC_SUHU    = "iot/kelas/sensor/suhu"
TOPIC_LED     = "iot/kelas/aktuator/led"
TOPIC_STATUS  = "iot/kelas/status/led"   # feedback status LED

INTERVAL_PUBLISH = 3            # detik

# ================= STATE GLOBAL =================
led_state = "OFF"               # status LED saat ini

# ================= CALLBACK MQTT =================
def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("[MQTT] Terhubung ke broker")
        client.subscribe(TOPIC_LED, qos=0)
        print(f"[MQTT] Subscribe ke topik: {TOPIC_LED}")
    else:
        print(f"[MQTT] Gagal terhubung, kode: {rc}")

def on_message(client, userdata, msg):
    """Dipanggil setiap ada pesan pada topik yang di-subscribe."""
    global led_state
    payload = msg.payload.decode("utf-8").strip()
    print(f"[MQTT] Pesan masuk [{msg.topic}]: {payload}")

    if msg.topic == TOPIC_LED:
        if payload in ("ON", "1"):
            led_state = "ON"
            print("[AKTUATOR] LED MENYALA")
        elif payload in ("OFF", "0"):
            led_state = "OFF"
            print("[AKTUATOR] LED MATI")
        else:
            print(f"[AKTUATOR] Perintah tidak dikenal: {payload}")
            return

        # Kirim feedback status kembali ke broker
        client.publish(TOPIC_STATUS, led_state, qos=0)
        print(f"[MQTT] Publish status: {TOPIC_STATUS} -> {led_state}")

def on_disconnect(client, userdata, rc):
    print(f"[MQTT] Terputus (kode: {rc}). Mencoba reconnect...")

# ================= PEMBACAAN SENSOR =================
def baca_suhu():
    """
    Simulasi pembacaan suhu DHT22.
    Jika menggunakan DHT22 asli di Raspberry Pi, ganti dengan:
        import Adafruit_DHT
        sensor = Adafruit_DHT.DHT22
        pin = 4
        hum, temp = Adafruit_DHT.read_retry(sensor, pin)
        return round(temp, 2) if temp is not None else None
    """
    # Simulasi: suhu acak antara 24.0 - 30.0°C dengan fluktuasi halus
    base = 27.0
    noise = random.uniform(-1.5, 1.5)
    return round(base + noise, 2)

# ================= THREAD PUBLISH SENSOR =================
def publish_loop(client):
    """Loop terpisah untuk publish data sensor setiap INTERVAL_PUBLISH detik."""
    while True:
        suhu = baca_suhu()
        if suhu is not None:
            client.publish(TOPIC_SUHU, str(suhu), qos=0)
            print(f"[SENSOR] Publish suhu: {TOPIC_SUHU} -> {suhu} °C")
        time.sleep(INTERVAL_PUBLISH)

# ================= MAIN =================
def main():
    # Buat client MQTT (menggunakan MQTT v3.1.1 untuk kompatibilitas)
    client = mqtt.Client(client_id=MQTT_CLIENT_ID, protocol=mqtt.MQTTv311)
    client.on_connect = on_connect
    client.on_message = on_message
    client.on_disconnect = on_disconnect

    # Koneksi ke broker lokal
    print(f"[MQTT] Menghubungkan ke {MQTT_BROKER}:{MQTT_PORT}...")
    client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)

    # Jalankan loop network di background
    client.loop_start()

    # Tunggu sebentar agar koneksi selesai
    time.sleep(1)

    # Jalankan thread publish sensor
    publisher = threading.Thread(target=publish_loop, args=(client,), daemon=True)
    publisher.start()

    try:
        # Loop utama: tunggu interrupt
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[MAIN] Menghentikan program...")
        client.loop_stop()
        client.disconnect()

if __name__ == "__main__":
    main()