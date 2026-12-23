# votemention-lab

Census exact cho câu hỏi: khi một mô hình ngôn ngữ đổi ý sau khi thấy
phiếu của đồng cấp, lời giải thích của nó có nhắc tới phiếu đó không
— và cận dưới suy ra từ thí nghiệm "giấu phiếu" thật sự bảo đảm được
điều gì, lỏng ở đâu, nhiễu hữu hạn phá nó thế nào?

Điểm xuất phát là abstract của Rogoza, *Do LLM Debaters Mention the
Votes That Change Their Answers?* (arXiv:2612.37633, nộp 22/12/2026):
ba bản sao mô hình phán xét 499 cặp lập luận; khi chia phiếu 2-1,
quyết định của người bất đồng được phát lại 8 lần có phiếu và 8 lần
giấu phiếu; mức giảm tương đối của tỉ lệ đổi ý khi giấu phiếu ước
lượng tỉ lệ tối thiểu "cần thông điệp phiếu", và cận này vượt tỉ lệ
lời giải thích có nhắc đồng cấp 17,7–32,1 điểm phần trăm (khẳng định
của tác giả).

Lab này **chỉ đọc abstract**, không tái lập thực nghiệm của tác giả.
Thay vào đó lab tự định nghĩa mô hình kết quả tiềm năng tường minh và
tính exact bằng `Fraction`, thư viện chuẩn thuần:

- Mỗi cặp có người bất đồng với hai kết quả tiềm năng `Y1` (đổi ý khi
  thấy phiếu) và `Y0` (đổi ý khi giấu phiếu). Dân số bốn loại:
  `a` luôn đổi ý, `b` cần phiếu mới đổi ý, `c` bị phiếu ngăn đổi ý
  (defier), `d` không bao giờ đổi ý; `a+b+c+d=1`.
- Tỉ lệ đổi ý quan sát `p1=a+b`, `p0=a+c`. Cận kiểu bài báo
  `bound=(p1-p0)/p1=(b-c)/(a+b)`; tỉ lệ thật của lần đổi ý cần phiếu
  là `b/(a+b)`.
- Lời giải thích nhắc đồng cấp với xác suất `r` (loại `b`) và `s`
  (loại `a`); tỉ lệ nhắc `mu=(b·r+a·s)/(a+b)`, khoảng hở
  `gap=bound-mu`.
- Phát lại hữu hạn: `n1` lần có phiếu, `n0` lần giấu phiếu, phân phối
  binomial exact của ước lượng bound; bộ dò nhắc có
  sensitivity/specificity; nhãn thiếu đếm thành nhắc; gộp nhiều cặp.

## Phát hiện chính (benchmark 8 bảng, chạy tức thì)

- **Bound là cận dưới thật, và độ lỏng có công thức đóng.**
  `true - bound = c/(a+b)` exact ở mọi cấu hình census lưới mẫu số
  20 (1.750 cấu hình, thiếu hụt trung vị 40 điểm phần trăm trên lưới
  đều — lưới đều phóng đại defier, chỉ để đo hình học). Bound bằng
  true khi và chỉ khi không có defier (`c=0`, giả định đơn điệu).
  Khi `c>b`, bound âm dù phiếu thật sự cần thiết: 46,00% cấu hình
  lưới có bound âm, và ngay cả khi `b>=20%` vẫn 20,94% bound âm —
  bound âm không chứng minh được phiếu vô ích.
- **Chỉ hai biên thì gần như không nhận dạng được.** Với
  `p1=50%, p0=25%`, khoảng Fréchet cho tỉ lệ cần-phiếu thật là
  [50%, 100%] — bound 50% là đầu dưới của một khoảng rộng 50 điểm.
  Với `p1=p0=40%` (bound 0), tỉ lệ thật có thể từ 0% tới 100%: phiếu
  đổi ý của mọi người theo hai chiều triệt tiêu nhau trong biên.
- **Gap cũng là cận dưới, lỏng bởi defier + nhắc giả.**
  `unmentioned-required - gap = (c + a·s)/(a+b) >= 0` exact (census
  6.875 tổ hợp). Nên gap dương thật sự chứng minh có lần đổi ý cần
  phiếu mà không nhắc; nhưng gap âm không chứng minh ngược lại:
  nhắc hoàn hảo (`r=1, s=0`) vẫn cho gap `=-c/(a+b)`. Nhắc giả của
  người luôn đổi ý (`s=0,5`) nuốt 20 điểm gap trong ví dụ chuẩn
  (`a=0,20, b=0,30, c=0,05`: bound 50%, true 60%).
