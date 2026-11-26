# ak-sqlite3

SQLite database wrapper class for managing structured data storage with JSON serialization

## Features

- Simple interface for storing and retrieving structured data
- Automatic JSON serialization/deserialization
- SHA1-based deduplication
- Property management for additional metadata
- Timestamp tracking

## Installation

```bash
pip install -e .
```

## Usage

```python
from aksqlite3.ak_sqlite3 import AKSQLiteDB

# create sqlite db
db = AKSQLiteDB(sqlite_file_path="./test.db")

# define data
data = {"test":[1,2,3,4,5]}

# set/add data
success = db.set(data)

# show raw db result of data
print(db.get_raw())

# set property data
db.set_property("e5524e47",{"hello":"world","my":"destiny"})

# show property
print(db.get_property("e5524e47"))
```

## Running Tests

To run the tests, you can use pytest:

```bash
# Run all tests
poetry run pytest

# Or directly with pytest
python -m pytest tests/ -v

# Run with coverage
python -m pytest tests/ -v --cov=aksqlite3
```

## Dependencies

- Python >= 3.12
- jsonpickle >= 4.1.4

## License

MIT License
