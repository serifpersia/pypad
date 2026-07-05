import asyncio
import json
import struct
import os
import sys
import socket
from aiohttp import web
from aiortc import RTCPeerConnection, RTCSessionDescription
from pynput.mouse import Controller, Button

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

mouse = Controller()

CONFIG_FILE = os.path.join(os.path.dirname(__file__), "config.json")

DEFAULT_CONFIG = {
    "sensitivity": 1.5,
    "scroll_sensitivity": 0.1,
    "scroll_inverted": False
}

CONFIG = {}

pcs = set()
active_pointers = set()

scroll_accum_x = 0.0
scroll_accum_y = 0.0

mouse_accum_x = 0.0
mouse_accum_y = 0.0

def load_config():
    global CONFIG
    try:
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                CONFIG = json.load(f)
            for key, val in DEFAULT_CONFIG.items():
                if key not in CONFIG:
                    CONFIG[key] = val
            print(f"[STATUS] Loaded configuration profile from {CONFIG_FILE}")
        else:
            CONFIG = DEFAULT_CONFIG.copy()
            save_config_to_file()
            print(f"[STATUS] No configuration file found. Created default at {CONFIG_FILE}")
    except Exception as e:
        print(f"[WARN] Failed to load config from file: {e}. Falling back to system defaults.")
        CONFIG = DEFAULT_CONFIG.copy()

def save_config_to_file():
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(CONFIG, f, indent=4)
    except Exception as e:
        print(f"[ERROR] Failed to write config to file: {e}")

def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('10.255.255.255', 1))
        ip = s.getsockname()[0]
    except Exception:
        try:
            ip = socket.gethostbyname(socket.gethostname())
        except Exception:
            ip = '127.0.0.1'
    finally:
        s.close()
    return ip

async def index(request):
    content = open(os.path.join(os.path.dirname(__file__), "index.html"), "r", encoding="utf-8").read()
    return web.Response(content_type="text/html", text=content)

async def get_config(request):
    return web.json_response(CONFIG)

async def post_config(request):
    global CONFIG
    try:
        data = await request.json()
        if "sensitivity" in data:
            CONFIG["sensitivity"] = float(data["sensitivity"])
        if "scroll_sensitivity" in data:
            CONFIG["scroll_sensitivity"] = float(data["scroll_sensitivity"])
        if "scroll_inverted" in data:
            CONFIG["scroll_inverted"] = bool(data["scroll_inverted"])

        save_config_to_file()

        return web.json_response({"status": "success", "config": CONFIG})
    except Exception as e:
        return web.json_response({"status": "error", "message": str(e)}, status=400)

async def offer(request):
    params = await request.json()
    offer = RTCSessionDescription(sdp=params["sdp"], type=params["type"])

    pc = RTCPeerConnection()
    pcs.add(pc)

    @pc.on("connectionstatechange")
    async def on_connectionstatechange():
        if pc.connectionState in ["failed", "closed"]:
            await pc.close()
            pcs.discard(pc)
            active_pointers.clear()
            mouse.release(Button.left)
            mouse.release(Button.right)

    @pc.on("datachannel")
    def on_datachannel(channel):
        active_pointers.clear()
        mouse.release(Button.left)
        mouse.release(Button.right)

        @channel.on("message")
        def on_message(message):
            global scroll_accum_x, scroll_accum_y, mouse_accum_x, mouse_accum_y
            if isinstance(message, bytes) and len(message) == 13:
                event_type, pointer_id, x, y, raw_dx, raw_dy = struct.unpack("<BIhhhh", message)

                dx = raw_dx / 100.0
                dy = raw_dy / 100.0

                if event_type == 1:
                    active_pointers.add(pointer_id)

                elif event_type == 3:
                    active_pointers.discard(pointer_id)

                elif event_type == 2:
                    active_pointers.add(pointer_id)
                    if len(active_pointers) == 1 and pointer_id == min(active_pointers):
                        actual_dx = dx * CONFIG["sensitivity"]
                        actual_dy = dy * CONFIG["sensitivity"]

                        mouse_accum_x += actual_dx
                        mouse_accum_y += actual_dy

                        move_x = int(mouse_accum_x)
                        move_y = int(mouse_accum_y)

                        if move_x != 0 or move_y != 0:
                            mouse.move(move_x, move_y)
                            mouse_accum_x -= move_x
                            mouse_accum_y -= move_y

                elif event_type == 4:
                    mouse.click(Button.left, 1)

                elif event_type == 5:
                    mouse.click(Button.right, 1)

                elif event_type == 6:
                    mouse.move(-8, 0)
                    mouse.press(Button.left)

                elif event_type == 7:
                    mouse.release(Button.left)

                elif event_type == 8:
                    direction_multiplier = -1.0 if CONFIG["scroll_inverted"] else 1.0

                    scroll_accum_x += (-dx) * CONFIG["scroll_sensitivity"] * direction_multiplier
                    scroll_accum_y += dy * CONFIG["scroll_sensitivity"] * direction_multiplier

                    ticks_x = int(scroll_accum_x)
                    ticks_y = int(scroll_accum_y)

                    if ticks_x != 0 or ticks_y != 0:
                        mouse.scroll(ticks_x, ticks_y)
                        scroll_accum_x -= ticks_x
                        scroll_accum_y -= ticks_y

                elif event_type == 9:
                    mouse.press(Button.left)
            else:
                print(f"[WARN] Invalid payload size: {len(message) if isinstance(message, bytes) else message}")

    await pc.setRemoteDescription(offer)
    answer = await pc.createAnswer()
    await pc.setLocalDescription(answer)

    return web.Response(
        content_type="application/json",
        text=json.dumps(
            {"sdp": pc.localDescription.sdp, "type": pc.localDescription.type}
        ),
    )

async def on_shutdown(app):
    coros = [pc.close() for pc in pcs]
    await asyncio.gather(*coros)
    pcs.clear()

if __name__ == "__main__":
    load_config()

    local_ip = get_local_ip()
    print("=" * 60)
    print("pypad server is running!")
    print(f"Open this URL on your phone: http://{local_ip}:5050")
    print("=" * 60)

    app = web.Application()
    app.router.add_get("/", index)
    app.router.add_post("/offer", offer)
    app.router.add_get("/config", get_config)
    app.router.add_post("/config", post_config)
    app.on_shutdown.append(on_shutdown)

    web.run_app(app, host="0.0.0.0", port=5050)