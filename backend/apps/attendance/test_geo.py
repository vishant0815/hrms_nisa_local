"""Unit tests for the haversine distance used to check how far a clock-in is from the shop."""
from decimal import Decimal
from math import pi

from django.test import SimpleTestCase

from .geo import EARTH_RADIUS_M, distance_m
from .tests_base import FAR, NEAR, SHOP

ONE_DEGREE_M = 2 * pi * EARTH_RADIUS_M / 360  # about 111,195 m


class DistanceTests(SimpleTestCase):
    def test_the_same_point_is_zero_metres_away(self):
        self.assertEqual(distance_m(51.5, -0.12, 51.5, -0.12), 0)

    def test_one_degree_of_latitude(self):
        self.assertAlmostEqual(distance_m(0, 0, 1, 0), ONE_DEGREE_M, delta=0.01)
        self.assertAlmostEqual(distance_m(51, -0.12, 52, -0.12), ONE_DEGREE_M, delta=0.01)

    def test_a_degree_of_longitude_shrinks_away_from_the_equator(self):
        self.assertAlmostEqual(distance_m(0, 0, 0, 1), ONE_DEGREE_M, delta=0.01)
        self.assertAlmostEqual(distance_m(60, 0, 60, 1), ONE_DEGREE_M / 2, delta=1)

    def test_half_way_round_the_world(self):
        self.assertAlmostEqual(distance_m(0, 0, 0, 180), pi * EARTH_RADIUS_M, delta=0.01)
        self.assertAlmostEqual(distance_m(90, 0, -90, 0), pi * EARTH_RADIUS_M, delta=0.01)

    def test_it_does_not_matter_which_point_comes_first(self):
        there = distance_m(51.5074, -0.1278, 48.8566, 2.3522)
        back = distance_m(48.8566, 2.3522, 51.5074, -0.1278)
        self.assertAlmostEqual(there, back, places=6)

    def test_a_known_distance_london_to_paris(self):
        self.assertAlmostEqual(distance_m(51.5074, -0.1278, 48.8566, 2.3522), 343_556, delta=100)

    def test_decimal_and_text_coordinates_give_the_same_answer_as_floats(self):
        # Shop and clock-in locations are stored in DecimalFields.
        as_floats = distance_m(51.5074, -0.1278, 48.8566, 2.3522)
        as_decimals = distance_m(Decimal("51.5074"), Decimal("-0.1278"), Decimal("48.8566"), Decimal("2.3522"))
        as_text = distance_m("51.5074", "-0.1278", "48.8566", "2.3522")
        self.assertAlmostEqual(as_decimals, as_floats, places=6)
        self.assertAlmostEqual(as_text, as_floats, places=6)

    def test_the_attendance_fixtures_are_the_distances_they_claim(self):
        self.assertAlmostEqual(distance_m(*NEAR, *SHOP), 50, delta=1)
        self.assertAlmostEqual(distance_m(*FAR, *SHOP), 500, delta=1)
