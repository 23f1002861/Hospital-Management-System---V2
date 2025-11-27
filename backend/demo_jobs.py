from backend import create_app
from backend.tasks import send_daily_reminders, send_monthly_report

app = create_app()

def run_demo():
    with app.app_context():
        print("1. Triggering Daily Reminders...")
        result_daily = send_daily_reminders()
        print(f"   Result: {result_daily}")
        
        print("\n2. Triggering Monthly Reports...")
        result_monthly = send_monthly_report()
        print(f"   Result: {result_monthly}")
        
        print("\nDone! Check MailHog (http://localhost:8025) to see the emails.")

if __name__ == "__main__":
    run_demo()
