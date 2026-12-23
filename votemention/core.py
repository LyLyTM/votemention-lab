"""Census exact cho câu hỏi: lời giải thích có nhắc phiếu đã đổi ý không?

Mô hình đồ chơi tự định nghĩa (chỉ lấy cảm hứng từ abstract
arXiv:2612.37633, không tái lập thực nghiệm của tác giả):

Mỗi cặp lập luận có một người bất đồng (dissenter) với hai kết quả
tiềm năng: Y1 = có đổi ý khi thấy phiếu hay không, Y0 = có đổi ý khi
phiếu bị giấu hay không. Dân số chia thành bốn loại tiềm năng:

- a: luôn đổi ý          (Y1=1, Y0=1)
- b: cần phiếu mới đổi ý (Y1=1, Y0=0)   <- "vote-required"
- c: bị phiếu ngăn đổi ý (Y1=0, Y0=1)   <- "defier"
- d: không bao giờ đổi ý (Y1=0, Y0=0)

với a+b+c+d = 1. Tỉ lệ đổi ý quan sát được: p1 = a+b (có phiếu),
p0 = a+c (giấu phiếu). Cận dưới kiểu bài báo là mức giảm tương đối
khi giấu phiếu: bound = (p1-p0)/p1 = (b-c)/(a+b). Tỉ lệ thật của
lần đổi ý "cần phiếu" trong số lần đổi ý có phiếu là b/(a+b).

Lời giải thích của người đã đổi ý (có phiếu) nhắc đồng cấp với xác
suất r nếu thuộc loại b, s nếu thuộc loại a. Tỉ lệ nhắc quan sát
mu = (b*r + a*s)/(a+b). Khoảng hở gap = bound - mu.

Mọi xác suất là Fraction exact trừ chỗ ghi rõ float.
"""

from fractions import Fraction
from math import comb

F = Fraction


def check_types(a, b, c, d):
    a, b, c, d = F(a), F(b), F(c), F(d)
    if min(a, b, c, d) < 0 or a + b + c + d != 1:
        raise ValueError("bốn khối lượng phải >= 0 và tổng bằng 1")
    return a, b, c, d


def marginals(a, b, c, d):
    """(p1, p0): tỉ lệ đổi ý có phiếu / giấu phiếu."""
    a, b, c, d = check_types(a, b, c, d)
    return a + b, a + c


def bound(a, b, c, d):
    """Cận (p1-p0)/p1; None khi p1 = 0 (không ai đổi ý có phiếu)."""
    p1, p0 = marginals(a, b, c, d)
    if p1 == 0:
        return None
    return (p1 - p0) / p1


def true_required_share(a, b, c, d):
    """b/(a+b): tỉ lệ lần đổi ý có phiếu thật sự cần phiếu."""
    a, b, c, d = check_types(a, b, c, d)
    if a + b == 0:
        return None
    return b / (a + b)


def bound_deficit(a, b, c, d):
    """true_required_share - bound = c/(a+b) exact."""
    a, b, c, d = check_types(a, b, c, d)
    if a + b == 0:
        return None
    return c / (a + b)


def frechet_b_range(p1, p0):
    """Khoảng b nhất quán với hai biên p1, p0 quan sát được.

    b = p1 - a, a thuộc [max(0, p1+p0-1), min(p1, p0)] nên
    b thuộc [max(0, p1-p0), min(p1, 1-p0)]. Cận bài báo dùng đầu
    dưới của khoảng này (chia cho p1).
    """
    p1, p0 = F(p1), F(p0)
    if not (0 <= p1 <= 1 and 0 <= p0 <= 1):
        raise ValueError("p1, p0 phải trong [0,1]")
    return max(F(0), p1 - p0), min(p1, 1 - p0)


def mention_rate(a, b, r, s):
    """mu = (b*r + a*s)/(a+b); r: nhắc khi cần phiếu, s: nhắc khi luôn đổi."""
    a, b, r, s = F(a), F(b), F(r), F(s)
    if a + b == 0:
        return None
    return (b * r + a * s) / (a + b)


def gap(a, b, c, d, r, s):
    """bound - mu."""
    bd = bound(a, b, c, d)
    mu = mention_rate(a, b, r, s)
    if bd is None or mu is None:
        return None
    return bd - mu


