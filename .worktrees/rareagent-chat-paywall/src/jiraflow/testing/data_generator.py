# SPDX-License-Identifier: MIT
"""
Test Data Generator

Generates realistic test data for various scenarios.
"""

from __future__ import annotations

import random
import string
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any
from uuid import uuid4


class DataType(str, Enum):
    """Data types for generation."""

    STRING = "string"
    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    DATE = "date"
    DATETIME = "datetime"
    EMAIL = "email"
    PHONE = "phone"
    URL = "url"
    UUID = "uuid"
    NAME = "name"
    ADDRESS = "address"
    COMPANY = "company"
    CREDIT_CARD = "credit_card"
    JSON = "json"
    ARRAY = "array"


@dataclass
class FieldSpec:
    """Specification for a data field."""

    name: str
    data_type: DataType
    required: bool = True
    nullable: bool = False

    # Constraints
    min_length: int | None = None
    max_length: int | None = None
    min_value: float | None = None
    max_value: float | None = None
    pattern: str | None = None
    choices: list[Any] | None = None

    # Nested fields (for JSON/objects)
    nested_fields: list[FieldSpec] = field(default_factory=list)

    # Array item spec
    array_item_type: DataType | None = None


@dataclass
class DataProfile:
    """Profile defining a data entity."""

    name: str
    fields: list[FieldSpec] = field(default_factory=list)
    description: str | None = None

    # Relationships
    relationships: dict[str, str] = field(default_factory=dict)


@dataclass
class GeneratedRecord:
    """A generated data record."""

    profile_name: str
    data: dict[str, Any]
    is_valid: bool = True
    validation_errors: list[str] = field(default_factory=list)


