"""
SQLite database wrapper for managing structured data storage with JSON serialization.

MIT License

Copyright (c) 2026 DAPK

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

Author: DAPK

Example use:

from app_eb.libs.ak_sqlite3 import AKSQLiteDB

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

"""

import datetime
import hashlib
import logging
import os
import sqlite3
from enum import Enum

import jsonpickle

SQL_TABLE_NAME = "data"
SQL_FIELD_DATA_ID = "id"
SQL_FIELD_DATA_SHA = "sha"
SQL_FIELD_DATA_TIME = "time"
SQL_FIELD_DATA_BLOB = "blob"
SQL_FIELD_DATA_CUSTOM = "custom"
SQL_FIELDS_DATA = [
    SQL_FIELD_DATA_ID,
    SQL_FIELD_DATA_SHA,
    SQL_FIELD_DATA_TIME,
    SQL_FIELD_DATA_BLOB,
    SQL_FIELD_DATA_CUSTOM,
]

SQL_TABLE_NAME_PROPERTY = "properties"
SQL_FIELD_DATA_PROPERTY_ID = "id"
SQL_FIELD_DATA_PROPERTY_DATA_ID = "data_id"
SQL_FIELD_DATA_PROPERTY_KEY = "key"
SQL_FIELD_DATA_PROPERTY_VAL = "value"
SQL_FIELDS_DATA_PROPERTY = [
    SQL_FIELD_DATA_PROPERTY_ID,
    SQL_FIELD_DATA_PROPERTY_DATA_ID,
    SQL_FIELD_DATA_PROPERTY_KEY,
    SQL_FIELD_DATA_PROPERTY_VAL,
]
DEFAULT_PROPERTIES_KEY = "properties"

DUMMY_SQLITE_FILE = "./ak_sqlite.db"
DEFAULT_TABLE_CONSTRUCT = f"""
    CREATE TABLE IF NOT EXISTS {SQL_TABLE_NAME} (
        {SQL_FIELD_DATA_ID} INTEGER PRIMARY KEY,
        {SQL_FIELD_DATA_SHA} TEXT,
        {SQL_FIELD_DATA_TIME} TIMESTAMP,
        {SQL_FIELD_DATA_BLOB} BLOB,
        {SQL_FIELD_DATA_CUSTOM} TEXT
    );
"""
DEFAULT_TABLE_PROPERTY_CONSTRUCT = f"""
    CREATE TABLE IF NOT EXISTS {SQL_TABLE_NAME_PROPERTY} (
        {SQL_FIELD_DATA_PROPERTY_ID} INTEGER PRIMARY KEY,
        {SQL_FIELD_DATA_PROPERTY_DATA_ID} INTEGER,
        {SQL_FIELD_DATA_PROPERTY_KEY} TEXT,
        {SQL_FIELD_DATA_PROPERTY_VAL} TEXT
    );
"""
DEFAULT_TABLE_INSERT = f"INSERT INTO {SQL_TABLE_NAME} ({",".join(SQL_FIELDS_DATA[1:])}) VALUES ({",".join(["?" for q in SQL_FIELDS_DATA[1:]])})"
DEFAULT_CHECK_TABLE = "SELECT {SQL_FIELD_DATA_ID} FROM {SQL_TABLE_NAME}"


class KeyVal(Enum):
    KEY = "key"
    VAL = "val"


