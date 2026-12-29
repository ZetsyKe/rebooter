import time
import yaml
import requests

def reboot_pylisar(ip, timeout):
    params = {"ttt": "1"}
    resp_reboot = requests.get(f"http://{ip}/index.html", params=params, timeout=timeout)
    resp_reboot.raise_for_status()

def main():
    try:
        with open("devices1.yaml", "r", encoding="utf-8") as file:
            config = yaml.safe_load(file)
    except FileNotFoundError:
        print("[ОШИБКА] Файл devices_pylisar.yaml не найден рядом со скриптом!")
        return

    settings = config.get("settings", {})
    timeout = settings.get("timeout", 5)
    delay = settings.get("delay_between", 2)
    devices = config.get("devices", [])

    print(f"Найдено устройств в конфиге: {len(devices)}\n" + "-" * 50)
    for index, device in enumerate(devices, start=1):
        ip = device.get("ip")

        try:
            reboot_pylisar(ip, timeout)
            print(f"[{index}/{len(devices)}] [УСПЕХ]   {ip} — перезагружено!")
        except requests.exceptions.ConnectionError:
            print(f"[{index}/{len(devices)}] [ОШИБКА]  {ip} — нет связи или сброс соединения.")
        except requests.exceptions.Timeout:
            print(f"[{index}/{len(devices)}] [ОШИБКА]  {ip} — превышено время ожидания ({timeout} сек).")
        except Exception as e:
            print(f"[{index}/{len(devices)}] [ОШИБКА]  {ip} — {e}")

        if index < len(devices):
            time.sleep(delay)

    print("-" * 50 + "\nРабота завершена.")

if __name__ == "__main__":
    main()
