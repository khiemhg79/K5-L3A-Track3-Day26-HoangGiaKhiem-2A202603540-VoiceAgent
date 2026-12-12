# Voice Agent Architecture Record

Team cập nhật tài liệu này cùng source. Ghi quyết định kiểm chứng được (số liệu, file, lệnh),
không ghi API key. `voice-agent submission-check` fail nếu còn chữ `TODO`.

> 👀 Xem bài mẫu đã điền đầy đủ, có sơ đồ và biểu đồ: [`ARCHITECTURE.example.md`](docs/examples/ARCHITECTURE.example.md)

## 1. System overview

```text
Mic ─► WebRTC ─► Silero VAD ─► STT ─► user aggregator ─► LLM ◄──► search_knowledge (knowledge/faq.md)
                                                         │
Loa ◄── WebRTC ◄──────────────── TTS ◄───────────────────┘
                                   │
            UserBotLatencyObserver ┴─► logs/transcript-<session>.jsonl
            (user / assistant / session / latency / latency_breakdown)
```

- **Transport:** SmallWebRTC của Pipecat, client tại `http://localhost:7860/client`.
- **Turn-taking:** Silero VAD (`VAD_STOP_SECS`, `VAD_CONFIDENCE`) trong user aggregator; khi
  `ALLOW_INTERRUPTIONS=false` thì dùng `AlwaysUserMuteStrategy` để bỏ qua mic lúc bot nói.
- **Transcript:** `src/voice_agent/transcript.py` ghi mỗi lượt user/assistant (kèm cờ
  `interrupted`), một dòng `session` chứa cấu hình tuning (không có key), và mỗi lượt một dòng
  `latency` + `latency_breakdown` (bài nâng cao C).

**Domain:** *Trợ lý An toàn số* — hỏi đáp về nhận biết và phòng chống lừa đảo trực tuyến.
Nội dung `knowledge/faq.md` (20 mục) viết lại từ Cẩm nang An toàn trực tuyến và Cẩm nang kỹ năng
nhận diện, phòng chống lừa đảo trực tuyến của Cục An toàn thông tin, cùng hướng dẫn phản ánh tin
nhắn rác, cuộc gọi rác, cuộc gọi lừa đảo qua đầu số 156 / 5656.

**Người dùng mục tiêu:** sinh viên, phụ huynh, người lớn tuổi muốn hỏi nhanh bằng giọng nói khi
nghi ngờ một cuộc gọi, tin nhắn, đường link hay lời mời đầu tư.

**Phạm vi trả lời:** dấu hiệu cuộc gọi / tin nhắn / website lừa đảo, mã OTP, mật khẩu, xác thực hai
lớp, cú pháp phản ánh 156 / 5656 và chặn quảng cáo DNC, nơi báo cáo lừa đảo, việc cần làm khi đã
chuyển tiền, các chiêu cụ thể (giả danh công an, cộng tác viên online, deepfake, app giả, đặt cọc
online, đầu tư tiền ảo), wifi công cộng, bảo vệ thông tin cá nhân. **Ngoài phạm vi:** tư vấn pháp
lý cho từng vụ việc, tra cứu một số điện thoại cụ thể có phải lừa đảo không, tin tức, giá cả, thời
tiết… → agent từ chối và gợi ý chủ đề khác.

## 2. Thành phần và cấu hình chốt

