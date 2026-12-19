from mcp.server.fastmcp import FastMCP
from mcp_server.greenhouse import Greenhouse


mcp = FastMCP("SmartGreenhouse")
greenhouse = Greenhouse()


@mcp.tool()
def get_greenhouse_state() -> dict:
    return greenhouse.get_state()


@mcp.tool()
def get_zone_info(zone: str) -> dict:
    try:
        return greenhouse.get_zone_info(zone)
    except ValueError as error:
        return {"success": False, "error": str(error)}


@mcp.tool()
def check_plant_conditions(zone: str) -> dict:
    try:
        return greenhouse.check_plant_conditions(zone)
    except ValueError as error:
        return {"success": False, "error": str(error)}


@mcp.tool()
def set_device_state(zone: str, device: str, enabled: bool) -> dict:
    try:
        result = greenhouse.set_device_state(zone, device, enabled)
        return {"success": True, **result}
    except ValueError as error:
        return {"success": False, "error": str(error)}


if __name__ == "__main__":
    mcp.run(transport="stdio")
