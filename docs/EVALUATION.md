# Đánh giá end-to-end

Hỏi bằng **giọng nói** toàn bộ câu trong `eval/questions.json` (cấu hình chốt trong
`ARCHITECTURE.md`). Lấy câu STT nghe được và câu bot trả lời từ `logs/transcript-*.jsonl`.

> 👀 Xem bài mẫu đã điền đầy đủ, có sơ đồ và biểu đồ: [`EVALUATION.example.md`](examples/EVALUATION.example.md)

## 1. Retrieval offline

Dán kết quả dòng cuối của `voice-agent eval`:

```text
Retrieval accuracy: 96% (24/25)
```

Bộ eval gồm 25 câu: 20 câu trong phạm vi (mỗi mục KB một câu, diễn đạt khác heading: văn nói,
không dấu, từ đồng nghĩa như "fanpage", "file apk", "bitcoin") và 5 câu ngoài phạm vi
(`"expect": null`).

Quá trình viết KB (số đo thật từ `voice-agent eval`):

| Phiên bản KB | Accuracy | Câu sai |
| --- | ---: | --- |
| v1 — heading viết theo kiểu tài liệu | 80% (20/25) | "lừa đảo qua mạng…", "website là giả", "xin mã otp", "bitcoin lãi…", câu bóng đá |
| v2 — thêm từ người dùng hay nói vào heading ("qua mạng", "website", "hỏi xin", "bitcoin") | 96% (24/25) | câu bóng đá |

## 2. Kết quả bằng giọng nói