| Thành phần | Provider / model | Tham số chính | Lý do chọn |
| --- | --- | --- | --- |
| STT | OpenAI `gpt-4o-transcribe` | `AGENT_LANGUAGE=vi` | Nhận dạng tiếng Việt tốt, chỉ cần một API key; Deepgram streaming nhanh hơn nhưng cần thêm key |
| LLM | OpenAI `gpt-4.1` | `LLM_TEMPERATURE=0.3`, `LLM_MAX_TOKENS=300` | Đo ở mục 4: gọi `search_knowledge` 5/5 câu, trong khi `gpt-4.1-mini` chỉ gọi 1–3/5 câu và trả lời bằng kiến thức riêng; latency TB bằng nhau (4.24 s). Temperature thấp để bám tài liệu (số tổng đài, cú pháp tin nhắn phải đúng từng chữ) |
| TTS | OpenAI `gpt-realtime-2.1-mini`, giọng `marin` | `TTS_SPEED=1.0`, `TTS_INSTRUCTIONS` đọc tiếng Việt giọng ấm | TTS streaming: TTFB TB chỉ 0.25–0.43 s, không phải nút thắt (mục 4) |
| VAD / turn-taking | Silero VAD + smart-turn của Pipecat | `VAD_STOP_SECS=0.2`, `VAD_CONFIDENCE=0.7`, `ALLOW_INTERRUPTIONS=true` | Khi người dùng ngập ngừng, smart-turn tự chờ thêm (turn detection 2.3–2.5 s) nên 0.2 không cắt lời; 0.6 không đem lại lợi ích đo được (mục 4) |
| Knowledge base | `knowledge/faq.md`, 20 mục, nguồn Cục An toàn thông tin + hướng dẫn 156/5656 | `KB_TOP_K=3`, `KB_MIN_SCORE=0.2` | Sweep offline ở mục 4b: 0.2 cho 96%, 0.3 tụt còn 72% vì nhiều câu văn nói đúng chỉ đạt 0.20–0.26 |

## 3. Grounding và an toàn

- **System prompt** (`src/voice_agent/prompts.py`): bắt buộc trả lời tiếng Việt, không markdown /
  emoji / gạch đầu dòng, tối đa 3 câu ngắn; **mọi câu hỏi kiến thức phải gọi `search_knowledge`
  trước** và chỉ dùng nội dung tool trả về; chào hỏi / cảm ơn thì không cần tool; câu mơ hồ thì hỏi
  lại một câu ngắn. `AGENT_PERSONA` chỉ chỉnh giọng điệu (điềm tĩnh, nhắc không chuyển tiền / không
  đọc OTP), không chứa kiến thức.
- **Khi nào gọi tool:** LLM tự quyết qua function calling; mô tả tool yêu cầu gọi cho mọi câu hỏi
  kiến thức, với `query` viết lại ngắn gọn đủ từ khoá.
- **`found=false`:** tool trả `results: []` nên LLM không có dữ liệu để bịa; prompt buộc nói
  "Xin lỗi, mình chưa có thông tin này trong tài liệu." rồi gợi ý chủ đề khác.
- **Tránh trả lời ngoài tài liệu:** ngưỡng `KB_MIN_SCORE=0.2`; temperature 0.3; tài liệu viết số và
  cú pháp ở dạng đọc được (ví dụ "chữ LD, cách, số điện thoại…") để LLM không phải tự diễn giải. Khi
  retrieval trả nhầm mục có điểm thấp (ví dụ câu bóng đá khớp từ "Việt Nam", xem
  `docs/EVALUATION.md`), prompt vẫn yêu cầu chỉ trả lời dựa trên nội dung tool — nội dung đó không
  trả lời câu hỏi nên LLM phải từ chối.
- **Domain nhạy cảm:** agent không xác minh một số điện thoại / tài khoản cụ thể và không hứa lấy
  lại tiền; với tình huống đã mất tiền, chỉ hướng dẫn liên hệ ngân hàng và công an theo tài liệu.
- **Log:** transcript chỉ chứa văn bản STT, câu trả lời, số đo latency và cấu hình (đã bỏ key).
  Không ghi audio, không ghi API key (`cfg.tuning_snapshot()` có test kiểm tra). Khi đưa trích đoạn
  vào `docs/EVALUATION.md` phải xoá số điện thoại / số tài khoản người dùng lỡ đọc ra.

## 4. Thí nghiệm tuning

Đo latency = từ lúc ngừng nói đến lúc nghe tiếng đầu tiên của bot. Từ bài nâng cao C, số này được
ghi tự động vào transcript; tổng hợp bằng `voice-agent latency logs/transcript-*.jsonl`
(TB, p50, p90, TTFB từng service, số lần bot bị ngắt). Mỗi cấu hình hỏi cùng 5 câu: eval #2, #6,
#9, #13 (trong phạm vi) và #21 (ngoài phạm vi). Mỗi cấu hình chạy một phiên riêng để dòng `session`
trong transcript ghi đúng cấu hình đó.

