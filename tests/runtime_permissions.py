"""Authorization regression tests run inside the actual HA runtime container."""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock
from homeassistant.exceptions import Unauthorized
from homeassistant.auth.permissions.const import POLICY_READ
from custom_components.family_pickup_planner.websocket import authorize


class PermissionsTests(unittest.TestCase):
    def connection(self, admin=False, active=True, readable=True):
        permissions = Mock()
        permissions.check_entity.return_value = readable
        return SimpleNamespace(user=SimpleNamespace(
            is_admin=admin, is_active=active, permissions=permissions))

    def test_regular_user_with_holiday_access(self):
        conn = self.connection()
        authorize(conn, {"holiday_calendar": "calendar.holidays"})
        conn.user.permissions.check_entity.assert_called_once_with("calendar.holidays", POLICY_READ)

    def test_regular_user_without_holiday_config(self):
        conn = self.connection(readable=False)
        authorize(conn, {})
        conn.user.permissions.check_entity.assert_not_called()

    def test_admin_with_access(self):
        authorize(self.connection(admin=True), {"holiday_calendar": "calendar.holidays"})

    def test_denied_holiday_access(self):
        for admin in (False, True):
            with self.assertRaises(Unauthorized):
                authorize(self.connection(admin=admin, readable=False), {"holiday_calendar": "calendar.holidays"})

    def test_inactive_or_missing_user(self):
        for conn in (self.connection(active=False), SimpleNamespace(user=None)):
            with self.assertRaises(Unauthorized):
                authorize(conn, {})


if __name__ == "__main__":
    unittest.main()
