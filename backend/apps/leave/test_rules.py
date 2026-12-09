"""More unit tests for the leave arithmetic: day formatting, settings defaults, leap years and part years."""
from datetime import date
from decimal import Decimal

from django.test import SimpleTestCase, override_settings

from .rules import default_allowance, leave_year, number


def person(start, end=None):
    return type("P", (), {"start_date": start, "end_date": end})()


class NumberTests(SimpleTestCase):
    def test_whole_days_are_written_without_point_zero(self):
        self.assertEqual(number(Decimal("3.0")), "3")
        self.assertEqual(number(28), "28")
        self.assertEqual(number("0.0"), "0")

    def test_half_days_keep_their_half(self):
        self.assertEqual(number(Decimal("2.5")), "2.5")
        self.assertEqual(number("14.50"), "14.5")
        self.assertEqual(number(Decimal("0.5")), "0.5")

    def test_round_numbers_never_turn_into_scientific_notation(self):
        self.assertEqual(number(Decimal("100.0")), "100")
        self.assertEqual(number(Decimal("20")), "20")


class LeaveYearTests(SimpleTestCase):
    @override_settings(LEAVE_YEAR_START_MONTH=4)
    def test_the_start_month_comes_from_settings_when_not_given(self):
        self.assertEqual(leave_year(date(2026, 12, 9)), (date(2026, 4, 1), date(2027, 3, 31)))
        self.assertEqual(leave_year(date(2027, 1, 15)), (date(2026, 4, 1), date(2027, 3, 31)))

    def test_a_year_starting_in_march_ends_on_the_29th_of_february_in_a_leap_year(self):
        self.assertEqual(leave_year(date(2028, 2, 29), 3), (date(2027, 3, 1), date(2028, 2, 29)))
        self.assertEqual(leave_year(date(2027, 2, 28), 3), (date(2026, 3, 1), date(2027, 2, 28)))

    def test_the_first_and_last_day_belong_to_the_same_leave_year(self):
        first, last = leave_year(date(2026, 4, 1), 4)
        self.assertEqual(leave_year(first, 4), leave_year(last, 4))


class DefaultAllowanceTests(SimpleTestCase):
    year_2026 = (date(2026, 1, 1), date(2026, 12, 31))

    @override_settings(DEFAULT_ANNUAL_LEAVE_DAYS=20)
    def test_the_full_allowance_comes_from_settings_when_not_given(self):
        self.assertEqual(default_allowance(person(date(2020, 1, 1)), *self.year_2026), Decimal("20"))

    def test_a_leap_year_is_shared_out_over_366_days(self):
        year_2028 = (date(2028, 1, 1), date(2028, 12, 31))
        self.assertEqual(default_allowance(person(date(2020, 1, 1)), *year_2028, 28), Decimal("28"))
        self.assertEqual(default_allowance(person(date(2028, 7, 1)), *year_2028, 28), Decimal("14.5"))  # 184/366 days

    def test_joining_and_leaving_in_the_same_year(self):
        self.assertEqual(
            default_allowance(person(date(2026, 3, 1), date(2026, 8, 31)), *self.year_2026, 28),
            Decimal("14.5"),  # 184/365 days = 14.1, rounded up
        )

    def test_even_one_day_of_employment_earns_half_a_day(self):
        self.assertEqual(default_allowance(person(date(2026, 12, 31)), *self.year_2026, 28), Decimal("0.5"))

    def test_an_exact_half_day_is_not_rounded_up_further(self):
        self.assertEqual(default_allowance(person(date(2020, 1, 1)), *self.year_2026, "22.5"), Decimal("22.5"))

    def test_a_leave_year_that_crosses_new_year(self):
        april_year = (date(2026, 4, 1), date(2027, 3, 31))
        self.assertEqual(
            default_allowance(person(date(2026, 10, 1)), *april_year, 28),
            Decimal("14"),  # 182/365 days = 13.96, rounded up to the next half day
        )