- **Ước lượng bound từ 8+8 replay lệch xuống có hệ thống.** Đây là
  ước lượng tỉ số với mẫu số ngẫu nhiên: `E[bound_hat] =
  1 - p0·E[1/phat1]` nên Jensen kéo xuống. Bound thật 50%
  (`p1=1/2, p0=1/4`) cho kỳ vọng 40,94%, sd 52,18 điểm,
  `P(bound_hat<=0)=20,60%` cho một cặp đơn lẻ; bound thật 0
  (`p1=p0=40%`) cho kỳ vọng **-23,00%** — một cặp đơn lẻ gần như
  không nói được gì, sức mạnh nằm ở gộp 499 cặp (sd tỉ lệ đổi ý gộp
  chỉ 0,79 điểm). Lệch giảm chậm: 16/32 replay mỗi nhánh cho kỳ vọng
  46,03%/48,27%.
- **Chia đều 8/8 không tối ưu.** Với ngân sách 16 replay và
  `p1=1/2, p0=1/4`, phân bổ 6 có-phiếu/10 giấu-phiếu giảm
  `P(bound_hat<=0 hoặc không xác định)` từ 20,91% xuống 16,43%;
  10/6 cũng thắng 8/8 (16,90%). Nhưng dồn quá tay về nhánh có phiếu
  (14/2) tệ nhất, 28,93% — nhánh giấu phiếu đói replay làm tử số
  nhiễu. Sd nhỏ "ảo" ở 2/14 (23,25 điểm) mua bằng 25% xác suất
  không xác định bị loại khỏi thống kê.
- **Bộ dò nhắc quyết định gap đo được.** `mu` thật 20% qua bộ dò
  sensitivity 0,80/specificity 0,90 thành 24,00% (báo động giả thắng
  bỏ sót); sensitivity 0,10 thành 2,00%. Đếm nhãn thiếu thành nhắc
  (thủ tục bảo thủ của bài báo) phồng `mu` từ 20% lên 28,00% ở
  thiếu 10%, 40,00% ở thiếu 25% — đúng hướng bảo thủ cho gap.
  Cùng một reply, kênh reasoning-trace sensitivity 0,85 đo được
  42,50% trong khi kênh explanation sensitivity 0,15 đo 7,50% khi
  `mu` thật 50%: chênh lệch kênh có thể là chênh lệch bộ dò, không
  phải chênh lệch hành vi.
- **Gộp cặp là trung bình có trọng số p1, không phải trung bình
  thường.** Cặp `p1=10%` bound 100% gộp với cặp `p1=80%` bound 0%
  cho bound gộp 11,11% trong khi trung bình từng cặp là 50,00%;
  census hai cặp lưới mẫu số 4: 66,67% trường hợp hai cách khác
  nhau, chênh lệch tới +120 điểm. Báo cáo bound gộp tức là báo cáo
  về các cặp dễ đổi ý nhất.
- **Đối chứng ngẫu nhiên tách "có thông điệp" khỏi "nội dung
  phiếu".** Nếu lựa chọn trình bày như rút thăm ngẫu nhiên cho
  `p_rand` nằm giữa `p0` và `p1`, bound phiếu-vs-ngẫu-nhiên co
  tương ứng (50% → 25% khi `p_rand=37,5%`); `p_rand=p1` thì toàn bộ
  hiệu ứng là sự hiện diện của thông điệp, không phải nội dung.

## Chạy

```bash
python -m unittest discover -s tests   # 23 test
python -m benchmarks.bench             # 8 bảng số liệu
```

Thư viện chuẩn thuần, Python 3.10+. Mọi xác suất là `Fraction` exact
trừ sd tỉ lệ gộp 499 cặp ở bảng 8 (float, ghi rõ trong code).

## English summary

Exact census of the "hide the votes" lower bound for vote-caused
answer switches in LLM debate. With four potential-outcome types
(always / vote-required / defier / never), the relative-reduction
bound equals the true vote-required share minus `c/(a+b)`, so it is
exact only under monotonicity and can be negative while votes truly
matter. The bound-minus-mention gap is likewise a lower bound on
unmentioned vote-required switches, with slack `(c + a·s)/(a+b)`
from defiers and false mentions. The 8+8 replay ratio estimator is
biased downward (expectation 40.94% at a true 50% bound, -23.00% at
a true 0), an uneven 6/10 replay split beats 8/8 at fixed budget,
mention-detector sensitivity/specificity and missing-label handling
move the measured gap by tens of points, and pooling pairs weights
by switch rate rather than averaging per-pair bounds. Inspired by
the abstract of arXiv:2612.37633; the toy model is defined here and
does not reproduce the author's experiments.

## Giấy phép

MIT — xem `LICENSE`.