class DataFactory:
    """Factory for generating data values."""

    def __init__(self, seed: int | None = None) -> None:
        if seed:
            random.seed(seed)

        # Sample data pools
        self._first_names = [
            "James",
            "Mary",
            "John",
            "Patricia",
            "Robert",
            "Jennifer",
            "Michael",
            "Linda",
            "William",
            "Elizabeth",
            "David",
            "Barbara",
            "Richard",
            "Susan",
            "Joseph",
            "Jessica",
            "Thomas",
            "Sarah",
        ]

        self._last_names = [
            "Smith",
            "Johnson",
            "Williams",
            "Brown",
            "Jones",
            "Garcia",
            "Miller",
            "Davis",
            "Rodriguez",
            "Martinez",
            "Hernandez",
            "Lopez",
            "Gonzalez",
            "Wilson",
            "Anderson",
            "Thomas",
            "Taylor",
            "Moore",
        ]

        self._domains = [
            "example.com",
            "test.com",
            "demo.org",
            "sample.net",
        ]

        self._companies = [
            "Acme Corp",
            "Tech Solutions",
            "Global Industries",
            "Digital Dynamics",
            "Innovation Labs",
            "Future Systems",
            "Cloud Computing Inc",
            "Data Services",
        ]

        self._streets = [
            "Main St",
            "Oak Ave",
            "Maple Dr",
            "Cedar Ln",
            "Park Blvd",
            "Elm St",
            "Pine Rd",
            "Washington Ave",
            "Lincoln Way",
            "Highland Dr",
        ]

        self._cities = [
            "New York",
            "Los Angeles",
            "Chicago",
            "Houston",
            "Phoenix",
            "Philadelphia",
            "San Antonio",
            "San Diego",
            "Dallas",
            "San Jose",
        ]

        self._states = ["NY", "CA", "IL", "TX", "AZ", "PA", "FL", "OH", "GA", "NC"]

    def generate(
        self,
        data_type: DataType,
        spec: FieldSpec | None = None,
    ) -> Any:
        """Generate a value of the specified type."""
        generators = {
            DataType.STRING: self._generate_string,
            DataType.INTEGER: self._generate_integer,
            DataType.FLOAT: self._generate_float,
            DataType.BOOLEAN: self._generate_boolean,
            DataType.DATE: self._generate_date,
            DataType.DATETIME: self._generate_datetime,
            DataType.EMAIL: self._generate_email,
            DataType.PHONE: self._generate_phone,
            DataType.URL: self._generate_url,
            DataType.UUID: self._generate_uuid,
            DataType.NAME: self._generate_name,
            DataType.ADDRESS: self._generate_address,
            DataType.COMPANY: self._generate_company,
            DataType.CREDIT_CARD: self._generate_credit_card,
            DataType.JSON: self._generate_json,
            DataType.ARRAY: self._generate_array,
        }

        generator = generators.get(data_type, self._generate_string)
        return generator(spec)

    def _generate_string(self, spec: FieldSpec | None = None) -> str:
        """Generate a random string."""
        if spec and spec.choices:
            return random.choice(spec.choices)

        min_len = spec.min_length if spec and spec.min_length else 5
        max_len = spec.max_length if spec and spec.max_length else 20
        length = random.randint(min_len, max_len)

        return "".join(random.choices(string.ascii_letters + string.digits, k=length))

    def _generate_integer(self, spec: FieldSpec | None = None) -> int:
        """Generate a random integer."""
        if spec and spec.choices:
            return random.choice(spec.choices)

        min_val = int(spec.min_value) if spec and spec.min_value is not None else 0
        max_val = int(spec.max_value) if spec and spec.max_value is not None else 1000

        return random.randint(min_val, max_val)

    def _generate_float(self, spec: FieldSpec | None = None) -> float:
        """Generate a random float."""
        min_val = spec.min_value if spec and spec.min_value is not None else 0.0
        max_val = spec.max_value if spec and spec.max_value is not None else 100.0

        return round(random.uniform(min_val, max_val), 2)

    def _generate_boolean(self, spec: FieldSpec | None = None) -> bool:
        """Generate a random boolean."""
        return random.choice([True, False])

    def _generate_date(self, spec: FieldSpec | None = None) -> str:
        """Generate a random date."""
        start = datetime.now() - timedelta(days=365)
        end = datetime.now() + timedelta(days=365)
        delta = end - start
        random_days = random.randint(0, delta.days)
        date = start + timedelta(days=random_days)
        return date.strftime("%Y-%m-%d")

    def _generate_datetime(self, spec: FieldSpec | None = None) -> str:
        """Generate a random datetime."""
        start = datetime.now() - timedelta(days=365)
        end = datetime.now() + timedelta(days=365)
        delta = end - start
        random_seconds = random.randint(0, int(delta.total_seconds()))
        dt = start + timedelta(seconds=random_seconds)
        return dt.isoformat()

    def _generate_email(self, spec: FieldSpec | None = None) -> str:
        """Generate a random email."""
        first = random.choice(self._first_names).lower()
        last = random.choice(self._last_names).lower()
        domain = random.choice(self._domains)
        return f"{first}.{last}@{domain}"

    def _generate_phone(self, spec: FieldSpec | None = None) -> str:
        """Generate a random phone number."""
        area_code = random.randint(200, 999)
        exchange = random.randint(200, 999)
        subscriber = random.randint(1000, 9999)
        return f"({area_code}) {exchange}-{subscriber}"

    def _generate_url(self, spec: FieldSpec | None = None) -> str:
        """Generate a random URL."""
        domain = random.choice(self._domains)
        path = self._generate_string(None)[:10]
        return f"https://{domain}/{path}"

    def _generate_uuid(self, spec: FieldSpec | None = None) -> str:
        """Generate a UUID."""
        return str(uuid4())

    def _generate_name(self, spec: FieldSpec | None = None) -> str:
        """Generate a random full name."""
        first = random.choice(self._first_names)
        last = random.choice(self._last_names)
        return f"{first} {last}"

    def _generate_address(self, spec: FieldSpec | None = None) -> dict[str, str]:
        """Generate a random address."""
        return {
            "street": f"{random.randint(100, 9999)} {random.choice(self._streets)}",
            "city": random.choice(self._cities),
            "state": random.choice(self._states),
            "zip": f"{random.randint(10000, 99999)}",
        }

    def _generate_company(self, spec: FieldSpec | None = None) -> str:
        """Generate a random company name."""
        return random.choice(self._companies)

    def _generate_credit_card(self, spec: FieldSpec | None = None) -> dict[str, str]:
        """Generate a test credit card (not real)."""
        # Use test card numbers
        prefixes = ["4111111111111111", "5500000000000004", "340000000000009"]
        number = random.choice(prefixes)

        exp_month = random.randint(1, 12)
        exp_year = datetime.now().year + random.randint(1, 5)

        return {
            "number": number,
            "expiry": f"{exp_month:02d}/{exp_year % 100:02d}",
            "cvv": f"{random.randint(100, 999)}",
            "name": self._generate_name(),
        }

    def _generate_json(self, spec: FieldSpec | None = None) -> dict[str, Any]:
        """Generate a JSON object."""
        if spec and spec.nested_fields:
            return {
                field.name: self.generate(field.data_type, field) for field in spec.nested_fields
            }

        # Default JSON structure
        return {
            "id": self._generate_uuid(),
            "name": self._generate_string(),
            "value": self._generate_integer(),
        }

    def _generate_array(self, spec: FieldSpec | None = None) -> list[Any]:
        """Generate an array."""
        min_len = spec.min_length if spec and spec.min_length else 1
        max_len = spec.max_length if spec and spec.max_length else 5
        length = random.randint(min_len, max_len)

        item_type = spec.array_item_type if spec else DataType.STRING

        return [self.generate(item_type) for _ in range(length)]


