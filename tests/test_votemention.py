import unittest
from fractions import Fraction as F

from votemention.core import (
    aggregate_bound,
    binom_pmf,
    bound,
    bound_deficit,
    compositions,
    detected_mention_rate,
    dist_stats,
    frechet_b_range,
    gap,
    gap_slack,
    mean_pair_bound,
    mention_rate,
    missing_as_mention,
    replay_bound_distribution,
    true_required_share,
    unmentioned_required_share,
)


class TestBound(unittest.TestCase):
    def test_example(self):
        a, b, c, d = F(1, 5), F(3, 10), F(1, 20), F(9, 20)
        self.assertEqual(bound(a, b, c, d), F(1, 2))
        self.assertEqual(true_required_share(a, b, c, d), F(3, 5))
        self.assertEqual(bound_deficit(a, b, c, d), F(1, 10))

    def test_bound_never_exceeds_true_census(self):
        for a, b, c, d in compositions(12):
            if a + b == 0:
                continue
            self.assertLessEqual(bound(a, b, c, d), true_required_share(a, b, c, d))
            self.assertEqual(
                true_required_share(a, b, c, d) - bound(a, b, c, d),
                bound_deficit(a, b, c, d),
            )

    def test_monotonicity_equality(self):
        # c = 0 (không defier) thì bound = true share exact
        for a, b, c, d in compositions(10):
            if c == 0 and a + b > 0:
                self.assertEqual(bound(a, b, c, d), true_required_share(a, b, c, d))

    def test_bound_negative_despite_required(self):
        # b > 0 nhưng c > b: bound âm trong khi true share dương
        a, b, c, d = F(1, 10), F(1, 10), F(3, 10), F(1, 2)
        self.assertLess(bound(a, b, c, d), 0)
        self.assertEqual(true_required_share(a, b, c, d), F(1, 2))

    def test_undefined_when_no_switchers(self):
        self.assertIsNone(bound(F(0), F(0), F(1, 2), F(1, 2)))
        self.assertIsNone(true_required_share(F(0), F(0), F(1, 2), F(1, 2)))

    def test_invalid_types(self):
        with self.assertRaises(ValueError):
            bound(F(1, 2), F(1, 2), F(1, 2), F(0))


class TestFrechet(unittest.TestCase):
    def test_range_contains_all_consistent_b(self):
        for a, b, c, d in compositions(10):
            p1, p0 = a + b, a + c
            lo, hi = frechet_b_range(p1, p0)
            self.assertLessEqual(lo, b)
            self.assertLessEqual(b, hi)

    def test_endpoints_attained(self):
        p1, p0 = F(1, 2), F(1, 4)
        lo, hi = frechet_b_range(p1, p0)
        self.assertEqual((lo, hi), (F(1, 4), F(1, 2)))
        # đầu dưới: c=0; đầu trên: a=0
        self.assertEqual(bound(F(1, 4), lo, F(0), F(1, 2)), F(1, 2))
        self.assertEqual(true_required_share(F(0), hi, F(1, 4), F(1, 4)), F(1))

    def test_equal_marginals_uninformative(self):
        lo, hi = frechet_b_range(F(2, 5), F(2, 5))
        self.assertEqual((lo, hi), (F(0), F(2, 5)))


class TestGap(unittest.TestCase):
    def test_gap_is_lower_bound_census(self):
        for a, b, c, d in compositions(8):
            if a + b == 0:
                continue
            for r in [F(i, 4) for i in range(5)]:
                for s in [F(i, 4) for i in range(5)]:
                    g = gap(a, b, c, d, r, s)
                    u = unmentioned_required_share(a, b, r)
                    self.assertLessEqual(g, u)
                    self.assertEqual(u - g, gap_slack(a, b, c, s))

    def test_perfect_mention_still_negative_gap(self):
        # r=1 (cần phiếu luôn nhắc), s=0: gap = -c/(a+b) <= 0
        a, b, c, d = F(1, 5), F(3, 10), F(1, 20), F(9, 20)
        self.assertEqual(gap(a, b, c, d, F(1), F(0)), F(-1, 10))
        self.assertEqual(unmentioned_required_share(a, b, F(1)), F(0))

    def test_false_mentions_shrink_gap(self):
        a, b, c, d = F(1, 5), F(3, 10), F(1, 20), F(9, 20)
        self.assertGreater(
            gap(a, b, c, d, F(1, 5), F(0)), gap(a, b, c, d, F(1, 5), F(1, 2))
        )
        self.assertEqual(mention_rate(a, b, F(1, 5), F(1, 2)), F(8, 25))


