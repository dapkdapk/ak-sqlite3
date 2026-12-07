"""
Unit tests for AKSQLiteDB class.
"""

import os
import tempfile

import pytest

from aksqlite3.ak_sqlite3 import AKSQLiteDB


class TestAKSQLiteDB:
    """Test suite for AKSQLiteDB class."""

    @pytest.fixture(autouse=True)
    def setup_method(self):
        """Setup temporary database for testing."""
        # Create a temporary file for the test database
        self.temp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.temp_db.close()
        self.db_path = self.temp_db.name
        self.db = AKSQLiteDB(sqlite_file_path=self.db_path)
        yield
        # Cleanup after test
        os.unlink(self.db_path)

    def test_init_creates_database(self):
        """Test that initialization creates database file."""
        assert os.path.exists(self.db_path)

    def test_get_db_conn_returns_connection(self):
        """Test that get_db_conn returns a valid connection."""
        conn = self.db.get_db_conn()
        assert conn is not None

    def test_get_db_cursor_returns_cursor(self):
        """Test that get_db_cursor returns a valid cursor."""
        cursor = self.db.get_db_cursor()
        assert cursor is not None

    def test_set_and_get_data(self):
        """Test setting and getting data."""
        # Test data
        test_data = {"name": "test", "value": 123}

        # Set data
        success, row_id = self.db.set(test_data)
        assert success is True
        assert row_id is not None

        # Get data
        retrieved_data = self.db.get()
        assert retrieved_data == test_data

    def test_set_duplicate_data(self):
        """Test that duplicate data is not stored."""
        # Test data
        test_data = {"name": "test", "value": 123}

        # Set data first time
        success1, row_id1 = self.db.set(test_data)
        assert success1 is True
        assert row_id1 is not None

        # Try to set same data again
        success2, row_id2 = self.db.set(test_data)
        assert success2 is False  # Should not succeed as it's a duplicate
        assert row_id2 is not None  # But should return the existing row ID

    def test_sha1_static_method(self):
        """Test SHA1 static method."""
        msg = "test message"
        sha_hash = AKSQLiteDB.SHA1(msg)
        assert isinstance(sha_hash, str)
        assert len(sha_hash) == 40  # SHA1 is 40 characters

    def test_set_property_and_get_property(self):
        """Test setting and getting properties."""
        # Test data
        test_data = {"name": "test", "value": 123}

        # Set data
        success, row_id = self.db.set(test_data)
        assert success is True

        # Set property
        properties = {"key1": "value1", "key2": "value2"}
        self.db.set_property(row_id, properties)

        # Get property
        retrieved_properties = self.db.get_property(row_id)
        assert len(retrieved_properties) == 2

        # Check property values
        prop_dict = {prop["key"]: prop["value"] for prop in retrieved_properties}
        assert prop_dict["key1"] == "value1"
        assert prop_dict["key2"] == "value2"

    def test_update_existing_property(self):
        """Test updating an existing property."""
        # Test data
        test_data = {"name": "test", "value": 123}

        # Set data
        success, row_id = self.db.set(test_data)
        assert success is True

        # Set initial property
        properties = {"key1": "initial_value"}
        self.db.set_property(row_id, properties)

        # Update property
        updated_properties = {"key1": "updated_value"}
        self.db.set_property(row_id, updated_properties)

        # Get property
        retrieved_properties = self.db.get_property(row_id)
        assert len(retrieved_properties) == 1
        assert retrieved_properties[0]["value"] == "updated_value"

    def test_delete_record(self):
        """Test deleting a record."""
        # Test data

    def test_delete_record(self):
        """Test deleting a record."""
        # Test data
        test_data = {"name": "test", "value": 123}
        custom_indicator = "to_delete"

        # Set data
        success, row_id = self.db.set(test_data, custom_indicator)
        assert success is True

        # Verify data exists
        retrieved_data = self.db.get({"custom": custom_indicator})
        assert retrieved_data == test_data

        # Delete data
        delete_success = self.db.delete({"custom": custom_indicator})
        assert delete_success is True

        # Verify data is deleted
        retrieved_data = self.db.get({"custom": custom_indicator})
        assert retrieved_data is None
        test_data = {"name": "test", "value": 123}
        custom_indicator = "to_delete"

        # Set data
        success, row_id = self.db.set(test_data, custom_indicator)
        assert success is True

        # Verify data exists
        retrieved_data = self.db.get({"custom": custom_indicator})
        assert retrieved_data == test_data

        # Delete data
        delete_success = self.db.delete({"custom": custom_indicator})
        assert delete_success is True

        # Verify data is deleted
        retrieved_data = self.db.get({"custom": custom_indicator})
        assert retrieved_data is None

    def test_get_static_method(self):
        """Test Get static method."""
        # Test data
        test_data = {"name": "test", "value": 123}
        custom_indicator = "static_test"

        # Create temp database for static method test
        temp_db_static = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        temp_db_static.close()

        try:
            # Set data using instance
            db = AKSQLiteDB(sqlite_file_path=temp_db_static.name)
            db.set(test_data, custom_indicator)

            # Get data using static method
            retrieved_data = AKSQLiteDB.Get(
                where={"custom": custom_indicator}, sqlite_file_path=temp_db_static.name
            )
            assert retrieved_data == test_data
        finally:
            os.unlink(temp_db_static.name)

    def test_get_db_static_method(self):
        """Test GetDB static method."""
        # Create temp database for static method test
        temp_db_static = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        temp_db_static.close()

        try:
            # Get connection using static method
            conn = AKSQLiteDB.GetDB(sqlite_file_path=temp_db_static.name)
            assert conn is not None

            # Verify we can execute a query
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            assert result[0] == 1
        finally:
            os.unlink(temp_db_static.name)

    def test_entry_exists_method(self):
        """Test internal _entry_exists method indirectly."""
        # Test data
        test_data = {"name": "test", "value": 123}

        # Set data
        success, row_id = self.db.set(test_data)
        assert success is True

        # We can test this indirectly by using methods that use _entry_exists
        # Set property which uses _entry_exists internally
        properties = {"key1": "value1"}
        result = self.db.set_property(row_id, properties)
        assert result[0] is True  # entry exists

    def test_property_entry_exists_method(self):
        """Test internal _property_entry_exists method indirectly."""
        # Test data
        test_data = {"name": "test", "value": 123}

        # Set data
        success, row_id = self.db.set(test_data)
        assert success is True

        # Set a property
        properties = {"key1": "value1"}
        self.db.set_property(row_id, properties)

        # Set the same property again (this uses _property_entry_exists)
        properties_update = {"key1": "value2"}
        self.db.set_property(row_id, properties_update)

        # Verify update worked
        retrieved_properties = self.db.get_property(row_id)
        assert retrieved_properties[0]["value"] == "value2"
        success2, row_id2 = self.db.set(test_data)
        assert success2 is False
        # When data already exists, row_id2 should contain the existing ID, not None
        assert row_id2 is not None

    def test_set_with_custom_indicator(self):
        """Test setting data with custom indicator."""
        # Test data
        test_data = {"name": "test", "value": 123}
        custom_indicator = "custom_tag"

        # Set data with custom indicator
        success, row_id = self.db.set(test_data, custom_indicator)
        assert success is True
        assert row_id is not None

    def test_get_all_records(self):
        """Test getting all records."""
        # Test data
        test_data1 = {"name": "test1", "value": 123}
        test_data2 = {"name": "test2", "value": 456}

        # Set data
        self.db.set(test_data1)
        self.db.set(test_data2)

        # Get all records
        all_records = self.db.getAll()
        assert len(all_records) == 2
        assert all_records[0]["blob"] == test_data1
        assert all_records[1]["blob"] == test_data2

    def test_get_all_with_fields(self):
        """Test getting all records with specific fields."""
        # Test data
        test_data = {"name": "test", "value": 123}
        custom_indicator = "custom_tag"

        # Set data
        self.db.set(test_data, custom_indicator)

        # Get all records with custom field
        all_records = self.db.getAll("custom")
        assert len(all_records) == 1
        assert all_records[0]["blob"] == test_data
        assert all_records[0]["custom"] == custom_indicator

    def test_get_raw(self):
        """Test getting raw database records."""
        # Test data
        test_data = {"name": "test", "value": 123}

        # Set data
        self.db.set(test_data)

        # Get raw records
        raw_records = self.db.get_raw()
        assert len(raw_records) == 1
        assert len(raw_records[0]) == 5  # id, sha, time, blob, custom

    def test_get_with_where_clause(self):
        """Test getting data with where clause."""
        # Test data
        test_data = {"name": "test", "value": 123}
        custom_indicator = "custom_tag"

        # Set data
        self.db.set(test_data, custom_indicator)

        # Get data with where clause
        retrieved_data = self.db.get({"custom": custom_indicator})
        assert retrieved_data == test_data

    def test_store_alias(self):
        """Test that store method is alias for set method."""
        # Test data
        test_data = {"name": "test", "value": 123}

        # Store data
        success, row_id = self.db.store(test_data)
        assert success is True
        assert row_id is not None