class TestDataGenerator:
    """
    Generates test data from profiles and specifications.

    Features:
    - Profile-based data generation
    - Valid and invalid data variants
    - Boundary value generation
    - Relationship handling
    """

    def __init__(self, seed: int | None = None) -> None:
        self._factory = DataFactory(seed)
        self._profiles: dict[str, DataProfile] = {}

    def register_profile(self, profile: DataProfile) -> None:
        """Register a data profile."""
        self._profiles[profile.name] = profile

    def generate_valid(
        self,
        profile_name: str,
        count: int = 1,
    ) -> list[GeneratedRecord]:
        """Generate valid data records."""
        profile = self._profiles.get(profile_name)
        if not profile:
            raise ValueError(f"Unknown profile: {profile_name}")

        records = []
        for _ in range(count):
            data = self._generate_record_data(profile, valid=True)
            records.append(
                GeneratedRecord(
                    profile_name=profile_name,
                    data=data,
                    is_valid=True,
                )
            )

        return records

    def generate_invalid(
        self,
        profile_name: str,
        count: int = 1,
    ) -> list[GeneratedRecord]:
        """Generate invalid data records."""
        profile = self._profiles.get(profile_name)
        if not profile:
            raise ValueError(f"Unknown profile: {profile_name}")

        records = []
        for _ in range(count):
            data, errors = self._generate_invalid_record_data(profile)
            records.append(
                GeneratedRecord(
                    profile_name=profile_name,
                    data=data,
                    is_valid=False,
                    validation_errors=errors,
                )
            )

        return records

    def generate_boundary(
        self,
        profile_name: str,
    ) -> list[GeneratedRecord]:
        """Generate boundary value records."""
        profile = self._profiles.get(profile_name)
        if not profile:
            raise ValueError(f"Unknown profile: {profile_name}")

        records = []

        # Generate min boundary values
        min_data = self._generate_boundary_data(profile, boundary="min")
        records.append(
            GeneratedRecord(
                profile_name=profile_name,
                data=min_data,
                is_valid=True,
            )
        )

        # Generate max boundary values
        max_data = self._generate_boundary_data(profile, boundary="max")
        records.append(
            GeneratedRecord(
                profile_name=profile_name,
                data=max_data,
                is_valid=True,
            )
        )

        return records

    def generate_from_spec(self, spec: dict[str, Any]) -> dict[str, Any]:
        """Generate data from a specification dict."""
        data = {}

        for field_name, field_spec in spec.items():
            if isinstance(field_spec, str):
                # Simple type
                data_type = DataType(field_spec)
                data[field_name] = self._factory.generate(data_type)
            elif isinstance(field_spec, dict):
                # Complex field spec
                data_type = DataType(field_spec.get("type", "string"))
                fs = FieldSpec(
                    name=field_name,
                    data_type=data_type,
                    min_length=field_spec.get("min_length"),
                    max_length=field_spec.get("max_length"),
                    min_value=field_spec.get("min_value"),
                    max_value=field_spec.get("max_value"),
                    choices=field_spec.get("choices"),
                )
                data[field_name] = self._factory.generate(data_type, fs)

        return data

    def _generate_record_data(
        self,
        profile: DataProfile,
        valid: bool = True,
    ) -> dict[str, Any]:
        """Generate record data from profile."""
        data = {}

        for field in profile.fields:
            if not field.required and random.random() < 0.2:
                continue  # Skip some optional fields

            if field.nullable and random.random() < 0.1:
                data[field.name] = None
            else:
                data[field.name] = self._factory.generate(field.data_type, field)

        return data

    def _generate_invalid_record_data(
        self,
        profile: DataProfile,
    ) -> tuple[dict[str, Any], list[str]]:
        """Generate invalid record data."""
        data = {}
        errors = []

        # Start with valid data
        data = self._generate_record_data(profile, valid=True)

        # Introduce errors
        invalidation_strategies = [
            self._make_field_missing,
            self._make_field_wrong_type,
            self._make_field_too_long,
            self._make_field_too_short,
            self._make_field_out_of_range,
            self._make_field_invalid_format,
        ]

        # Apply 1-3 invalidations
        num_invalidations = random.randint(1, min(3, len(profile.fields)))

        for _ in range(num_invalidations):
            field = random.choice(profile.fields)
            strategy = random.choice(invalidation_strategies)
            error = strategy(data, field)
            if error:
                errors.append(error)

        return data, errors

    def _make_field_missing(
        self,
        data: dict[str, Any],
        field: FieldSpec,
    ) -> str | None:
        """Remove a required field."""
        if field.required and field.name in data:
            del data[field.name]
            return f"Missing required field: {field.name}"
        return None

    def _make_field_wrong_type(
        self,
        data: dict[str, Any],
        field: FieldSpec,
    ) -> str | None:
        """Set field to wrong type."""
        if field.name in data:
            wrong_type_value = {
                DataType.STRING: 12345,
                DataType.INTEGER: "not a number",
                DataType.FLOAT: "not a float",
                DataType.BOOLEAN: "yes",
                DataType.EMAIL: 12345,
                DataType.DATE: "not a date",
            }.get(field.data_type, "invalid")

            data[field.name] = wrong_type_value
            return f"Wrong type for field: {field.name}"
        return None

    def _make_field_too_long(
        self,
        data: dict[str, Any],
        field: FieldSpec,
    ) -> str | None:
        """Make string field too long."""
        if field.max_length and field.data_type == DataType.STRING:
            data[field.name] = "x" * (field.max_length + 10)
            return f"Field too long: {field.name}"
        return None

    def _make_field_too_short(
        self,
        data: dict[str, Any],
        field: FieldSpec,
    ) -> str | None:
        """Make string field too short."""
        if field.min_length and field.min_length > 1 and field.data_type == DataType.STRING:
            data[field.name] = "x"
            return f"Field too short: {field.name}"
        return None

    def _make_field_out_of_range(
        self,
        data: dict[str, Any],
        field: FieldSpec,
    ) -> str | None:
        """Make numeric field out of range."""
        if field.data_type in (DataType.INTEGER, DataType.FLOAT):
            if field.max_value is not None:
                data[field.name] = field.max_value + 1000
                return f"Field out of range: {field.name}"
            elif field.min_value is not None:
                data[field.name] = field.min_value - 1000
                return f"Field out of range: {field.name}"
        return None

    def _make_field_invalid_format(
        self,
        data: dict[str, Any],
        field: FieldSpec,
    ) -> str | None:
        """Make field have invalid format."""
        invalid_values = {
            DataType.EMAIL: "not-an-email",
            DataType.URL: "not a url",
            DataType.PHONE: "abc",
            DataType.DATE: "2023-99-99",
            DataType.UUID: "not-a-uuid",
        }

        if field.data_type in invalid_values:
            data[field.name] = invalid_values[field.data_type]
            return f"Invalid format for field: {field.name}"
        return None

    def _generate_boundary_data(
        self,
        profile: DataProfile,
        boundary: str,
    ) -> dict[str, Any]:
        """Generate boundary value data."""
        data = {}

        for field in profile.fields:
            if field.data_type == DataType.STRING:
                if boundary == "min" and field.min_length:
                    data[field.name] = "x" * field.min_length
                elif boundary == "max" and field.max_length:
                    data[field.name] = "x" * field.max_length
                else:
                    data[field.name] = self._factory.generate(field.data_type, field)

            elif field.data_type in (DataType.INTEGER, DataType.FLOAT):
                if boundary == "min" and field.min_value is not None:
                    data[field.name] = field.min_value
                elif boundary == "max" and field.max_value is not None:
                    data[field.name] = field.max_value
                else:
                    data[field.name] = self._factory.generate(field.data_type, field)

            else:
                data[field.name] = self._factory.generate(field.data_type, field)

        return data