| # | Thay đổi so với baseline | Latency TB (s) | Số lần bị cắt lời | Đúng / tổng | Nhận xét |
| --- | --- | ---: | ---: | ---: | --- |
Số đo lấy bằng `voice-agent latency` trên transcript của từng phiên (12/12/2026). "Đúng" = nội dung
khớp `knowledge/faq.md` và câu ngoài phạm vi bị từ chối; "tool" = số câu LLM thực sự gọi
`search_knowledge` (đọc từ dòng `latency_breakdown`).

| # | Thay đổi so với baseline | Latency TB (s) | Số lần bị cắt lời | Đúng / tổng | Nhận xét |
| --- | --- | ---: | ---: | ---: | --- |
| 0 | Baseline: `gpt-4.1-mini`, VAD 0.2, 300 token (phiên `e4ae29d7`) | 4.24 (p90 5.73) | 0 | 4 / 5 | Tool 3/5. Câu 4 STT nghe sai ("…lừa phải nào sao"), LLM không gọi tool, trả lời chung chung (thiếu bước lưu bằng chứng) |
| 1 | `VAD_STOP_SECS=0.6` (phiên `1328c7f7`) | 3.99 (p90 5.04) | 0 | 4 / 5 | Tool chỉ 1/5: câu 2–3 dùng lại kết quả tool của câu 1 còn trong context, câu 4 trả lời không theo tài liệu. Chờ VAD +0.4 s nhưng TB không tăng vì STT dao động lớn hơn |
| 2 | `LLM_MAX_TOKENS=150` (phiên `cc7bda80`) | 4.12 (5 câu chuẩn; p90 5.90) | 0 | 5 / 5 | Bot bị ngắt nhầm 2 lần do tiếng loa/tiếng ồn, STT ra chữ Thái/Nhật vô nghĩa, bot hỏi lại đúng quy tắc. Câu trả lời vốn đã < 150 token nên độ dài không đổi |
| 3 | `LLM_MODEL=gpt-4.1` (phiên `8bdb1765`) | 4.24 (p90 4.85) | 0 | 5 / 5 | Tool 5/5, kể cả câu giá vàng. LLM TTFB 0.77 s so với 0.63–0.74 s của mini, không làm tăng latency TB. Câu ngập ngừng bị tách thành 2 lượt user nhưng bot chỉ trả lời sau lượt thứ hai |

Phiên `b309bb59` (lần đầu thử `gpt-4.1`) bị mất tiếng giữa chừng, STT ra chữ Ả Rập/Thái từ tiếng ồn;
bỏ khỏi bảng và chạy lại thành phiên `8bdb1765`.

**Latency đi đâu** (trung bình 4 phiên, từ `latency_breakdown`): STT `gpt-4o-transcribe` 0.6–1.8 s
(TTFB TB 1.27–1.73 s) là phần lớn nhất; LLM chạy **hai lượt** khi gọi tool (chọn tool rồi mới trả
lời), cộng lại 1.2–2.1 s; TTS 0.45–1.0 s; VAD chờ 0.2 s. Mỗi lượt khoảng 4 s, xa mục tiêu dưới
1 s.

**Kết luận cấu hình chốt:** `LLM_MODEL=gpt-4.1`, `VAD_STOP_SECS=0.2`, `LLM_MAX_TOKENS=300`,
`ALLOW_INTERRUPTIONS=true`.
- Chọn `gpt-4.1` vì grounding: đây là domain an toàn, câu trả lời phải theo tài liệu. `gpt-4.1-mini`
  bỏ qua tool ở 2–4/5 câu và trả lời bằng kiến thức riêng; `gpt-4.1` gọi tool 5/5 câu với latency TB
  như nhau. Đổi lại chi phí token cao hơn.
- Giữ VAD 0.2: smart-turn đã xử lý câu ngập ngừng (không lần nào bị cắt lời ở cả 4 cấu hình), còn
  0.6 cộng thêm 0.4 s chờ cố định mà không đo được lợi ích.
- `LLM_MAX_TOKENS` không ảnh hưởng vì prompt đã giới hạn 3 câu; giữ 300 để không cắt cụt câu dài.
- Ngắt nhầm ở cấu hình 2 do âm thanh lọt từ loa vào mic: khi demo dùng tai nghe; nếu vẫn bị thì
  thử `VAD_CONFIDENCE=0.8`.
