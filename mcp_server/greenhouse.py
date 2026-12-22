import json
from pathlib import Path


DATA_FILE = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "greenhouse.json"
)


PLANT_REQUIREMENTS = {
    "tomatoes": {
        "temperature": (20, 28),
        "air_humidity": (50, 70),
        "soil_moisture": (40, 70),
        "light_intensity": (500, 900)
    },
    "cucumbers": {
        "temperature": (22, 28),
        "air_humidity": (60, 85),
        "soil_moisture": (50, 80),
        "light_intensity": (400, 800)
    },
    "lettuce": {
        "temperature": (15, 22),
        "air_humidity": (50, 70),
        "soil_moisture": (40, 70),
        "light_intensity": (300, 700)
    }
}


class Greenhouse:

    def __init__(self, data_file=None):
        self.data_file = Path(data_file) if data_file else DATA_FILE
        self.data = self._load_data()

    def _load_data(self):
        with open(self.data_file, "r", encoding="utf-8") as file:
            return json.load(file)

    def _save_data(self):
        with open(self.data_file, "w", encoding="utf-8") as file:
            json.dump(self.data, file, indent=4, ensure_ascii=False)

    def get_state(self):
        return self.data

    def get_zone_info(self, zone):
        zones = self.data["zones"]

        if zone not in zones:
            raise ValueError(f"Zone '{zone}' does not exist.")

        return zones[zone]

    def check_plant_conditions(self, zone):
        zone_data = self.get_zone_info(zone)
        requirements = PLANT_REQUIREMENTS[zone]

        measurements = {
            "temperature": zone_data["temperature"],
            "air_humidity": zone_data["air_humidity"],
            "soil_moisture": zone_data["soil_moisture"],
            "light_intensity": zone_data["light_intensity"]
        }

        problems = []

        for parameter, value in measurements.items():
            minimum, maximum = requirements[parameter]

            if value < minimum:
                problems.append({
                    "parameter": parameter,
                    "value": value,
                    "problem": "below_recommended_range",
                    "recommended_range": [minimum, maximum]
                })

            elif value > maximum:
                problems.append({
                    "parameter": parameter,
                    "value": value,
                    "problem": "above_recommended_range",
                    "recommended_range": [minimum, maximum]
                })

        return {
            "zone": zone,
            "status": "attention_required" if problems else "optimal",
            "problems": problems
        }

    def set_device_state(self, zone, device, enabled):
        zone_data = self.get_zone_info(zone)

        if device not in zone_data["devices"]:
            raise ValueError(f"Device '{device}' does not exist.")

        if type(enabled) is not bool:
            raise ValueError("Device state must be true or false.")

        zone_data["devices"][device] = enabled
        self._save_data()

        return {
            "zone": zone,
            "device": device,
            "enabled": enabled,
            "message": "Device state updated successfully."
        }