# Pre-defined common profiles
USER_PROFILE = DataProfile(
    name="user",
    description="Standard user profile",
    fields=[
        FieldSpec("id", DataType.UUID),
        FieldSpec("email", DataType.EMAIL),
        FieldSpec("name", DataType.NAME),
        FieldSpec("password", DataType.STRING, min_length=8, max_length=64),
        FieldSpec("phone", DataType.PHONE, required=False),
        FieldSpec("created_at", DataType.DATETIME),
    ],
)

PRODUCT_PROFILE = DataProfile(
    name="product",
    description="E-commerce product",
    fields=[
        FieldSpec("id", DataType.UUID),
        FieldSpec("name", DataType.STRING, min_length=1, max_length=200),
        FieldSpec("description", DataType.STRING, max_length=5000),
        FieldSpec("price", DataType.FLOAT, min_value=0.01, max_value=999999.99),
        FieldSpec("quantity", DataType.INTEGER, min_value=0),
        FieldSpec("category", DataType.STRING),
        FieldSpec("sku", DataType.STRING, min_length=5, max_length=50),
    ],
)

ORDER_PROFILE = DataProfile(
    name="order",
    description="E-commerce order",
    fields=[
        FieldSpec("id", DataType.UUID),
        FieldSpec("user_id", DataType.UUID),
        FieldSpec("items", DataType.ARRAY, array_item_type=DataType.JSON),
        FieldSpec("total", DataType.FLOAT, min_value=0),
        FieldSpec(
            "status", DataType.STRING, choices=["pending", "processing", "shipped", "delivered"]
        ),
        FieldSpec("created_at", DataType.DATETIME),
        FieldSpec("shipping_address", DataType.ADDRESS),
    ],
)


def get_test_data_generator() -> TestDataGenerator:
    """Get a pre-configured test data generator with common profiles."""
    generator = TestDataGenerator()
    generator.register_profile(USER_PROFILE)
    generator.register_profile(PRODUCT_PROFILE)
    generator.register_profile(ORDER_PROFILE)
    return generator
