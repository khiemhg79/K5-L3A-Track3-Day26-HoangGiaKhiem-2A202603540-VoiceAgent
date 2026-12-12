# Báo cáo nộp bài

## Người nộp

- Họ tên và MSSV (hoặc tên nhóm): Hoàng Gia Khiêm — 2A202603540
- Lớp (L3A / L3B): L3A
- Domain đã chọn: Trợ lý An toàn số — hỏi đáp nhận biết và phòng chống lừa đảo trực tuyến
  (nguồn: cẩm nang của Cục An toàn thông tin, hướng dẫn phản ánh qua đầu số 156 / 5656)

## Video demo

Dài 1–2 phút, có đủ: một câu trả lời đúng, một câu ngoài phạm vi bị từ chối, một lần ngắt lời bot.
Đặt quyền *Bất kỳ ai có đường liên kết đều xem được*.

Link video: https://drive.google.com/file/d/1xoE7y6PZf0T3fxOWZjLHIyXkr42Rt5kF/view?usp=sharing

## Khai báo sử dụng AI

| Công cụ | Dùng cho phần nào |
| --- | --- |
| Claude (Anthropic) | Soạn `knowledge/faq.md` từ nguồn công khai, viết `eval/questions.json`, code + test bài nâng cao C (`src/voice_agent/latency.py`, lệnh `voice-agent latency`, `tests/test_latency.py`), viết nháp `ARCHITECTURE.md` và `docs/EVALUATION.md` |
| — | Số liệu latency, transcript, kết quả hỏi bằng giọng và video demo do tôi tự đo / tự quay |
