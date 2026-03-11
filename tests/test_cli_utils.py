"""Tests for CLI utility functions."""

from garmin_cli.cli.utils import flatten_dict


class TestFlattenDict:
    """Tests for flatten_dict function."""

    def test_simple_dict(self) -> None:
        """Test flattening a simple dictionary."""
        data = {"a": 1, "b": 2}
        result = flatten_dict(data)
        assert result == {"a": 1, "b": 2}

    def test_nested_dict(self) -> None:
        """Test flattening nested dictionary."""
        data = {"parent": {"child": "value"}}
        result = flatten_dict(data)
        assert result == {"parent.child": "value"}

    def test_list_of_dicts(self) -> None:
        """Test flattening list of dictionaries."""
        data = {"items": [{"name": "a"}, {"name": "b"}]}
        result = flatten_dict(data)
        assert result == {"items[0].name": "a", "items[1].name": "b"}

    def test_list_of_primitives(self) -> None:
        """Test flattening list of primitives."""
        data = {"tags": ["tag1", "tag2"]}
        result = flatten_dict(data)
        assert result == {"tags[0]": "tag1", "tags[1]": "tag2"}

    def test_none_values_skipped(self) -> None:
        """Test that None values are skipped."""
        data = {"a": 1, "b": None, "c": 3}
        result = flatten_dict(data)
        assert result == {"a": 1, "c": 3}

    def test_deeply_nested(self) -> None:
        """Test deeply nested structure."""
        data = {"level1": {"level2": {"level3": "deep"}}}
        result = flatten_dict(data)
        assert result == {"level1.level2.level3": "deep"}

    def test_empty_dict(self) -> None:
        """Test empty dictionary."""
        data: dict = {}
        result = flatten_dict(data)
        assert result == {}

    def test_complex_structure(self) -> None:
        """Test complex nested structure."""
        data = {
            "date": "2026-03-10",
            "steps": 1000,
            "user": {"name": "test", "age": 30},
            "activities": [{"id": 1, "type": "run"}, {"id": 2, "type": "bike"}],
        }
        result = flatten_dict(data)
        expected = {
            "date": "2026-03-10",
            "steps": 1000,
            "user.name": "test",
            "user.age": 30,
            "activities[0].id": 1,
            "activities[0].type": "run",
            "activities[1].id": 2,
            "activities[1].type": "bike",
        }
        assert result == expected