class AKSQLiteDB:
    """
    SQLite database wrapper class for managing structured data storage with JSON serialization.

    This class provides a high-level interface for storing, retrieving, and managing
    structured data in an SQLite database. It automatically handles JSON serialization/
    deserialization of Python objects, SHA1-based deduplication, and timestamp tracking.
    """

    def __init__(self, sqlite_file_path: str = DUMMY_SQLITE_FILE):
        # mkdirs
        os.makedirs(
            os.path.expanduser(os.path.dirname(sqlite_file_path)), exist_ok=True
        )

        # variables
        self.table_structure = [
            DEFAULT_TABLE_CONSTRUCT,
            DEFAULT_TABLE_PROPERTY_CONSTRUCT,
        ]

        # expand user path
        self.sqlite_file_path = os.path.expanduser(sqlite_file_path)

        # get connect
        self.conn = sqlite3.connect(self.sqlite_file_path)

        # get cursor
        self.cursor = self.conn.cursor()

        # validate table
        self._validate_table()

    def get_db_conn(self) -> sqlite3.Connection:
        """Returns the SQLite database connection object."""
        return self.conn

    def get_db_cursor(self) -> sqlite3.Cursor:
        """Returns the SQLite database cursor object."""
        return self.cursor

    def get(
        self,
        where: dict | None = None,
        operator: str = "AND",
        select_fields: list[str] | None = None,
    ):  # {"field": "value"}
        """Retrieves data from the database based on specified criteria.

        Args:
            where: Dictionary of field-value pairs to filter results
            operator: Logical operator to combine multiple where conditions (default: "AND")

        Returns:
            Decoded data object or None if no matching record found
        """
        if select_fields is None:
            select_fields = [SQL_FIELD_DATA_BLOB]
        elif select_fields is not None and isinstance(select_fields, str):
            select_fields = [select_fields]
        _data_set = None
        if where is None:
            _where = f"SELECT {",".join(select_fields)} FROM {SQL_TABLE_NAME}"
            _data_set = self.cursor.execute(_where).fetchone()
        else:
            _where = f" {operator} ".join([f"{f} = ?" for f in list(where.keys())])
            _data_set = self.cursor.execute(
                f"SELECT {",".join(select_fields)} FROM {SQL_TABLE_NAME} WHERE {_where}",
                tuple(where.values()),
            ).fetchone()
        logging.debug(f"Got result with query '{_where}'")
        if _data_set is None:
            return None
        _data_sets = {}
        _i = 0
        for field in select_fields:
            _data_sets.update(
                {
                    field: (
                        jsonpickle.decode(_data_set[_i])
                        if field == SQL_FIELD_DATA_BLOB
                        else _data_set[_i]
                    )
                }
            )
            _i += 1
        return (
            jsonpickle.decode(_data_set[0])
            if len(_data_set) == 1 and select_fields[0] == SQL_FIELD_DATA_BLOB
            else _data_sets
        )

    def getAll(self, *field_args) -> list:
        """Retrieves all records from the database with optional field selection.

        Args:
            *field_args: Variable length argument list of field names to retrieve

        Returns:
            List of dictionaries containing the requested fields and their values
        """
        _out = []
        _data_set = None
        _fields = [SQL_FIELD_DATA_BLOB]
        _fields.extend(field_args)
        _where = f"SELECT {",".join(_fields)} FROM {SQL_TABLE_NAME}"
        try:
            _data_set = self.cursor.execute(_where).fetchall()
        except sqlite3.Error as e:
            logging.error(
                f"Something goes wrong. Please check choosen fields '{[f for f in field_args]}'\n{e}"
            )
        if _data_set is not None:
            logging.debug(f"Found ({len(_data_set)}) records")
            for v in _data_set:
                if len(_fields) > 0:
                    _ii = 0  # index 0 is data_blob
                    _vv = {}
                    for fa in _fields:
                        _vv[fa] = jsonpickle.decode(v[_ii]) if _ii == 0 else v[_ii]
                        _ii += 1
                    _out.append(_vv)
                else:
                    _out.append(jsonpickle.decode(v[0]))
        else:
            logging.debug("No records found")
        return _out

    def get_raw(self):
        """Retrieves all raw data from the database without decoding.

        Returns:
            Raw database records as tuples or None if an error occurs
        """
        _data_set = None
        _where = f"SELECT * FROM {SQL_TABLE_NAME}"
        try:
            _data_set = self.cursor.execute(_where).fetchall()
        except sqlite3.Error as e:
            logging.error(f"Something goes wrong.\n{e}")
        return _data_set

    def store(self, data_input, custom_indicator: str | None = None):
        return self.set(data_input=data_input, custom_indicator=custom_indicator)

    def set(self, data_input, custom_indicator: str | None = None):
        """Stores data in the database with automatic deduplication.

        Args:
            data_input: The data to store (will be serialized to JSON)
            custom_indicator: Optional custom identifier for the data

        Returns:
            True if data was successfully stored, False otherwise
        """
        data_blob = None
        try:
            data_blob = jsonpickle.encode(data_input)
        except:
            logging.error("Could not pickle the data")
        data_custom = "" if custom_indicator is None else str(custom_indicator)
        data_sha = AKSQLiteDB.SHA1(str(data_blob) + str(custom_indicator))
        data_time = datetime.datetime.now().timestamp()
        insert_data = (data_sha, data_time, data_blob, data_custom)
        if self._check_if_sha_exists(data_sha) is False and data_blob is not None:
            try:
                logging.debug(f"Stored data ({data_sha})")
                self.cursor.execute(DEFAULT_TABLE_INSERT, insert_data)
                self.conn.commit()
                return True, self.cursor.lastrowid
            except sqlite3.Error as e:
                logging.error(e)
                return False, None
        else:
            fetch_data = self.get(
                where={SQL_FIELD_DATA_SHA: data_sha}, select_fields=SQL_FIELDS_DATA
            )
            logging.debug(f"Data '{data_custom}' ({data_sha}) is already stored")
            return False, fetch_data[SQL_FIELD_DATA_ID]

    def get_property(
        self, entry_indicator: str, with_data: bool = False
    ) -> dict | list:
        """Retrieves property data associated with an entry.

        Args:
            entry_indicator: Identifier for the entry (ID or SHA prefix)
            with_data: Whether to include the main data in the result

        Returns:
            Configuration data as dictionary or list of properties
        """
        _exists = self._entry_exists(entry_indicator)
        _property = _exists[1]
        _results = []
        if _exists[0] is True:
            _id = int(_exists[1][SQL_FIELD_DATA_ID])
            _select = f"SELECT {",".join(SQL_FIELDS_DATA_PROPERTY)} FROM {SQL_TABLE_NAME_PROPERTY} WHERE {SQL_FIELD_DATA_PROPERTY_DATA_ID} = ?"
            self.cursor.execute(_select, (_id,))
            data = self.cursor.fetchall()
            for d in data:
                i = 0
                _r = {}
                for f in SQL_FIELDS_DATA_PROPERTY:
                    _r[f] = d[i]
                    i += 1
                _results.append(_r)
        if with_data is True:
            _property[DEFAULT_PROPERTIES_KEY] = _results
            return _property
        else:
            return _results

    def set_property(self, entry_indicator: str | int, key_values: dict) -> tuple:
        """Sets or updates property key-value pairs for an entry.

        Args:
            entry_indicator: Identifier for the entry (ID or SHA prefix)
            key_values: Dictionary of key-value pairs to store as property
        """
        _exists = self._entry_exists(entry_indicator)
        if _exists[0] is True:
            _id = int(_exists[1][SQL_FIELD_DATA_ID])
            for k, v in key_values.items():
                if self._property_entry_exists(_id, [k]) is True:
                    _update = f"UPDATE {SQL_TABLE_NAME_PROPERTY} SET {SQL_FIELD_DATA_PROPERTY_VAL} = ? WHERE {SQL_FIELD_DATA_PROPERTY_KEY} = ?"
                    self.cursor.execute(_update, (v, k))
                    self.conn.commit()
                else:
                    _insert = f"INSERT INTO {SQL_TABLE_NAME_PROPERTY} ({",".join(SQL_FIELDS_DATA_PROPERTY[1:])}) VALUES ({",".join(["?" for q in SQL_FIELDS_DATA_PROPERTY[1:]])})"
                    try:
                        self.cursor.execute(_insert, (_id, k, v))
                        self.conn.commit()
                    except sqlite3.Error as e:
                        logging.error(e)
        return _exists

    def delete(self, args: dict):  # {field: "(match)"}
        """Deletes records from the database based on specified criteria.

        Args:
            args: Dictionary of field-value pairs to match for deletion
        """
        _ret = []
        if len(args) > 0:
            for k, v in args.items():
                _where = k + " = ?"
                _sql = f"DELETE FROM {SQL_TABLE_NAME} WHERE {_where}"
                try:
                    self.cursor.execute(_sql, (v,))
                    self.conn.commit()
                    lastrowid = self.cursor.lastrowid
                    logging.debug(f"Delete with query '{_sql}' successfully.")
                    self.cursor.execute(
                        f"DELETE FROM {SQL_TABLE_NAME_PROPERTY} WHERE {SQL_FIELD_DATA_ID} = ?",
                        (lastrowid,),
                    )
                    self.conn.commit()
                    logging.debug(f"Delete related property datas by id '{lastrowid}'.")
                    _ret.append(True)
                except sqlite3.OperationalError as e:
                    logging.error(f"Could not delete queries '{_sql}'\n{e}")
                    _ret.append(False)
        else:
            _ret.append(False)
        return False if False in _ret else True

        """
        _where = [f + " = ?" for f in list(args.keys())]
        sql_query = f'DELETE FROM {SQL_TABLE_NAME} WHERE {" OR ".join(_where)}'
        try:
            self.cursor.execute(sql_query, tuple(args.values()))
            self.conn.commit()
            lastrowid = self.cursor.lastrowid
            logging.debug(f"Delete with query '{sql_query}' successfully.")
            self.cursor.execute(f"DELETE FROM {SQL_TABLE_NAME_PROPERTY} WHERE {SQL_FIELD_DATA_ID} = ?", (lastrowid, ))
            self.conn.commit()
            logging.debug(f"Delete related property datas by id '{lastrowid}'.")
            return True
        except sqlite3.OperationalError as e:
            logging.error(f"Could not delete query '{sql_query}'\n{e}")
            return False
        """
        return False

    def _validate_table(self):
        """Validates that the required database tables exist, creating them if necessary."""
        # check if table already created
        if os.path.isfile(self.sqlite_file_path) is False:
            self._create_sqlite_db_table()
        else:
            self._validate_table_not_exists_creates()

    def _validate_table_not_exists_creates(self):
        """Checks if tables exist and creates them if they don't."""
        if self._check_if_sqlite_db_table_exists() is False:
            self._create_sqlite_db_table()

    def _check_if_sha_exists(self, sha_input: str) -> bool:
        """Checks if a record with the given SHA hash already exists in the database.

        Args:
            sha_input: SHA hash to check for existence

        Returns:
            True if SHA exists, False otherwise
        """
        try:
            res = self.cursor.execute(
                f"SELECT {SQL_FIELD_DATA_SHA} FROM {SQL_TABLE_NAME} WHERE {SQL_FIELD_DATA_SHA} = ?",
                (sha_input,),
            ).fetchone()[0]
            return sha_input == res
        except:
            return False

    def _check_if_sqlite_db_table_exists(self) -> bool:
        """Checks if the main data table exists in the database.

        Returns:
            True if table exists, False otherwise
        """
        try:
            logging.debug("Check if SQLite DB table exists")
            res = self.cursor.execute(DEFAULT_CHECK_TABLE).fetchone()
            if res is not None:
                logging.debug("SQLite DB table exists")
                return True
            else:
                logging.debug("SQLite DB table does not exists")
                return False
        except:
            logging.debug("SQLite DB table does not exists")
            return False

    def _property_entry_exists(
        self, data_id: int, matches: list, key_val: KeyVal = KeyVal.KEY
    ):
        """Checks if property entries exist for given keys or values.

        Args:
            data_id: ID of the data entry
            matches: List of keys or values to check
            key_val: Whether to match keys or values (default: KeyVal.KEY)

        Returns:
            Boolean or dictionary indicating which matches were found
        """
        _results = {}
        for match in matches:
            _select = f"SELECT * FROM {SQL_TABLE_NAME_PROPERTY} WHERE {SQL_FIELD_DATA_PROPERTY_DATA_ID} = ? AND {(SQL_FIELD_DATA_PROPERTY_KEY if key_val == KeyVal.KEY else SQL_FIELD_DATA_PROPERTY_VAL)} = ?"
            self.cursor.execute(_select, (data_id, match))
            data = self.cursor.fetchone()
            if data is None:
                _results[match] = False
            else:
                _results[match] = True if len(data) > 0 else False
        if len(_results.keys()) == 1:
            return _results[match]
        else:
            return _results

    def _entry_exists(self, entry_indicator: str | int, as_dict: bool = True):
        """Checks if a data entry exists based on ID or SHA prefix.

        Args:
            entry_indicator: Entry ID (integer) or SHA prefix (string)
            as_dict: Whether to return results as dictionary (default: True)

        Returns:
            Tuple indicating existence and the entry data
        """
        qry = None
        if isinstance(entry_indicator, str) and entry_indicator.isdigit():
            qry = (
                f"SELECT {",".join(SQL_FIELDS_DATA)} FROM {SQL_TABLE_NAME} WHERE {SQL_FIELD_DATA_ID} = ?",
                (int(entry_indicator),),
            )
        elif isinstance(entry_indicator, int):
            qry = (
                f"SELECT {",".join(SQL_FIELDS_DATA)} FROM {SQL_TABLE_NAME} WHERE {SQL_FIELD_DATA_ID} = ?",
                (entry_indicator,),
            )
        else:
            qry = (
                f"SELECT {",".join(SQL_FIELDS_DATA)} FROM {SQL_TABLE_NAME} WHERE {SQL_FIELD_DATA_SHA} LIKE ? || '%'",
                (str(entry_indicator),),
            )
        if qry is not None:
            try:
                self.cursor.execute(qry[0], qry[1])
                data = self.cursor.fetchone()
                if data is not None:
                    if as_dict is True:
                        data = self._db_result_to_dict(data, SQL_FIELDS_DATA)
                    return True, data
                else:
                    return False, None
            except:
                return False, None
        else:
            return False, None

    def _db_result_to_dict(self, data: tuple, args):
        """Converts database result tuple to dictionary.

        Args:
            data: Database result tuple
            args: Field names corresponding to tuple elements

        Returns:
            Dictionary mapping field names to values
        """
        i = 0
        r = {}
        for e in data:
            r[args[i]] = e
            i += 1
        return r

    def _create_sqlite_db_table(self):
        """Creates the database tables if they don't exist."""
        logging.debug("Create SQLite DB table")
        for _tb_struct in self.table_structure:
            self.cursor.execute(_tb_struct)
        self.conn.commit()

    @staticmethod
    def GetDB(sqlite_file_path: str = DUMMY_SQLITE_FILE) -> sqlite3.Connection:
        """Static method to get a database connection.

        Args:
            sqlite_file_path: Path to the SQLite database file

        Returns:
            SQLite database connection object
        """
        db = AKSQLiteDB(sqlite_file_path=sqlite_file_path)
        return db.get_db_conn()

    @staticmethod
    def Get(
        where: dict | None = None,
        operator: str = "AND",
        sqlite_file_path: str = DUMMY_SQLITE_FILE,
    ):
        """Static method to retrieve data from the database.

        Args:
            where: Dictionary of field-value pairs to filter results
            operator: Logical operator to combine multiple where conditions
            sqlite_file_path: Path to the SQLite database file

        Returns:
            Retrieved data or None if no matching record found
        """
        db = AKSQLiteDB(sqlite_file_path=sqlite_file_path)
        return db.get(where=where, operator=operator)

    @staticmethod
    def SHA1(msg: str) -> str:
        """Generates SHA1 hash of a message.

        Args:
            msg: Message to hash

        Returns:
            SHA1 hash as hexadecimal string
        """
        return hashlib.sha1(msg.encode()).hexdigest()
