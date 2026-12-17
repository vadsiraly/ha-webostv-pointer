# LG webOS TV Pointer for Home Assistant

Lightweight Home Assistant custom integration that exposes **low-latency LG Magic Remote cursor movement, click, and scroll** over Home Assistant's built-in `webostv` (`aiowebostv`) connection — no extra pairing, no add-on/Docker container, and full HTTPS / mobile app support.

## Installation (HACS / Marketplace Custom Repository)

1. Open **HACS / Marketplace** in Home Assistant.
2. Open the top-right menu (`⋮`) -> **Custom repositories**.
3. Add this repository URL with category **Integration**.
4. Download **LG webOS TV Pointer** and **restart Home Assistant**.
5. Go to **Settings -> Devices & Services -> Add Integration** and add **LG webOS TV Pointer** (no configuration required — it automatically attaches to your existing LG webOS TV integration).

*(Optional YAML setup: adding `webostv_pointer:` to `configuration.yaml` also works if preferred.)*

## WebSocket API (Low-Latency Touchpad)

| Command | Payload |
| --- | --- |
| `webostv_pointer/ping` | `{ "entity_id": "media_player.tv" }` |
| `webostv_pointer/move` | `{ "entity_id": "media_player.tv", "dx": 12, "dy": -6, "down": 0 }` |
| `webostv_pointer/click` | `{ "entity_id": "media_player.tv" }` |
| `webostv_pointer/scroll` | `{ "entity_id": "media_player.tv", "dx": 0, "dy": 1 }` |

## Services

- `webostv_pointer.move` (`entity_id`, `dx`, `dy`, `down`)
- `webostv_pointer.click` (`entity_id`)
- `webostv_pointer.scroll` (`entity_id`, `dx`, `dy`)
