"""Legacy command retained; canonical data now lives only in data.csv."""
from lottery import load_data

if __name__ == '__main__':
    print(f'Validated {len(load_data())} draws. Run python train_model.py next.')
