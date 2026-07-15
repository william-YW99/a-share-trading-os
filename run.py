from pipeline.daily import run_daily


def main():
    result = run_daily()
    paths = result["paths"]
    payload = result["payload"]
    print("A-Share Trading OS completed")
    print(f"- {paths['state']}")
    print(f"- {paths['log']}")
    print(f"- {paths['report_md']}")
    print(f"- {paths['report_html']}")
    for row in payload["results"]:
        print(
            f"{row['position']['code']} {row['position']['name']} "
            f"{row['decision']['action']} score={row['decision']['score']} "
            f"execution={row['execution']['status']}"
        )


if __name__ == "__main__":
    main()
