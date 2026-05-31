from flask import Flask, render_template
from flask_socketio import SocketIO
import psutil
from kubernetes import client, config

app = Flask(__name__)
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="threading")

# Kubernetes connection
try:
    config.load_kube_config()
    v1 = client.CoreV1Api()
    k8s_connected = True
except Exception as e:
    print("Kubernetes Error:", e)
    k8s_connected = False

@app.route("/")
def home():
    return render_template("index.html")

def send_data():
    while True:

        cpu = psutil.cpu_percent(interval=1)
        ram = psutil.virtual_memory().percent
        disk = psutil.disk_usage('/').percent

        socketio.emit("metrics", {
            "cpu": cpu,
            "ram": ram,
            "disk": disk
        })

        socketio.emit(
            "logs",
            f"CPU:{cpu}% | RAM:{ram}% | DISK:{disk}%"
        )

        # Kubernetes Pods
        if k8s_connected:
            try:
                pods = v1.list_pod_for_all_namespaces()

                pod_list = []

                for pod in pods.items:
                    pod_list.append({
                        "name": pod.metadata.name,
                        "status": pod.status.phase
                    })

                socketio.emit("pods", pod_list)

            except Exception as e:
                print(e)

        socketio.sleep(2)

if __name__ == "__main__":
    socketio.start_background_task(send_data)
    socketio.run(
        app,
        host="127.0.0.1",
        port=5000,
        debug=True
    )