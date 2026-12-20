"""The role checks every view relies on, the account manager's defaults, and password rules
that look at who the account belongs to."""

from types import SimpleNamespace

from django.contrib.auth.models import AnonymousUser
from django.test import SimpleTestCase, TestCase
from rest_framework import serializers

from .models import Role, User
from .permissions import IsManagerOrAbove, IsOwner, IsOwnerOrHR
from .serializers import UserCreateSerializer, UserUpdateSerializer

STRONG_PASSWORD = "Correct-Horse-9-Battery"

# Which roles each permission class lets in.
EXPECTED = {
    IsOwner: {Role.OWNER},
    IsOwnerOrHR: {Role.OWNER, Role.HR},
    IsManagerOrAbove: {Role.OWNER, Role.HR, Role.MANAGER},
}


def request_by(user):
    return SimpleNamespace(user=user)


class PermissionMatrixTests(SimpleTestCase):
    """Who gets past each permission class. Unsaved users are enough: no database needed."""

    def test_each_permission_lets_in_exactly_its_roles(self):
        for permission, allowed in EXPECTED.items():
            for role in Role:
                with self.subTest(permission=permission.__name__, role=role.value):
                    granted = permission().has_permission(request_by(User(role=role)), view=None)
                    self.assertEqual(granted, role in allowed)

    def test_anonymous_and_missing_users_are_always_refused(self):
        for permission in EXPECTED:
            with self.subTest(permission=permission.__name__):
                self.assertFalse(permission().has_permission(request_by(AnonymousUser()), view=None))
                self.assertFalse(permission().has_permission(request_by(None), view=None))

    def test_role_properties_match_the_role(self):
        self.assertTrue(User(role=Role.OWNER).is_owner)
        self.assertTrue(User(role=Role.HR).is_hr)
        self.assertTrue(User(role=Role.MANAGER).is_manager)
        employee = User(role=Role.EMPLOYEE)
        self.assertFalse(employee.is_owner or employee.is_hr or employee.is_manager)


class UserManagerTests(TestCase):
    def test_an_email_address_is_required(self):
        with self.assertRaisesMessage(ValueError, "An email address is required"):
            User.objects.create_user(email="", password=STRONG_PASSWORD)

    def test_new_accounts_are_plain_employees_without_admin_access(self):
        user = User.objects.create_user(email="new@example.com", password=STRONG_PASSWORD)
        self.assertEqual(user.role, Role.EMPLOYEE)
        self.assertFalse(user.is_staff or user.is_superuser)
        self.assertEqual(str(user), "new@example.com")

    def test_a_superuser_always_gets_admin_access(self):
        user = User.objects.create_superuser(
            email="boss@example.com", password=STRONG_PASSWORD, is_staff=False, is_superuser=False
        )
        self.assertTrue(user.is_staff and user.is_superuser)

    def test_an_account_without_a_password_cannot_log_in(self):
        user = User.objects.create_user(email="nopass@example.com")
        self.assertFalse(user.has_usable_password())


class AccountRuleTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(email="owner@example.com", password=STRONG_PASSWORD, role=Role.OWNER)
        cls.hr = User.objects.create_user(email="hr@example.com", password=STRONG_PASSWORD, role=Role.HR)

    def test_a_password_too_like_the_persons_name_or_email_is_rejected(self):
        data = {"email": "priyanka.sharma@example.com", "first_name": "Priyanka", "last_name": "Sharma",
                "role": Role.EMPLOYEE, "password": "priyanka.sharma"}
        form = UserCreateSerializer(data=data, context={"request": request_by(self.hr)})
        self.assertFalse(form.is_valid())
        self.assertIn("too similar", str(form.errors))

    def test_an_owner_may_promote_another_account_to_owner(self):
        other = User.objects.create_user(email="partner@example.com", password=STRONG_PASSWORD, role=Role.HR)
        form = UserUpdateSerializer(other, data={"role": Role.OWNER}, partial=True,
                                    context={"request": request_by(self.owner)})
        self.assertTrue(form.is_valid(), form.errors)

    def test_hr_cannot_deactivate_an_owner(self):
        form = UserUpdateSerializer(self.owner, data={"is_active": False}, partial=True,
                                    context={"request": request_by(self.hr)})
        with self.assertRaises(serializers.ValidationError):
            form.is_valid(raise_exception=True)
