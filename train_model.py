"""Reproducible time-ordered window evaluation; no serialized model needed."""
from lottery import save_report
import json

if __name__ == '__main__':
    print(json.dumps(save_report(), ensure_ascii=False, indent=2))
