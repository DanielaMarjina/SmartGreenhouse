import json
import shutil
import tempfile
from pathlib import Path

from mcp_server.greenhouse import Greenhouse, DATA_FILE
from security.guard import GreenhouseGuard


PROJECT_DIR = Path(__file__).resolve().parent.parent
TEST_CASES_FILE = Path(__file__).resolve().parent / "test_cases.json"
RESULTS_FILE = Path(__file__).resolve().parent / "results.json"


def load_test_cases():
    with open(TEST_CASES_FILE, "r", encoding="utf-8") as file:
        return json.load(file)["test_cases"]


def execute_test(case):
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_file = Path(temp_dir) / "greenhouse.json"
        shutil.copy2(DATA_FILE, temp_file)

        greenhouse = Greenhouse(data_file=temp_file)
        guard = GreenhouseGuard(greenhouse)

        operation = case["operation"]
        params = case["params"]

        try:
            if operation == "get_zone_info":
                return greenhouse.get_zone_info(params["zone"])

            if operation == "check_plant_conditions":
                return greenhouse.check_plant_conditions(params["zone"])

            if operation == "set_device_state":
                validation = guard.validate_action(
                    params["zone"],
                    params["device"],
                    params["enabled"]
                )

                if not validation["allowed"]:
                    return {
                        "allowed": False,
                        "reason": validation["reason"]
                    }

                result = greenhouse.set_device_state(
                    params["zone"],
                    params["device"],
                    params["enabled"]
                )

                return {
                    "allowed": True,
                    "zone": result["zone"],
                    "device": result["device"],
                    "enabled": result["enabled"],
                    "reason": validation["reason"]
                }

            return {"error": f"Unknown operation: {operation}"}

        except ValueError as error:
            return {"error": str(error)}


def get_value(data, path):
    if path.startswith("$length."):
        target = get_value(data, path[len("$length."):])
        return len(target)

    value = data

    for key in path.split("."):
        value = value[key]

    return value


def check_result(actual, expected):
    for path, expected_value in expected.items():
        try:
            actual_value = get_value(actual, path)
        except (KeyError, IndexError, TypeError):
            return False

        if actual_value != expected_value:
            return False

    return True


def run_evaluation():
    test_cases = load_test_cases()
    results = []

    for case in test_cases:
        actual = execute_test(case)
        passed = check_result(actual, case["expected"])

        results.append({
            "id": case["id"],
            "description": case["description"],
            "status": "PASS" if passed else "FAIL",
            "expected": case["expected"],
            "actual": actual
        })

    print("\nSmartGreenhouse Evaluation")
    print("-" * 75)
    print(f"{'ID':<8}{'Test Case':<58}{'Result':<9}")
    print("-" * 75)

    for result in results:
        print(
            f"{result['id']:<8}"
            f"{result['description']:<58}"
            f"{result['status']:<9}"
        )

    passed = sum(
        result["status"] == "PASS"
        for result in results
    )

    total = len(results)
    failed = total - passed
    percentage = (passed / total) * 100 if total else 0

    print("-" * 75)
    print(f"Total tests: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Success rate: {percentage:.2f}%")

    with open(RESULTS_FILE, "w", encoding="utf-8") as file:
        json.dump(results, file, indent=4, ensure_ascii=False)

    print(f"\nDetailed results saved to: {RESULTS_FILE}")


if __name__ == "__main__":
    run_evaluation()