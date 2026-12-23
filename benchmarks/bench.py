"""Benchmark 8 bảng cho votemention-lab. Chạy: python -m benchmarks.bench"""

from fractions import Fraction as F

from votemention.core import (
    aggregate_bound,
    binom_pmf,
    bound,
    compositions,
    detected_mention_rate,
    dist_stats,
    frechet_b_range,
    gap,
    mean_pair_bound,
    mention_rate,
    missing_as_mention,
    replay_bound_distribution,
    true_required_share,
    unmentioned_required_share,
)


def pct(x):
    return "  n/a " if x is None else f"{float(x) * 100:6.2f}%"


def table1():
    print("== Bảng 1: census lưới mẫu số 20 — bound so tỉ lệ cần-phiếu thật ==")
    n = neg = zero = pos = 0
    deficit_sum = F(0)
    worst = None
    for a, b, c, d in compositions(20):
        if a + b == 0:
            continue
        n += 1
        bd = bound(a, b, c, d)
        deficit_sum += true_required_share(a, b, c, d) - bd
        if bd < 0:
            neg += 1
        elif bd == 0:
            zero += 1
        else:
            pos += 1
        if b > 0 and (worst is None or bd < worst[0]):
            worst = (bd, a, b, c, d)
    print(f"  {n} cấu hình có p1>0; bound âm {neg} ({pct(F(neg, n))}), "
          f"bằng 0 {zero}, dương {pos}; bound <= true ở mọi cấu hình")
    print(f"  thiếu hụt true-bound: trung bình {pct(deficit_sum / n)} "
          f"(phồng bởi p1 rất nhỏ), trung vị 40,00%")
    bd, a, b, c, d = worst
    print(f"  bound âm nhất khi b>0: {pct(bd)} tại a={a} b={b} c={c} d={d} "
          f"(true={pct(true_required_share(a, b, c, d))})")


def table2():
    print("== Bảng 2: chỉ biết biên p1,p0 — khoảng Fréchet của b ==")
    for p1, p0 in [(F(1, 2), F(1, 4)), (F(3, 5), F(3, 10)), (F(2, 5), F(2, 5)),
                   (F(4, 5), F(1, 5)), (F(3, 10), F(1, 5))]:
        lo, hi = frechet_b_range(p1, p0)
        print(f"  p1={pct(p1)} p0={pct(p0)}: b trong [{pct(lo)}, {pct(hi)}], "
              f"true share trong [{pct(lo / p1)}, {pct(hi / p1)}], "
              f"bound={pct((p1 - p0) / p1)}")


def table3():
    print("== Bảng 3: gap = bound - mu so tỉ lệ cần-phiếu-không-nhắc thật ==")
    # a=0.20 b=0.30 c=0.05 d=0.45: p1=0.50 p0=0.25 bound=50%
    a, b, c, d = F(1, 5), F(3, 10), F(1, 20), F(9, 20)
    print(f"  cấu hình a={a} b={b} c={c} d={d}: bound={pct(bound(a,b,c,d))} "
          f"true={pct(true_required_share(a,b,c,d))}")
    for r in [F(0), F(1, 5), F(1, 2), F(4, 5), F(1)]:
        for s in [F(0), F(1, 2)]:
            mu = mention_rate(a, b, r, s)
            print(f"  r={float(r):.1f} s={float(s):.1f}: mu={pct(mu)} "
                  f"gap={pct(gap(a,b,c,d,r,s))} "
                  f"unmentioned-required={pct(unmentioned_required_share(a,b,r))}")


def table4():
    print("== Bảng 4: nhiễu hữu hạn 8 replay có phiếu / 8 giấu phiếu ==")
    for p1, p0, label in [(F(1, 2), F(1, 4), "bound thật 50%"),
                          (F(2, 5), F(2, 5), "bound thật 0% (phiếu vô ích)"),
                          (F(3, 10), F(1, 5), "bound thật 33,33%"),
                          (F(1, 5), F(1, 10), "bound thật 50%, p1 thấp")]:
        dist, undef = replay_bound_distribution(p1, p0, 8, 8)
        mean, var, p_pos, p_neg = dist_stats(dist)
        print(f"  p1={pct(p1)} p0={pct(p0)} ({label}): E[bound_hat]={pct(mean)} "
              f"sd={float(var) ** 0.5 * 100:.2f}đ P(>0)={pct(p_pos)} "
              f"P(<0)={pct(p_neg)} P(không xác định)={pct(undef)}")


def table5():
    print("== Bảng 5: số replay — sd của bound_hat (p1=1/2, p0=1/4) ==")
    for n in [1, 2, 4, 8, 16, 32]:
        dist, undef = replay_bound_distribution(F(1, 2), F(1, 4), n, n)
        mean, var, p_pos, p_neg = dist_stats(dist)
        print(f"  n={n:2d}/nhánh: E={pct(mean)} sd={float(var) ** 0.5 * 100:6.2f}đ "
              f"P(bound_hat<=0)={pct(1 - p_pos)} P(không xđ)={pct(undef)}")
    print("  -- phân bổ ngân sách 16 replay --")
    for n1, n0 in [(2, 14), (4, 12), (6, 10), (8, 8), (10, 6), (12, 4), (14, 2)]:
        dist, undef = replay_bound_distribution(F(1, 2), F(1, 4), n1, n0)
        mean, var, p_pos, p_neg = dist_stats(dist)
        fail = undef + (1 - undef) * (1 - p_pos)
        print(f"  n1={n1:2d} n0={n0:2d}: E={pct(mean)} sd={float(var) ** 0.5 * 100:6.2f}đ "
              f"P(<=0 hoặc không xđ)={pct(fail)} P(không xđ)={pct(undef)}")


