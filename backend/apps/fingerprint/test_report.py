"""Unit tests for the break report's per-person totals (apps/fingerprint/report.py).

The per-shift break figures come from breaks.summary, which has its own tests; here it is replaced
by fixed numbers so only the adding up, averaging and ranking are checked.
"""
from types import SimpleNamespace
from unittest import mock

from django.test import SimpleTestCase

from . import report

NOW = object()


def person(pk, number):
    return SimpleNamespace(pk=pk, employee_number=number)


def shift(pk, who, *, basis=None):
    return SimpleNamespace(pk=pk, employee=who, store="Store A", clock_in_at=f"in-{pk}", clock_out_at=f"out-{pk}",
                           break_basis=basis)


def figures(allowed, taken):
    paid = min(taken, allowed)
    return {"allowed": allowed, "taken": taken, "paid": paid, "unpaid": taken - paid, "unused": allowed - paid}


class BreakReportTests(SimpleTestCase):
    def build(self, shifts_and_figures):
        by_record = {id(record): numbers for record, numbers in shifts_and_figures}
        with mock.patch.object(report.breaks, "summary", side_effect=lambda record, now: by_record[id(record)]):
            return report.build([record for record, _ in shifts_and_figures], NOW)

    def test_each_shift_becomes_one_row_with_its_figures(self):
        ann = person(1, "E001")
        rows, _ = self.build([(shift(10, ann, basis="rota"), figures(30, 20))])

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["record"], 10)
        self.assertEqual(rows[0]["employee"], ann)
        self.assertEqual((rows[0]["clock_in_at"], rows[0]["clock_out_at"]), ("in-10", "out-10"))
        self.assertEqual(rows[0]["break_basis"], "rota")
        self.assertEqual((rows[0]["taken"], rows[0]["paid"], rows[0]["unused"]), (20, 20, 10))

    def test_a_shift_without_a_chosen_basis_is_shown_as_actual(self):
        rows, _ = self.build([(shift(10, person(1, "E001")), figures(30, 20))])
        self.assertEqual(rows[0]["break_basis"], "actual")

    def test_one_persons_shifts_are_added_up(self):
        ann = person(1, "E001")
        _, people = self.build([
            (shift(1, ann), figures(30, 45)),  # 15 over
            (shift(2, ann), figures(30, 0)),   # no break at all
            (shift(3, ann), figures(20, 20)),
        ])

        self.assertEqual(len(people), 1)
        totals = people[0]
        self.assertEqual(totals["employee"], ann)
        self.assertEqual(totals["shifts"], 3)
        self.assertEqual(
            (totals["taken"], totals["paid"], totals["unpaid"], totals["unused"]), (65, 50, 15, 30)
        )
        self.assertEqual((totals["over_count"], totals["no_break_count"], totals["longest"]), (1, 1, 45))
        self.assertEqual(totals["average_taken"], 21.7)  # 65 / 3, to one decimal place

    def test_a_short_shift_with_no_break_allowed_is_not_a_missed_break(self):
        _, people = self.build([(shift(1, person(1, "E001")), figures(0, 0))])
        self.assertEqual(people[0]["no_break_count"], 0)

    def test_people_are_ranked_by_unpaid_break_then_by_break_taken(self):
        ann, ben, cat = person(1, "E001"), person(2, "E002"), person(3, "E003")
        _, people = self.build([
            (shift(1, ann), figures(30, 30)),  # 0 unpaid, 30 taken
            (shift(2, ben), figures(30, 50)),  # 20 unpaid
            (shift(3, cat), figures(30, 40)),  # 10 unpaid
            (shift(4, ann), figures(30, 30)),  # ann: 0 unpaid, 60 taken
        ])
        self.assertEqual([p["employee"] for p in people], [ben, cat, ann])

    def test_a_full_tie_falls_back_to_employee_number_even_when_one_is_missing(self):
        numbered, unnumbered = person(1, "E002"), person(2, None)
        _, people = self.build([(shift(1, numbered), figures(30, 30)), (shift(2, unnumbered), figures(30, 30))])
        self.assertEqual([p["employee"] for p in people], [unnumbered, numbered])

    def test_no_records_give_an_empty_report(self):
        self.assertEqual(report.build([], NOW), ([], []))
