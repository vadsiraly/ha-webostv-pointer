"""Low-latency Magic Remote cursor/pointer bridge for Home Assistant's LG webOS TV integration."""
from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import config_validation as cv, entity_registry as er
from homeassistant.helpers.typing import ConfigType

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = cv.empty_config_schema(DOMAIN)


def _extract_client(obj: Any) -> Any:
    """Extract an aiowebostv WebOsClient from a runtime_data or container object."""
    if obj is None:
        return None
    if hasattr(obj, "move") or hasattr(obj, "input_command"):
        return obj
    client = getattr(obj, "client", None)
    if client is not None and (hasattr(client, "move") or hasattr(client, "input_command")):
        return client
    if hasattr(obj, "__dict__"):
        for val in vars(obj).values():
            if val is not None and (hasattr(val, "move") or hasattr(val, "input_command")):
                return val
    return None


def _find_webos_client(hass: HomeAssistant, entity_id: str) -> Any:
    """Resolve the live aiowebostv WebOsClient for a media_player entity."""
    ent_reg = er.async_get(hass)
    ent = ent_reg.async_get(entity_id)
    if ent and ent.config_entry_id:
        entry = hass.config_entries.async_get_entry(ent.config_entry_id)
        if entry is not None:
            client = _extract_client(getattr(entry, "runtime_data", None))
            if client is not None:
                return client
            domain_data = hass.data.get("webostv")
            if isinstance(domain_data, dict):
                client = _extract_client(domain_data.get(entry.entry_id))
                if client is not None:
                    return client

    # Fallback: first active webostv config entry if entity lookup missed
    for entry in hass.config_entries.async_entries("webostv"):
        client = _extract_client(getattr(entry, "runtime_data", None))
        if client is not None:
            return client
    return None


def _is_connected(client: Any) -> bool:
    """Return True if the TV client has an active connection."""
    if client is None:
        return False
    is_conn = getattr(client, "is_connected", None)
    if callable(is_conn):
        try:
            if not is_conn():
                return False
        except Exception:
            return False
    return getattr(client, "input_connection", None) is not None or bool(is_conn)


async def _send_move(client: Any, dx: int, dy: int, down: int = 0) -> None:
    if hasattr(client, "move"):
        await client.move(dx, dy, down=down)
    else:
        await client.input_command(f"type:move\ndx:{dx}\ndy:{dy}\ndown:{down}\n\n")


async def _send_click(client: Any) -> None:
    if hasattr(client, "click"):
        await client.click()
    else:
        await client.input_command("type:click\n\n")


async def _send_scroll(client: Any, dx: int, dy: int) -> None:
    if hasattr(client, "scroll"):
        await client.scroll(dx, dy)
    else:
        await client.input_command(f"type:scroll\ndx:{dx}\ndy:{dy}\n\n")


