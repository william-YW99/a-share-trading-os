import time

from pipeline.daily import run_daily


def run_job(job_type):
    print(f"A-Share Trading OS job starting: {job_type}")
    result = run_daily(job_type=job_type)
    print(f"A-Share Trading OS job completed: {job_type}")
    print(f"- {result['paths']['state']}")
    print(f"- {result['paths']['report_md']}")
    return result


def start():
    try:
        import schedule
    except ImportError as exc:
        raise RuntimeError("Install schedule before starting the scheduler: python -m pip install schedule") from exc

    schedule.every().day.at("09:30").do(run_job, job_type="market_open")
    schedule.every().day.at("15:10").do(run_job, job_type="after_close")
    print("A-Share Trading OS scheduler started: 09:30 market_open, 15:10 after_close")
    while True:
        schedule.run_pending()
        time.sleep(1)


if __name__ == "__main__":
    start()