class TestReplayNoise(unittest.TestCase):
    def test_binom_pmf_sums_to_one(self):
        for n, p in [(8, F(1, 2)), (8, F(1, 4)), (5, F(1, 3))]:
            self.assertEqual(sum(binom_pmf(n, p), F(0)), F(1))

    def test_distribution_total_mass(self):
        dist, undef = replay_bound_distribution(F(1, 2), F(1, 4), 8, 8)
        self.assertEqual(sum(dist.values(), F(0)) + undef, F(1))
        self.assertEqual(undef, F(1, 256))

    def test_estimator_biased_down(self):
        # bound thật 50%, kỳ vọng ước lượng 8/8 thấp hơn hẳn (Jensen ở mẫu số)
        dist, _ = replay_bound_distribution(F(1, 2), F(1, 4), 8, 8)
        mean, var, p_pos, p_neg = dist_stats(dist)
        self.assertLess(mean, F(1, 2))
        self.assertGreater(mean, F(2, 5))
        # bound thật 0 vẫn cho kỳ vọng âm rõ
        dist0, _ = replay_bound_distribution(F(2, 5), F(2, 5), 8, 8)
        mean0, _, _, _ = dist_stats(dist0)
        self.assertLess(mean0, F(-1, 5))

    def test_more_replays_less_bias_and_variance(self):
        stats = []
        for n in [8, 16, 32]:
            dist, _ = replay_bound_distribution(F(1, 2), F(1, 4), n, n)
            stats.append(dist_stats(dist))
        self.assertLess(stats[0][0], stats[1][0])
        self.assertLess(stats[1][0], stats[2][0])
        self.assertLess(stats[2][0], F(1, 2))
        self.assertGreater(stats[0][1], stats[1][1])
        self.assertGreater(stats[1][1], stats[2][1])

    def test_allocation_asymmetry(self):
        # ngân sách 16: 6/10 thắng 8/8 ở P(bound_hat<=0 hoặc không xđ)
        def fail(n1, n0):
            dist, undef = replay_bound_distribution(F(1, 2), F(1, 4), n1, n0)
            _, _, p_pos, _ = dist_stats(dist)
            return undef + (1 - undef) * (1 - p_pos)

        self.assertLess(fail(6, 10), fail(8, 8))
        self.assertLess(fail(10, 6), fail(8, 8))
        self.assertGreater(fail(14, 2), fail(8, 8))


class TestDetection(unittest.TestCase):
    def test_detected_rate(self):
        self.assertEqual(
            detected_mention_rate(F(1, 5), F(4, 5), F(9, 10)), F(6, 25)
        )
        # bộ dò hoàn hảo giữ nguyên mu
        self.assertEqual(detected_mention_rate(F(1, 5), F(1), F(1)), F(1, 5))

    def test_missing_as_mention_inflates(self):
        self.assertEqual(missing_as_mention(F(1, 5), F(1, 4)), F(2, 5))
        self.assertGreater(missing_as_mention(F(1, 5), F(1, 10)), F(1, 5))

    def test_two_channels_same_replies(self):
        mu = F(1, 2)
        trace = detected_mention_rate(mu, F(17, 20), F(1))
        expl = detected_mention_rate(mu, F(3, 20), F(1))
        self.assertEqual(trace, F(17, 40))
        self.assertEqual(expl, F(3, 40))


class TestAggregation(unittest.TestCase):
    def test_weighting_by_p1(self):
        pairs = [(F(0), F(1, 10), F(0), F(9, 10)),
                 (F(7, 10), F(1, 10), F(1, 10), F(1, 10))]
        self.assertEqual(aggregate_bound(pairs), F(1, 9))
        self.assertEqual(mean_pair_bound(pairs), F(1, 2))

    def test_equal_p1_agrees(self):
        pairs = [(F(1, 10), F(2, 5), F(0), F(1, 2)),
                 (F(2, 5), F(1, 10), F(1, 10), F(2, 5))]
        self.assertEqual(aggregate_bound(pairs), mean_pair_bound(pairs))

    def test_aggregate_is_p1_weighted_mean_census(self):
        small = [t for t in compositions(4) if t[0] + t[1] > 0]
        for p in small:
            for q in small:
                w_p = p[0] + p[1]
                w_q = q[0] + q[1]
                weighted = (w_p * bound(*p) + w_q * bound(*q)) / (w_p + w_q)
                self.assertEqual(aggregate_bound([p, q]), weighted)


if __name__ == "__main__":
    unittest.main()