@websocket_api.websocket_command(
    {
        vol.Required("type"): "webostv_pointer/ping",
        vol.Required("entity_id"): cv.entity_id,
    }
)
def ws_ping(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Check whether webostv_pointer is installed and connected to the TV."""
    client = _find_webos_client(hass, msg["entity_id"])
    connection.send_result(
        msg["id"],
        {
            "available": True,
            "connected": _is_connected(client),
        },
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): "webostv_pointer/move",
        vol.Required("entity_id"): cv.entity_id,
        vol.Required("dx"): vol.Coerce(int),
        vol.Required("dy"): vol.Coerce(int),
        vol.Optional("down", default=0): vol.Coerce(int),
    }
)
@websocket_api.async_response
async def ws_move(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Move the LG webOS TV Magic Remote cursor by relative pixel deltas."""
    client = _find_webos_client(hass, msg["entity_id"])
    if client is None:
        connection.send_error(msg["id"], "not_found", "LG webOS TV client not found")
        return
    try:
        await _send_move(client, msg["dx"], msg["dy"], msg["down"])
        connection.send_result(msg["id"], {"ok": True})
    except Exception as err:
        _LOGGER.debug("webostv_pointer move error: %s", err)
        connection.send_error(msg["id"], "move_failed", str(err))


@websocket_api.websocket_command(
    {
        vol.Required("type"): "webostv_pointer/click",
        vol.Required("entity_id"): cv.entity_id,
    }
)
@websocket_api.async_response
async def ws_click(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Click at the current LG webOS TV Magic Remote cursor position."""
    client = _find_webos_client(hass, msg["entity_id"])
    if client is None:
        connection.send_error(msg["id"], "not_found", "LG webOS TV client not found")
        return
    try:
        await _send_click(client)
        connection.send_result(msg["id"], {"ok": True})
    except Exception as err:
        _LOGGER.debug("webostv_pointer click error: %s", err)
        connection.send_error(msg["id"], "click_failed", str(err))


@websocket_api.websocket_command(
    {
        vol.Required("type"): "webostv_pointer/scroll",
        vol.Required("entity_id"): cv.entity_id,
        vol.Optional("dx", default=0): vol.Coerce(int),
        vol.Required("dy"): vol.Coerce(int),
    }
)
@websocket_api.async_response
async def ws_scroll(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Scroll on the LG webOS TV."""
    client = _find_webos_client(hass, msg["entity_id"])
    if client is None:
        connection.send_error(msg["id"], "not_found", "LG webOS TV client not found")
        return
    try:
        await _send_scroll(client, msg["dx"], msg["dy"])
        connection.send_result(msg["id"], {"ok": True})
    except Exception as err:
        _LOGGER.debug("webostv_pointer scroll error: %s", err)
        connection.send_error(msg["id"], "scroll_failed", str(err))


def _async_register(hass: HomeAssistant) -> None:
    """Register WebSocket commands and HA services once."""
    store = hass.data.setdefault(DOMAIN, {})
    if not store.get("ws_registered"):
        websocket_api.async_register_command(hass, ws_ping)
        websocket_api.async_register_command(hass, ws_move)
        websocket_api.async_register_command(hass, ws_click)
        websocket_api.async_register_command(hass, ws_scroll)
        store["ws_registered"] = True

    if not store.get("services_registered"):
        async def handle_move(call: ServiceCall) -> None:
            client = _find_webos_client(hass, call.data["entity_id"])
            if client is not None:
                await _send_move(
                    client,
                    call.data["dx"],
                    call.data["dy"],
                    call.data.get("down", 0),
                )

        async def handle_click(call: ServiceCall) -> None:
            client = _find_webos_client(hass, call.data["entity_id"])
            if client is not None:
                await _send_click(client)

        async def handle_scroll(call: ServiceCall) -> None:
            client = _find_webos_client(hass, call.data["entity_id"])
            if client is not None:
                await _send_scroll(client, call.data.get("dx", 0), call.data["dy"])

        hass.services.async_register(
            DOMAIN,
            "move",
            handle_move,
            schema=vol.Schema(
                {
                    vol.Required("entity_id"): cv.entity_id,
                    vol.Required("dx"): vol.Coerce(int),
                    vol.Required("dy"): vol.Coerce(int),
                    vol.Optional("down", default=0): vol.Coerce(int),
                }
            ),
        )
        hass.services.async_register(
            DOMAIN,
            "click",
            handle_click,
            schema=vol.Schema({vol.Required("entity_id"): cv.entity_id}),
        )
        hass.services.async_register(
            DOMAIN,
            "scroll",
            handle_scroll,
            schema=vol.Schema(
                {
                    vol.Required("entity_id"): cv.entity_id,
                    vol.Optional("dx", default=0): vol.Coerce(int),
                    vol.Required("dy"): vol.Coerce(int),
                }
            ),
        )
        store["services_registered"] = True


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up from configuration.yaml (optional if using UI Config Flow)."""
    if DOMAIN in config:
        _async_register(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up LG webOS TV Pointer from a UI config entry."""
    _async_register(hass)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    store = hass.data.get(DOMAIN, {})
    if store.get("services_registered"):
        hass.services.async_remove(DOMAIN, "move")
        hass.services.async_remove(DOMAIN, "click")
        hass.services.async_remove(DOMAIN, "scroll")
        store["services_registered"] = False
    return True