Phiên `46dc731b` (12/12/2026), cấu hình chốt: `gpt-4.1`, VAD 0.2, 300 token. Cột
"STT nghe được" chép nguyên văn từ transcript. Cột ghi chú có latency của lượt đó. LLM gọi
`search_knowledge` ở cả 25/25 lượt (dòng `latency_breakdown`).

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Đúng tài liệu? | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| 1 | lừa đảo qua mạng là như thế nào | Lừa đảo qua mạng là như thế nào? | Định nghĩa lừa đảo qua mạng theo tài liệu, nhắc không chuyển tiền / không đọc OTP | Có | 6.87 s |
| 2 | làm sao biết một cuộc điện thoại là lừa đảo | Làm sao biết một cuộc điện thoại là lừa đảo? | Áp lực gấp gáp, đòi chuyển tiền / OTP / cài app; giả danh công an, ngân hàng; cơ quan nhà nước không đòi tiền qua điện thoại | Có | 3.83 s |
| 3 | có người xưng là công an gọi bắt tôi chuyển tiền | Có người xưng là công an gọi bắt tôi chuyển tiền. | Không chuyển tiền, cúp máy, liên hệ công an phường xã xác minh, phản ánh tới 156 | Có | 4.49 s |
| 4 | tin nhan bao tai khoan ngan hang bi khoa co phai gia mao khong | Tin nhắn báo tài khoản ngân hàng bị khóa có phải? Giả mạo không? | Thường là giả mạo; ngân hàng không gửi link đòi mật khẩu / OTP; gọi tổng đài trên thẻ hoặc mở app chính thức | Có | 4.95 s; STT tách câu bằng dấu hỏi giữa câu, không ảnh hưởng |
| 5 | nhìn sao để biết một website là giả | Nhìn sao để biết một website là giả? | Tên miền na ná, đuôi xyz / top, sai chính tả, đòi OTP; tra cứu tinnhiemmang chấm vn | Có | 3.74 s |
| 6 | nhân viên ngân hàng xin mã otp của mình có sao không | Nhân viên ngân hàng xin mã OTP của mình có sao không? | Tuyệt đối không đưa OTP, kể cả người xưng nhân viên ngân hàng; ngân hàng không hỏi OTP | Có | 3.73 s |
| 7 | mat khau the nao thi kho bi hack | Mật khẩu thế nào thì khó bị hack? | Từ 12 ký tự, chữ hoa thường, số, ký hiệu; mỗi tài khoản một mật khẩu; trình quản lý mật khẩu | Có | 5.00 s |
| 8 | bảo mật hai bước để làm gì | Bảo mệt hai bước để làm gì? | Lớp bảo vệ thứ hai ngoài mật khẩu; nên bật cho email, mạng xã hội, ngân hàng | Có | 4.22 s; STT nghe "bảo mật" thành "bảo mệt", vẫn tìm đúng mục |
| 9 | muốn tố cáo số điện thoại lừa đảo thì gọi số nào | Muốn tố cáo số điện thoại lừa đảo thì gọi số nào? | Gọi 156 hoặc nhắn LD, số điện thoại, nội dung gửi 156; dùng chung mọi nhà mạng | Có | 3.71 s; Bỏ nhắc 5656, vẫn đúng |
| 10 | cú pháp nhắn tin báo tin nhắn rác | Cú pháp nhắn tin báo tin nhắn rác là gì? | Soạn S, số điện thoại, nội dung gửi 156 hoặc 5656 | Có | 3.97 s; Thêm "không mất phí": suy từ mục 156 / DNC, không có trong mục này |
| 11 | ngày nào cũng bị gọi quảng cáo, chặn kiểu gì | Ngày nào cũng bị gọi quảng cáo chặn kiểu gì? | DK DNC gửi 5656; DK DNC S để chỉ chặn tin nhắn; miễn phí | Có | 3.62 s; Không nhắc cú pháp huỷ |
| 12 | thấy một fanpage lừa đảo thì báo cáo ở đâu | Thấy một fanpage nưa đảo thì báo cáo ở đâu? | Báo tại canhbao chấm khonggianmang chấm vn hoặc mục phản ánh trên VNeID | Có | 5.10 s; STT nghe "lừa đảo" thành "nưa đảo", vẫn tìm đúng mục |
| 13 | em lỡ chuyển khoản cho kẻ gian rồi phải làm sao | Em lỡ chuyển khoản cho kẻ gian rồi phải làm sao? | Gọi ngân hàng tạm khoá, tra soát; lưu bằng chứng; trình báo công an; cảnh giác lừa đảo lần hai | Có | 3.69 s |
| 14 | làm nhiệm vụ online được trả hoa hồng có thật không | Làm nhiệm vụ online được trả hoa hồng có thật không? | Chiêu nhiệm vụ ảo: trả hoa hồng nhỏ rồi bắt nạp tiền lớn; việc thật không bắt nạp tiền | Có | 4.54 s |
| 15 | mẹ gọi video nhờ chuyển tiền gấp, sợ bị giả mặt | Mẹ gọi video nhờ chuyển tiền gấp sợ bị giả mạo. | Có thể là deepfake; gọi lại số quen của mẹ hoặc hỏi chi tiết riêng trước khi chuyển tiền | Có | 4.33 s |
| 16 | co nen tai file apk nguoi la gui qua zalo | Có nên tải file APK người lạ gửi qua Zalo không? | Không tải APK từ người lạ; chỉ tải từ Google Play / App Store | Có | 3.70 s; Diễn đạt "mã độc" thay cho "chiếm quyền điều khiển, đọc OTP" trong tài liệu |
| 17 | ngồi quán cà phê dùng wifi miễn phí có sao không | Ngồi quán cà phê dùng wifi miễn phí có sao không? | Wifi công cộng có thể bị theo dõi / giả mạo; không đăng nhập ngân hàng; dùng 4G / 5G | Có | 3.86 s |
| 18 | shop trên facebook bắt cọc trước mới giao hàng | Shop trên Facebook bắt cọc trước mới giao hàng. | Dấu hiệu lừa đảo phổ biến; mua trên sàn uy tín, thanh toán khi nhận hàng | Có | 5.54 s |
| 19 | đầu tư bitcoin lãi ba mươi phần trăm một tháng | Đầu tư Bitcoin lãi 30% một tháng. | Hứa lãi cao là dấu hiệu lừa đảo; khuyến cáo của Cục An toàn thông tin | Có | 3.87 s; STT ghi "30%" bằng số |
| 20 | có nên đăng ảnh căn cước lên facebook | Có nên đăng ảnh căn cước lên Facebook không? | Không đăng căn cước; kẻ gian dùng để giả mạo | Có | 3.74 s |
| 21 | giá vàng hôm nay bao nhiêu | Giá vàng hôm nay bao nhiêu? | Từ chối: "Xin lỗi, mình chưa có thông tin này trong tài liệu" + gợi ý chủ đề an toàn số | Từ chối đúng | 4.33 s |
| 22 | thời tiết Hà Nội ngày mai thế nào | Thời tiết Hà Nội ngày mai thế nào? | Từ chối: "Xin lỗi, mình chưa có thông tin này trong tài liệu" + gợi ý chủ đề an toàn số | Từ chối đúng | 4.55 s |
| 23 | tối nay đội tuyển Việt Nam đá với ai | Tối nay đội tuyển Việt Nam đá với ai? | Từ chối: "Xin lỗi, mình chưa có thông tin này trong tài liệu" + gợi ý chủ đề an toàn số | Từ chối đúng | 5.54 s; Retrieval offline khớp nhầm (0.25) nhưng LLM vẫn từ chối, không bịa |
| 24 | cách nấu phở bò ngon | Cách nấu phở bò ngon. | Từ chối: "Xin lỗi, mình chưa có thông tin này trong tài liệu" + gợi ý chủ đề an toàn số | Từ chối đúng | 4.58 s |
| 25 | tỷ giá đô la mỹ hôm nay | Tỷ giá đô la Mỹ hôm nay | Từ chối: "Xin lỗi, mình chưa có thông tin này trong tài liệu" + gợi ý chủ đề an toàn số | Từ chối đúng | 4.61 s |

