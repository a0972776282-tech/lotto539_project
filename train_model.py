"""Original random forest with a six-calendar-month training window."""
from lottery import save_report
import json

if __name__ == '__main__':
    report = save_report()
    print(json.dumps({key: value for key, value in report.items() if key != 'backtest'}, ensure_ascii=False, indent=2))
