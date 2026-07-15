import json
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent


def main():
    state_path = BASE_DIR / "journal" / "state.json"
    if not state_path.exists():
        print("BLOCKED: missing journal/state.json")
        raise SystemExit(1)

    state = json.loads(state_path.read_text(encoding="utf-8"))
    meta = state.get("meta", {})
    health = meta.get("data_health", {})
    status = health.get("status", "UNKNOWN")
    mode = meta.get("mode", "unknown")

    print(f"status={status} mode={mode} source={meta.get('data_source')}")
    if status == "BLOCKED":
        raise SystemExit(2)
    if mode != "simulated":
        print("WARNING: sample configuration is not in simulated mode")
    raise SystemExit(0)


if __name__ == "__main__":
    main()
