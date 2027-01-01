"""The store scoping rules themselves, called directly: every store-scoped API relies on them."""

from django.contrib.auth.models import AnonymousUser
from django.test import TestCase

from apps.accounts.models import Role
from apps.core.testutils import days_from_today, make_user
from apps.employees import services
from apps.employees.models import AssignmentKind, AssignmentStatus, StoreAssignment
from apps.stores.models import Store
from apps.stores.scoping import is_admin, managed_store_ids, stores_visible_to


class ScopingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.hr = make_user("hr@example.com", Role.HR)
        cls.owner = make_user("owner@example.com", Role.OWNER)
        cls.manager = make_user("mgr@example.com", Role.MANAGER)
        cls.shop_a, cls.shop_b, cls.shop_c = (Store.objects.create(name=n) for n in ("Shop A", "Shop B", "Shop C"))
        cls.shop_a.managers.add(cls.manager)
        cls.shop_b.managers.add(cls.manager)
        cls.employee = services.create_employee(
            user=make_user("emp@example.com"), home_store=cls.shop_a, start_date=days_from_today(-30), created_by=cls.hr
        )

    def visible(self, user):
        return set(stores_visible_to(user).values_list("name", flat=True))

    def cover(self, store, status, days=(1, 2)):
        return StoreAssignment.objects.create(
            employee=self.employee, store=store, kind=AssignmentKind.COVER, status=status,
            valid_from=days_from_today(days[0]), valid_to=days_from_today(days[1]), requested_by=self.hr,
        )

    def test_only_owner_and_hr_count_as_admins(self):
        self.assertTrue(is_admin(self.owner) and is_admin(self.hr))
        for user in (self.manager, self.employee.user, AnonymousUser(), None):
            with self.subTest(user=str(user)):
                self.assertFalse(is_admin(user))

    def test_a_manager_running_two_shops_manages_both(self):
        self.assertEqual(managed_store_ids(self.manager), {self.shop_a.id, self.shop_b.id})
        self.assertEqual(self.visible(self.manager), {"Shop A", "Shop B"})

    def test_nobody_else_manages_a_store(self):
        for user in (self.owner, self.hr, self.employee.user, AnonymousUser(), None):
            with self.subTest(user=str(user)):
                self.assertEqual(managed_store_ids(user), set())

    def test_admins_see_every_store(self):
        self.assertEqual(self.visible(self.owner), {"Shop A", "Shop B", "Shop C"})

    def test_cover_that_is_not_approved_does_not_show_the_store(self):
        for status in (AssignmentStatus.PENDING, AssignmentStatus.REJECTED, AssignmentStatus.CANCELLED):
            with self.subTest(status=status):
                self.cover(self.shop_c, status)
                self.assertEqual(self.visible(self.employee.user), {"Shop A"})

    def test_approved_cover_shows_the_store_alongside_the_home_store(self):
        self.cover(self.shop_c, AssignmentStatus.APPROVED)
        self.assertEqual(self.visible(self.employee.user), {"Shop A", "Shop C"})

    def test_a_store_covered_more_than_once_is_listed_once(self):
        self.cover(self.shop_c, AssignmentStatus.APPROVED, days=(1, 2))
        self.cover(self.shop_c, AssignmentStatus.APPROVED, days=(5, 6))
        self.assertEqual(list(stores_visible_to(self.employee.user).values_list("name", flat=True)).count("Shop C"), 1)

    def test_an_employee_never_sees_a_store_just_because_a_manager_runs_it(self):
        self.assertNotIn("Shop B", self.visible(self.employee.user))