- Bước tiếp theo để giảm latency: STT streaming (`STT_PROVIDER=deepgram`), vì STT là phần chậm nhất.
- Hạn chế: mỗi cấu hình chỉ 5 câu, một lần chạy; chênh lệch 0.2–0.3 s giữa các cấu hình nhỏ hơn
  dao động giữa các câu (2.6–5.9 s), nên chưa đủ để kết luận về tốc độ.

### 4b. Sweep `KB_MIN_SCORE` (offline, `voice-agent eval`, 25 câu)

| `KB_MIN_SCORE` | Retrieval accuracy | Ghi chú |
| ---: | ---: | --- |
| 0.15 | 96% (24/25) | Giống 0.2; không cứu được câu ngoài phạm vi bị nhận nhầm (điểm 0.25) |
| **0.20** | **96% (24/25)** | Chọn. Câu đúng có điểm thấp nhất là 0.20 ("mat khau the nao thi kho bi hack") |
| 0.30 | 72% (18/25) | Từ chối nhầm 6 câu văn nói đúng phạm vi (điểm 0.20–0.26) |

`KB_TOP_K=1` cũng cho 96%; giữ 3 để LLM có thêm ngữ cảnh khi hai mục gần nhau (ví dụ 156 và 5656).

## 5. Failure policy

| Tình huống | Hành vi mong muốn | Đã kiểm tra? |
| --- | --- | --- |
| Câu hỏi ngoài tài liệu | Từ chối lịch sự, gợi ý chủ đề khác | Có: "giá vàng hôm nay" bị từ chối đúng ở cả 4 phiên tuning ("Xin lỗi, mình chưa có thông tin này trong tài liệu…"). Offline: 4/5 câu ngoài phạm vi found=false, 1 nhận nhầm điểm 0.25 |
| STT nghe sai / câu mơ hồ | Hỏi lại một câu ngắn (quy tắc 6 của system prompt) | Có: phiên `cc7bda80`, STT ra chữ vô nghĩa từ tiếng ồn → bot hỏi "Bạn vui lòng nói rõ hơn…". Ngược lại khi STT sai nhẹ ("…lừa phải nào sao") bot đoán ý và trả lời luôn |
| Người dùng ngắt lời | `ALLOW_INTERRUPTIONS=true`: bot dừng phát ngay, lượt bị ngắt được ghi `interrupted=true` trong transcript, bot nghe câu mới | Có: 2 lượt `interrupted=true` ở phiên `cc7bda80` (bị ngắt bởi tiếng ồn, tức là ngắt nhầm) |
| Provider lỗi 401/429/timeout | Phát hiện trước khi chạy bằng `voice-agent check --online` (401/403 = key sai, 429 = hết quota). Khi đang chạy, Pipecat log lỗi ra terminal; code chưa có retry hay câu thông báo bằng giọng | Có: đặt key sai rồi chạy `voice-agent check --online` → "✗ openai: key bị từ chối (HTTP 401)", lệnh trả mã lỗi 1. Lỗi 429 / timeout lúc đang chạy chưa kiểm tra |
| Người dùng im lặng lâu | Hiện tại bot chỉ chờ, không chủ động hỏi (chưa làm bài nâng cao D) | Có: phiên `955e8078` kết nối rồi im lặng, transcript chỉ có câu chào, bot không nói gì thêm. Cải tiến: bài nâng cao D |

## 6. Reproducibility

- Python 3.12 (khai báo hỗ trợ 3.11–3.14; CI chạy 3.12), `pipecat-ai` 1.18.0, `ruff`, `pytest` từ
  `pip install -e ".[dev]"`.
- Model: STT `gpt-4o-transcribe`, LLM `gpt-4.1-mini`, TTS `gpt-realtime-2.1-mini` giọng `marin`.
- Lệnh: `voice-agent check --online` → `voice-agent run` → mở `http://localhost:7860/client` →
  hỏi → `voice-agent latency` để lấy số cho bảng mục 4.
- Kiểm tra offline: `ruff check . && pytest -q && voice-agent eval`.
- Phần cứng / mạng khi đo latency: máy cá nhân Windows x64, chạy `voice-agent run` cục bộ, trình duyệt cùng máy (`localhost`), gọi API OpenAI qua Internet. Loại mạng (wifi hay mạng dây) và việc dùng tai nghe ở từng phiên không được ghi lại lúc đo; các phiên có ngắt nhầm do tiếng ồn ghi chú ở mục 4.
