"""The simulated students must give the numbers of the plan (Module 6), with 3 points of difference at most."""
import unittest

import students


class Students(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kinds, cls.protect, cls.days = students.tables()

    def near(self, got, want, what):
        self.assertLessEqual(abs(got - want), 3, f"{what}: {got:.1f}, and the plan says {want}")

    def test_mastered_on_day_14_30_60(self):
        for kind, want in students.PLAN.items():
            for day, a, b in zip((14, 30, 60), self.kinds[kind][0], want):
                with self.subTest(kind=kind, day=day):
                    self.near(a, b, f"{kind}, day {day}")

    def test_mastered_is_real(self):
        for kind in students.LEARN:
            self.assertGreaterEqual(self.kinds[kind][2], 97, kind)

    def test_protections(self):
        for rule, want in students.PROTECT.items():
            self.near(self.protect[rule], want, rule)

    def test_length_of_a_course(self):
        for course, want in students.DAYS.items():
            for a, b in zip(self.days[course], want):
                self.near(a, b, f"{course[0]} KTs, {course[1]} questions a day")


if __name__ == "__main__":
    unittest.main()