def unmentioned_required_share(a, b, r):
    """b*(1-r)/(a+b): tỉ lệ đổi ý có phiếu cần phiếu mà không nhắc."""
    a, b, r = F(a), F(b), F(r)
    if a + b == 0:
        return None
    return b * (1 - r) / (a + b)


def gap_slack(a, b, c, s):
    """unmentioned_required_share - gap = (c + a*s)/(a+b) >= 0 exact.

    Nghĩa là gap quan sát là cận dưới của cả tỉ lệ "cần phiếu mà
    không nhắc", và độ lỏng đến từ defier (c) cộng nhắc giả của
    người luôn đổi ý (a*s).
    """
    a, b, c, s = F(a), F(b), F(c), F(s)
    if a + b == 0:
        return None
    return (c + a * s) / (a + b)


def compositions(denominator):
    """Mọi (a,b,c,d) lưới mẫu số D: a+b+c+d=1, bước 1/D."""
    D = denominator
    for i in range(D + 1):
        for j in range(D + 1 - i):
            for k in range(D + 1 - i - j):
                l = D - i - j - k
                yield F(i, D), F(j, D), F(k, D), F(l, D)


def binom_pmf(n, p):
    """Phân phối Binomial(n,p) exact: list xác suất k=0..n."""
    p = F(p)
    return [F(comb(n, k)) * p ** k * (1 - p) ** (n - k) for k in range(n + 1)]


def replay_bound_distribution(p1, p0, n1=8, n0=8):
    """Phân phối exact của bound ước lượng (phat1-phat0)/phat1.

    Phát lại n1 lần có phiếu, n0 lần giấu phiếu, độc lập. Trả về
    (dict giá trị -> xác suất, xác suất không xác định phat1=0).
    """
    dist = {}
    undefined = F(0)
    pmf1 = binom_pmf(n1, p1)
    pmf0 = binom_pmf(n0, p0)
    for k1, w1 in enumerate(pmf1):
        if w1 == 0:
            continue
        for k0, w0 in enumerate(pmf0):
            w = w1 * w0
            if k1 == 0:
                undefined += w
            else:
                val = (F(k1, n1) - F(k0, n0)) / F(k1, n1)
                dist[val] = dist.get(val, F(0)) + w
    return dist, undefined


def dist_stats(dist):
    """(kỳ vọng, phương sai, P(>0), P(<0)) của phân phối rời rạc exact.

    Kỳ vọng/phương sai có điều kiện trên phần xác định (tổng trọng
    số của dist), P(>0)/P(<0) tính trên tổng trọng số đó.
    """
    total = sum(dist.values(), F(0))
    mean = sum(v * w for v, w in dist.items()) / total
    var = sum(w * (v - mean) ** 2 for v, w in dist.items()) / total
    p_pos = sum(w for v, w in dist.items() if v > 0) / total
    p_neg = sum(w for v, w in dist.items() if v < 0) / total
    return mean, var, p_pos, p_neg


def detected_mention_rate(mu, sensitivity, specificity):
    """Tỉ lệ nhắc *phát hiện được* qua bộ dò không hoàn hảo."""
    mu, se, sp = F(mu), F(sensitivity), F(specificity)
    return se * mu + (1 - sp) * (1 - mu)


def missing_as_mention(mu, missing_rate):
    """Đếm nhãn thiếu thành 'có nhắc': mu_obs = mu + (1-mu)*q."""
    mu, q = F(mu), F(missing_rate)
    return mu + (1 - mu) * q


def aggregate_bound(pairs):
    """Bound gộp trên nhiều cặp: (sum p1 - sum p0)/sum p1.

    pairs: list (a,b,c,d) từng cặp, trọng số bằng nhau theo cặp.
    """
    s1 = sum(F(a) + F(b) for a, b, c, d in pairs)
    s0 = sum(F(a) + F(c) for a, b, c, d in pairs)
    if s1 == 0:
        return None
    return (s1 - s0) / s1


def mean_pair_bound(pairs):
    """Trung bình bound từng cặp (bỏ cặp p1=0)."""
    vals = [bound(a, b, c, d) for a, b, c, d in pairs]
    vals = [v for v in vals if v is not None]
    if not vals:
        return None
    return sum(vals, F(0)) / len(vals)


def pooled_switch_estimator_var(p, n_pairs, replays):
    """Phương sai float của tỉ lệ đổi ý gộp N cặp x R replay (đồng nhất)."""
    return float(p) * (1 - float(p)) / (n_pairs * replays)