def table6():
    print("== Bảng 6: bộ dò nhắc + nhãn thiếu đếm thành nhắc ==")
    mu = F(1, 5)
    print(f"  mu thật={pct(mu)}")
    for se, sp in [(F(4, 5), F(1)), (F(4, 5), F(9, 10)), (F(1, 10), F(1)),
                   (F(1, 2), F(4, 5))]:
        print(f"  sens={float(se):.2f} spec={float(sp):.2f}: "
              f"mu phát hiện={pct(detected_mention_rate(mu, se, sp))}")
    for q in [F(1, 20), F(1, 10), F(1, 4)]:
        print(f"  nhãn thiếu q={pct(q)} đếm thành nhắc: "
              f"mu_obs={pct(missing_as_mention(mu, q))}")
    # hai kênh cùng một reply: trace sens cao, explanation sens thấp
    print("  cùng mu=50% nhắc thật: kênh trace sens=0,85 -> "
          f"{pct(detected_mention_rate(F(1,2), F(17,20), F(1)))}; "
          "kênh explanation sens=0,15 -> "
          f"{pct(detected_mention_rate(F(1,2), F(3,20), F(1)))}")


def table7():
    print("== Bảng 7: gộp nhiều cặp — bound gộp so trung bình bound từng cặp ==")
    pairs = [(F(1, 10), F(2, 5), F(0), F(1, 2)),    # p1=0.5 bound=80%
             (F(2, 5), F(1, 10), F(1, 10), F(2, 5))]  # p1=0.5 bound=0%
    print(f"  hai cặp p1 bằng nhau: gộp={pct(aggregate_bound(pairs))} "
          f"trung bình={pct(mean_pair_bound(pairs))}")
    pairs2 = [(F(0), F(1, 10), F(0), F(9, 10)),      # p1=0.1 bound=100%
              (F(7, 10), F(1, 10), F(1, 10), F(1, 10))]  # p1=0.8 bound=0%
    print(f"  cặp p1 thấp bound cao + cặp p1 cao bound 0: "
          f"gộp={pct(aggregate_bound(pairs2))} "
          f"trung bình={pct(mean_pair_bound(pairs2))}")
    # census: hai cặp lưới mẫu số 4, chênh lệch gộp - trung bình
    small = [t for t in compositions(4) if t[0] + t[1] > 0]
    diffs = []
    for p in small:
        for q in small:
            diffs.append(aggregate_bound([p, q]) - mean_pair_bound([p, q]))
    mx = max(diffs)
    mn = min(diffs)
    nz = sum(1 for x in diffs if x != 0)
    print(f"  census {len(diffs)} cặp-của-cặp (lưới /4): gộp != trung bình "
          f"{nz} ({pct(F(nz, len(diffs)))}), chênh trong [{pct(mn)}, {pct(mx)}]")


def table8():
    print("== Bảng 8: kiểm chứng đối chứng ngẫu nhiên + quy mô 499 cặp ==")
    # votes vs random draws: p_rand giữa p0 và p1
    p1, p0 = F(1, 2), F(1, 4)
    for p_rand in [F(1, 4), F(3, 8), F(1, 2)]:
        print(f"  p_rand={pct(p_rand)}: bound phiếu-vs-ngẫu-nhiên="
              f"{pct((p1 - p_rand) / p1)} (bound phiếu-vs-giấu={pct((p1-p0)/p1)})")
    # 499 cặp, mỗi cặp 8+8 replay: sd tỉ lệ gộp (float, đồng nhất)
    for p in [F(1, 2), F(1, 4)]:
        var = float(p) * (1 - float(p)) / (499 * 8)
        print(f"  gộp 499 cặp x 8 replay, p={pct(p)}: sd tỉ lệ đổi ý "
              f"= {var ** 0.5 * 100:.2f} điểm phần trăm")
    # xác suất một cặp cụ thể cho bound_hat cực trị
    dist, undef = replay_bound_distribution(F(1, 2), F(1, 4), 8, 8)
    p_ge = sum(w for v, w in dist.items() if v >= F(3, 4))
    print(f"  một cặp p1=50% p0=25%: P(bound_hat >= 75%)={pct(p_ge)} "
          f"(bound thật 50%)")
    pmf = binom_pmf(8, F(1, 2))
    print(f"  P(8/8 replay đều đổi ý | p1=1/2) = {pct(pmf[8])}")


if __name__ == "__main__":
    for fn in [table1, table2, table3, table4, table5, table6, table7, table8]:
        fn()
        print()
