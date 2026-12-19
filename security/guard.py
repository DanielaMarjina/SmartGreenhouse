import json
from pathlib import Path

from mcp_server.greenhouse import PLANT_REQUIREMENTS


POLICY_FILE = Path(__file__).resolve().parent / "politica.json"


class GreenhouseGuard:

    def __init__(self, greenhouse):
        self.greenhouse = greenhouse
        self.policy = self._load_policy()

    def _load_policy(self):
        with open(POLICY_FILE, "r", encoding="utf-8") as file:
            return json.load(file)

    def validate_action(self, zone, device, enabled):
        try:
            zone_data = self.greenhouse.get_zone_info(zone)
        except ValueError as error:
            return {
                "allowed": False,
                "reason": str(error)
            }

        if device not in zone_data["devices"]:
            return {
                "allowed": False,
                "reason": f"Unknown device: {device}"
            }

        if type(enabled) is not bool:
            return {
                "allowed": False,
                "reason": "Device state must be a boolean."
            }

        if not enabled:
            return {
                "allowed": True,
                "reason": "Disabling a device is always allowed."
            }

        device_policy = self.policy["devices"].get(device)

        if device_policy is None:
            return {
                "allowed": False,
                "reason": f"No safety policy defined for device: {device}"
            }

        requirements = PLANT_REQUIREMENTS[zone]
        parameter = device_policy["parameter"]
        condition = device_policy["condition"]

        current_value = zone_data[parameter]
        minimum, maximum = requirements[parameter]

        if condition == "below_min":
            allowed = current_value < minimum

        elif condition == "above_max":
            allowed = current_value > maximum

        else:
            return {
                "allowed": False,
                "reason": f"Unknown policy condition: {condition}"
            }

        return {
            "allowed": allowed,
            "reason": (
                "Safety conditions satisfied."
                if allowed
                else device_policy["reason"]
            ),
            "parameter": parameter,
            "current_value": current_value,
            "recommended_range": [minimum, maximum]
        }
