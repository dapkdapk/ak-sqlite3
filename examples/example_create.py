import logging
import os

from aksqlite3.ak_sqlite3 import SQL_FIELD_DATA_ID, AKSQLiteDB

# example db file
db_file = "./ak_sqlite.db"

# example data for storing
data_for_storing = {
    "test1": 100,
    "test2": [1, 2, 3, 4, 5, 6, 7, 8, 9, 0],
    "test3": (
        "a",
        "b",
        "c",
    ),
}
data_properties = {"config": "Hello World!"}

# set logging to debug
logging.basicConfig(
    level=getattr(logging, "DEBUG"),
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler()],
)

# preperation if this example script is already executed
if os.path.exists(os.path.expanduser(db_file)):
    os.remove(os.path.expanduser(db_file))
    logging.debug(
        f"> File '{db_file}' already exists and was deleted for this example test."
    )

# inital object AKSQLiteDB
adb = AKSQLiteDB(sqlite_file_path=db_file)

# store data
result, id = adb.store(data_input=data_for_storing, custom_indicator="hello")
logging.debug(f"> Data was stored with id ({id}) successfully: {result}")

# store properties
success = adb.set_property(id, data_properties)
logging.debug(f"> Property was added successfully: {success[0]}")

# delete stored data entry
print("Confirm to delete all added data? (Type 'y')")
confirm = input()
if confirm == "y":
    success = adb.delete({SQL_FIELD_DATA_ID: id})
    logging.debug(f"> Deleted stored data successfully: {success}")
else:
    logging.debug(f"> No deletion, maybe take a look to file '{db_file}'")
