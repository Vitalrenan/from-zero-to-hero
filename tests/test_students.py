"""The simulated students must give the numbers of the plan (Module 6), with 3 points of difference at most."""
import unittest
from concurrent.futures import ProcessPoolExecutor
from statistics import mean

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

    def test_the_proficiency_comes_true(self):
        """What the student sees is not a mark but a chance: if 41% stands there, they remember it 41 times out of 100."""
        with ProcessPoolExecutor(3) as pool:
            for kind, (tests, counts) in zip(students.PEOPLE, pool.map(students.proficiency, students.PEOPLE)):
                self.assertGreater(len(tests), 2000)
                for a, b in ((0, 1), (0, .45), (.45, .6), (.6, .75), (.75, 1)):
                    some = [x for x in tests if a <= x[0] < b]
                    if len(some) > 200:
                        got, want = (100 * mean(x[i] for x in some) for i in (1, 0))
                        self.assertLessEqual(abs(got - want), 4 if b - a == 1 else 9, f"{kind}, expected {want:.0f}% right answers, got {got:.0f}%")
                inside = 100 * mean(least <= n <= most for _, least, most, n in counts)
                self.assertTrue(72 <= inside <= 93, f"{kind}: the real number stood in {inside:.0f}% of the cases between the two that the page shows")

    def test_length_of_a_course(self):
        for course, want in students.DAYS.items():
            for a, b in zip(self.days[course], want):
                self.near(a, b, f"{course[0]} KTs, {course[1]} questions a day")


if __name__ == "__main__":
    unittest.main()