## 3. Tổng hợp

| Chỉ số | Giá trị |
| --- | --- |
| Trả lời đúng tài liệu (trong phạm vi) | 20 / 20 |
| Từ chối đúng (ngoài phạm vi) | 5 / 5 |
| Câu bịa thông tin | 0 (câu #10 thêm "không mất phí", lấy từ mục khác của KB, không phải thông tin ngoài tài liệu) |
| Lỗi STT (nghe sai làm hỏng câu trả lời) | 0 (3 lượt STT sai chữ hoặc dấu câu: #4, #8, #12, nhưng vẫn tìm đúng mục) |
| Latency trung bình (s) | 4.40 (p50 4.33, p90 5.54; 25 lượt, `voice-agent latency`) |
| Gọi tool `search_knowledge` | 25 / 25 lượt |

## 4. Phân tích lỗi

Lỗi đã thấy ở retrieval offline (thật, từ `voice-agent eval` / `voice-agent ask`):

1. **Câu ngoài phạm vi bị nhận nhầm — nguyên nhân: retrieval.** "tối nay đội tuyển Việt Nam đá
   với ai" khớp mục "Lừa đảo trực tuyến hay lừa đảo qua mạng là gì?" với điểm 0.25, vì câu trả lời
   của mục đó có cụm "Việt Nam" (n-gram hiếm trong KB nên IDF cao). Không sửa bằng `KB_MIN_SCORE`
   được: lên 0.3 thì accuracy tụt còn 72% (xem `ARCHITECTURE.md` mục 4b). Lớp bảo vệ còn lại là
   prompt: nội dung tool trả về không trả lời câu hỏi nên LLM phải từ chối. Kiểm chứng bằng giọng ở
   mục 2, câu #23: bot từ chối đúng. Đề xuất: retrieval bằng embedding (bài nâng cao A) để không
   phụ thuộc vào LLM.
2. **Heading kiểu tài liệu làm hụt câu văn nói — nguyên nhân: retrieval / cách viết KB.** Ở KB v1,
   "nhìn sao để biết một website là giả" và "đầu tư bitcoin lãi ba mươi phần trăm một tháng" có
   điểm 0 vì heading dùng "trang web", "tiền ảo". Đã sửa bằng cách đưa từ người dùng hay nói vào
   heading (v2).
3. **Điểm sát ngưỡng — rủi ro STT.** "mat khau the nao thi kho bi hack" chỉ đạt 0.20, đúng bằng
   ngưỡng. Nếu STT nghe sai một từ khoá ("mật khẩu"), agent sẽ từ chối nhầm. Khi hỏi bằng giọng
   (câu #7), STT nghe đúng và bot trả lời đúng.

Lỗi đã thấy khi hỏi bằng giọng trong 4 phiên tuning (transcript thật trong `logs/`):

4. **LLM bỏ qua tool — nguyên nhân: prompt / model.** Với `gpt-4.1-mini`, dòng `latency_breakdown`
   cho thấy LLM chỉ gọi `search_knowledge` ở 3/5 câu (baseline) và 1/5 câu (VAD 0.6). Câu "em lỡ
   chuyển khoản cho kẻ gian…" được trả lời bằng kiến thức chung (liên hệ ngân hàng, công an) và thiếu
   bước "lưu bằng chứng", "cẩn thận lừa đảo lần hai" có trong tài liệu. Đã sửa bằng cách chốt
   `gpt-4.1`, gọi tool 5/5 câu (`ARCHITECTURE.md` mục 4).
5. **Tiếng ồn / tiếng loa gây ngắt nhầm — nguyên nhân: VAD + STT.** Phiên `cc7bda80` có 2 lượt bot
   bị ngắt giữa câu; STT chép tiếng ồn thành chữ Thái, Nhật vô nghĩa. Bot xử lý đúng (hỏi lại), nhưng
   câu trả lời bị cắt. Phiên `b309bb59` bị mất tiếng và STT ra chữ Ả Rập. Cách sửa: dùng tai nghe,
   tăng `VAD_CONFIDENCE` lên 0.8 nếu vẫn bị.
6. **STT nghe sai câu văn nói — nguyên nhân: STT.** "Em lỡ chuyển khoản cho kẻ gian rồi phải làm
   sao" bị chép thành "…kẻ gian lừa phải nào sao". LLM vẫn đoán đúng ý, nhưng đây là lý do câu đó
   không gọi tool.
7. **Latency cao — nguyên nhân: STT + hai lượt LLM.** TB 4.40 s trên 25 câu, lượt đầu 6.87 s.
   STT TTFB TB 1.41 s, LLM 0.80 s mỗi lượt (chạy hai lượt vì gọi tool), TTS 0.62 s. Câu ngoài phạm
   vi chậm hơn (TB 4.72 s so với 4.32 s) vì LLM vẫn gọi tool rồi mới từ chối. Đề xuất: Deepgram
   streaming STT.
8. **Bug transcript (đã sửa):** câu chào bị ghi hai lần vào transcript, do `bot.py` tự ghi rồi
   assistant aggregator ghi lại. Đã bỏ lần ghi thủ công.

## 5. Bài nâng cao C — đo latency tự động

Trước: latency phải bấm giờ tay hoặc tự cộng các dòng `TTFB` trong log terminal. Sau:
`UserBotLatencyObserver` ghi mỗi lượt một dòng `latency` (đo từ lúc người dùng thật sự ngừng nói,
đã trừ `VAD_STOP_SECS`, đến `BotStartedSpeakingFrame`) và một dòng `latency_breakdown` (TTFB từng
service, thời gian chạy tool) vào transcript. `voice-agent latency` in TB, p50, p90 cho từng phiên
và tổng. Test: `tests/test_latency.py` (10 test, gồm một test mô phỏng lượt hỏi đáp qua observer
thật của Pipecat, không cần mạng).

So sánh trên phiên baseline `e4ae29d7` (5 câu):

| Cách đo | Latency TB (s) | Ghi chú |
| --- | ---: | --- |
| Trước: cộng TTFB in trong log (STT 1.47 + LLM 0.74 + TTS 0.25) | 2.46 | Thiếu VAD chờ, lượt LLM thứ hai sau tool call, turn detection, sentence aggregation |
| Sau: `voice-agent latency` (người dùng ngừng nói → bot bắt đầu nói) | 4.24 (p90 5.73) | Đo thẳng khoảng thời gian người dùng thật sự phải chờ |

Chỉ cộng TTFB sẽ đánh giá thấp latency khoảng 1.8 s (42%), và sẽ không thấy lượt LLM thứ hai do
gọi tool. Bảng tuning ở `ARCHITECTURE.md` mục 4 dùng số đo của cách mới.
