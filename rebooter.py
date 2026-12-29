import re
import time
import hashlib
import yaml
import requests


def calc_moxa_pass(password, challenge):
    md = hashlib.md5(challenge.encode("utf-8")).hexdigest()
    p = password.encode("latin-1").hex()

    md5_pass = ""
    for i in range(len(p)):
        m = int(p[i], 16)
        n = int(md[i], 16)
        md5_pass += format(m ^ n, "x")
    return hashlib.md5(md5_pass.encode("utf-8")).hexdigest()


def reboot_moxa(ip, login, password, timeout):
    with requests.Session() as session:
        resp_1 = session.get(f"http://{ip}/", timeout=timeout)
        match = re.search(r'set\("FakeChallenge","([0-9A-Fa-f]+)"\)', resp_1.text)
        challenge = match.group(1)

        moxa_pass = calc_moxa_pass(password, challenge)

        session.cookies.set("MoxaPass", moxa_pass, path="/")
        login_params = {
            "Password": moxa_pass,
            "Submit": "Submit",
            "token_text": "",
            "FakeChallenge": challenge
        }
        session.get(f"http://{ip}/home.htm", params=login_params, timeout=timeout)

        resp_09 = session.get(f"http://{ip}/09.htm", timeout=timeout)
        match_token = re.search(r'set\("token_text","([^"]+)"\)', resp_09.text)
        token = match_token.group(1)

        reboot_params = {
            'Submit': "Submit",
            'token_text': token
        }
        headers = {"Referer": f"http://{ip}/09.htm"}
        resp_reboot = session.get(f"http://{ip}/09Set.htm", params=reboot_params, headers=headers, timeout=timeout)

        if "Save/Restart OK" not in resp_reboot.text:
            raise ValueError("Устройство не подтвердило перезагрузку")


HANDLERS = {
    "moxa": reboot_moxa,
}

def main():
    try:
        with open("devices.yaml", "r", encoding="utf-8") as file:
            config = yaml.safe_load(file)
    except FileNotFoundError:
        print("[ОШИБКА] Файл devices.yaml не найден рядом со скриптом!")
        return

    settings = config.get("settings", {})
    timeout = settings.get("timeout", 5)
    delay = settings.get("delay_between", 2)
    devices = config.get("devices", [])

    print(f"Найдено устройств в конфиге: {len(devices)}\n" + "-" * 50)

    for index, device in enumerate(devices, start=1):
        dev_type = device.get("type")
        ip = device.get("ip")
        login = device.get("login", "")
        password = device.get("password", "")

        handler = HANDLERS.get(dev_type)
        if not handler:
            print(f"[{index}/{len(devices)}] [ПРОПУСК] {ip} — неизвестный тип '{dev_type}'")
            continue

        try:
            handler(ip, login, password, timeout)
            print(f"[{index}/{len(devices)}] [УСПЕХ]   {ip} ({dev_type}) — перезагружено!")
        except requests.exceptions.ConnectionError:
            print(f"[{index}/{len(devices)}] [ОШИБКА]  {ip} ({dev_type}) — нет связи или сброс соединения (RST).")
        except requests.exceptions.Timeout:
            print(f"[{index}/{len(devices)}] [ОШИБКА]  {ip} ({dev_type}) — превышено время ожидания ({timeout} сек).")
        except Exception as e:
            print(f"[{index}/{len(devices)}] [ОШИБКА]  {ip} ({dev_type}) — {e}")

        if index < len(devices):
            time.sleep(delay)

    print("-" * 50 + "\nРабота завершена.")

if __name__ == "__main__":
    main()