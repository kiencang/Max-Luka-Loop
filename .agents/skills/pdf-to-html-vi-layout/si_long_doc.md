# Hướng dẫn Chế độ Tài liệu Dài — Điều phối Subagent (`pdf-to-html-vi-layout`)

> Tài liệu chuyên trách **dịch PDF dài `> 35` trang (tới `300` trang)** cho skill [`pdf-to-html-vi-layout`](./SKILL.md) trên Windows 10/11 (hỗ trợ cả PDF chuẩn lẫn PDF scan). Chỉ đọc trọn 1 lần tệp này sau Bước 1 khi `total_pages > 35` và môi trường hỗ trợ subagent có đủ quyền đọc/ghi tệp, xem ảnh và chạy lệnh PowerShell trong cùng workspace. *(Nếu `total_pages <= 35` hoặc môi trường không hỗ trợ subagent đủ quyền, bỏ qua tệp này và chạy trực tiếp Bước 2 → Bước 4 trong [`SKILL.md`](./SKILL.md).)*

---

## Vai trò Agent chính (Điều phối / Coordinator) & Nguyên tắc chung

Agent chính đóng vai **điều phối (coordinator)** — giữ ngữ cảnh gọn, không tự mở hàng chục ảnh trang gốc hay tự viết toàn bộ bản dịch/HTML; thay vào đó chia tài liệu thành các khúc (chunks) cân bằng `<= 25` trang để mỗi subagent làm việc trong một ngữ cảnh sạch hoàn toàn (fresh context window):

- **Viết chỉ thị trung lập, ánh xạ qua bộ chuyển đổi (adapter):** Mỗi môi trường agent (Antigravity, Claude Code, OpenCode…) có cách gọi subagent riêng — xem bảng ánh xạ trong tệp bộ chuyển đổi của môi trường đang chạy (nếu có). Mọi subagent đều phải chạy trong **cùng thư mục workspace** (không dùng workspace/worktree cô lập để cùng đọc/ghi `work\`).
- **Truyền đường dẫn đầy đủ trong brief:** Trong lời giao việc cho mỗi subagent, ghi rõ đường dẫn gốc workspace `<WORKSPACE>`, đường dẫn PDF thực `<RESOLVED_PDF>` (lấy từ dòng `Resolved PDF -> ...` ở Bước 1, đặc biệt quan trọng khi PDF tải lên khung chat), khoảng trang của khúc, đường dẫn tệp đầu vào/đầu ra và tên tệp bộ chuyển đổi môi trường (nếu đang dùng) để subagent thao tác tệp và chạy lệnh PowerShell đúng chuẩn.
- **Chạy lệnh PowerShell chuẩn Windows:** Mọi subagent tuân thủ quy tắc cứng **không gọi `python`/`python3`/`pip`**; mọi lệnh công cụ chạy nguyên văn các mẫu lệnh `tools\*.ps1` trong `SKILL.md` và tệp này, mỗi lệnh chạy riêng một lần (không nối `&&`, `;`, `|`).
- **Luôn tạo subagent MỚI cho mỗi khúc:** Tuyệt đối **không tái sử dụng (do not reuse)** subagent đã chạy xong khúc trước cho khúc sau, để ngữ cảnh mỗi khúc luôn sạch như trang đầu.
- **Báo cáo ngắn gọn 2–3 dòng:** Yêu cầu mỗi subagent chỉ trả về đường dẫn tệp đã ghi, khoảng trang, trạng thái OK/lỗi — **không** dán nội dung bản dịch hay HTML vào câu trả lời gửi về Agent chính.
- **Cập nhật tiến độ ngắn gọn cho người dùng (1 dòng kèm bước tiếp theo, không dừng lượt):** Vì thao tác bên trong subagent bị ẩn trên màn hình chính, ở mỗi mốc chuyển pha/khúc (sau `PlanChunks`, sau mỗi khúc dịch `k/K`, sau `CheckChunks`, sau khi chốt Global CSS, sau khi xong các khúc layout và trước khi chạy đóng gói Bước 4), Agent chính xuất **1 dòng tiến độ ngắn bằng tiếng Việt ngay trong cùng lượt gọi công cụ/subagent tiếp theo** (vd: *"Hoàn tất dịch Khúc 1/3 (trang 1–20). Đang dịch Khúc 2/3 (trang 21–40)..."*; *"Đã chốt giao diện chung. Đang dựng bố cục song song Khúc 1–3..."*). **Tuyệt đối không** dừng lượt hay hỏi xác nhận sau dòng tiến độ — luôn gọi ngay bước kế tiếp trong cùng lượt đó.
- **Dự phòng khi 1 khúc lỗi/timeout:** Chỉ chạy lại (hoặc chia đôi) đúng khúc đó, giữ nguyên các khúc đã xong.

---

## 1. Lập kế hoạch khúc (`PlanChunks`)

Ngay sau khi Bước 1 (`tools\extract_pdf_assets.ps1`) hoàn tất và báo `total_pages > 35`, tách `manifest.json` thành các khúc cân bằng `<= 25` trang:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File 'tools\pdf_fallback_tools.ps1' -Action PlanChunks -ManifestPath 'work\assets\manifest.json' -OutDir 'work\chunks' -MaxPages 25
```

- **Contract `-Action PlanChunks`:** `-ManifestPath` *(mặc định `work\assets\manifest.json`)*, `-OutDir` *(truyền `'work\chunks'`; nếu bỏ trống hoặc để `'.'` công cụ cũng tự dùng `work\chunks`)*, `-MaxPages <int>` *(`5–50`, mặc định `25`)*. Ghi `work\chunks\plan.json` và `work\chunks\chunk_XX_manifest.json` (chỉ chứa hình/trang scan thuộc đúng khoảng trang của khúc đó) rồi in `Planned <K> chunks for <N> pages ... -> work/chunks/plan.json` cùng bảng tóm tắt các khúc ra stdout.

---

## 2. Pha Dịch (tuần tự từng khúc — sequential chunks — để nối thông `work\glossary.md`)

- Khởi chạy lần lượt từng subagent mới cho `chunk_01` → `chunk_02` → … **tuần tự (sequentially)** (khúc trước hoàn tất mới tạo subagent mới cho khúc sau) để nối thông (append cumulatively) `work\glossary.md`.
- Mỗi **Subagent Dịch** thực hiện trong ngữ cảnh sạch (fresh context window):
  1. Đọc trọn 1 lần `.agents\skills\pdf-to-html-vi-layout\si_translation.md` ([si_translation.md](./si_translation.md)) và `work\chunks\chunk_XX_manifest.json`.
  2. Mở xem song song ảnh hình tách được của khúc mình (`work\assets\<figures[].file>`) và ảnh trang `work\pages\page_<p>.png` (chạy `powershell.exe -NoProfile -ExecutionPolicy Bypass -File 'tools\pdf_fallback_tools.ps1' -Action RenderPages -PdfPath '<RESOLVED_PDF>' -OutDir 'work\pages' -Pages '<p1>-<p2>'` từng cụm `5–8` trang nếu chưa có, hoặc trên trang scan / khi không đọc trực tiếp được PDF theo trang; giữ nguyên ảnh `work\pages\` để Pha Layout dùng lại). Bước 1 đã dùng mô hình Egret tự tách hình kể cả trên trang scan (`scanned_pages` tự nó không phải lý do để cắt tay); chỉ khi **tự thấy** ảnh Nhóm B trong khúc bị sót hoặc cắt sai rõ ràng (thiếu hình, mất nhãn trục/chú giải, dính chữ ngoài hình) — **KHÔNG** cắt tay cho sơ đồ Nhóm A — mới ghi mảng JSON vào `work\chunks\chunk_XX_crop_spec.json` (mỗi phần tử gồm `page_png`, `box` `[x0, y0, x1, y1]` chuẩn hóa `0.0–1.0`, `out_name`, `auto_trim: true`), chạy `powershell.exe -NoProfile -ExecutionPolicy Bypass -File 'tools\pdf_fallback_tools.ps1' -Action CropFromJson -SpecJson 'work\chunks\chunk_XX_crop_spec.json' -OutDir 'work\assets'`, mở xem ảnh vừa cắt rồi dùng `out_name` mới.
  3. **Nối thuật ngữ & ngữ cảnh ranh giới khúc — gối đầu 1 trang (1-page read-only boundary overlap, no duplicate translation):**
     - *Khúc 1:* tạo mới `work\glossary.md` theo Mục 3 của [si_translation.md](./si_translation.md).
     - *Từ Khúc 2 trở đi — nhìn lùi (lookback):* đọc `work\glossary.md` (ghi nối thêm thuật ngữ mới phát sinh, không sửa đè mục cũ) và đọc **~20 dòng cuối của `work\chunks\chunk_{XX-1}.md`** để giữ liền mạch văn phong, đại từ và mục đang viết dở; nếu cuối khúc trước có `<!-- cont -->` hoặc bảng vắt trang, mở xem lại ảnh `work\pages\page_<start_page - 1>.png` (đã có sẵn trên đĩa) và ghép theo mảnh câu nối (carry-over fragment) Agent chính chuyển sang.
     - *Mọi khúc trừ khúc cuối — nhìn tới (forward lookahead):* nếu cuối trang `end_page` kết thúc giữa chừng một câu hoặc bảng vắt sang trang `end_page + 1`, mở xem thêm đúng **1 trang `work\pages\page_<end_page + 1>.png`** (render thêm trang đó bằng `RenderPages` nếu chưa có — khúc sau sẽ dùng lại) để dịch trọn câu gốc, đặt mảnh đầu + `<!-- cont -->` vào cuối `end_page` (**tuyệt đối không** ghi `<!-- p:end_page+1 -->` vào `chunk_XX.md`), và gửi kèm 1 dòng mảnh câu nối tiếp (carry-over fragment) sang trang `end_page + 1` trong báo cáo ngắn trả về Agent chính để truyền sang khúc kế tiếp.
  4. Ghi bản dịch khúc ra `work\chunks\chunk_XX.md` đúng chuẩn Mục 4 của [si_translation.md](./si_translation.md) (khúc `<= 6` trang ghi 1 lần; khúc `> 6` trang **ghi nối dần** theo từng lô `5–6` trang): đủ cặp `<!-- p:N --> ... <!-- /p:N -->` cho mọi trang của khúc, dịch đầy đủ **100% nội dung** (mọi đoạn văn, phụ lục, bảng biểu và trọn vẹn `References` kèm DOI/URL — **tuyệt đối không tóm tắt hay rút gọn `...`**), không viết mô tả CSS/màu sắc/pixel.
- Sau khi khúc cuối hoàn tất, Agent chính chạy lệnh kiểm tra toàn vẹn Pha Dịch:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File 'tools\pdf_fallback_tools.ps1' -Action CheckChunks -PlanPath 'work\chunks\plan.json' -GlossaryPath 'work\glossary.md'
```

- **Contract `-Action CheckChunks`:** `-PlanPath` *(mặc định `work\chunks\plan.json`)*, `-GlossaryPath` *(mặc định `work\glossary.md`)*. In 2 dòng: `[CHUNKS MD PASS] Chunks: <K>/<K> | Pages: <N>/<N> | Has LaTeX: yes|no | Fig-label blocks: <M> | Glossary entries: <G>` và `Sample pages for Global CSS (<S> pages): <p1> (first), <p2> (body), ...` (tự chọn tối thiểu `10` trang tiêu biểu rải đều trên toàn tài liệu theo nội dung thật để Bước 3a mở xem đúng đích danh). Nếu báo thiếu/rỗng trang ở khúc nào, gọi sửa cục bộ đúng khúc đó rồi chạy lại `CheckChunks`.

---

## 3. Pha Dựng Layout (chốt khung 1 lần → chạy song song cuốn chiếu / rolling concurrency pool)

### 3a. Chốt Global CSS (`work\theme_head.html`)
- Đọc trọn 1 lần [si_layout.md](./si_layout.md), rồi mở xem toàn bộ các ảnh trang mẫu tiêu biểu (representative sample pages) do `CheckChunks` liệt kê ở dòng `Sample pages for Global CSS` (tối thiểu `10` trang rải đều từ đầu, giữa đến cuối toàn bộ tài liệu gồm trang đầu, thân bài, bảng, hình/sơ đồ, callout, công thức/chú thích và phần cuối; mở song song `1–2` lượt, `5` ảnh/lượt; tự chạy một lệnh `RenderPages` với `-Pages 'p1,p2,...'` cho các trang chưa có trong `work\pages\`).
- Ghi **1 tệp duy nhất** `work\theme_head.html` chứa trọn `<!DOCTYPE html>` đến hết `</head>`:
  - Global CSS chuẩn Mục 2 của [si_layout.md](./si_layout.md) (font `'Inter'` + fallback `'Segoe UI'`, `html { font-size: 18px; }`, `--page-width` và `--page-pad-x` chọn theo bố cục thân bài chính, bảng biến màu `--doc-*`, và hệ thống class dùng chung — shared design tokens & classes — cho toàn tài liệu). Với các class đặc thù định nghĩa thêm (hộp ví dụ, nhãn chương, kiểu bảng…), ghi kèm 1 dòng comment CSS ngắn (`/* ... */`) ngay trên class để mọi Subagent Layout ở Bước 3b dùng đồng bộ.
  - Nhúng đúng 1 thẻ `<script id="MathJax-script" ...>` bản `3.2.2` nếu `CheckChunks` báo `Has LaTeX: yes`.
  - **Không** viết nội dung trong `<body>`.

### 3b. Dựng từng khúc song song cuốn chiếu (rolling concurrency pool, max 3–4 active subagents)
- Khởi chạy đồng thời tối đa **3–4 subagent mới** trong cùng workspace cho 3–4 khúc đầu; **bất kỳ subagent nào hoàn tất trước thì tạo ngay 1 subagent mới** cho khúc kế tiếp cho đến hết (không chờ xong cả đợt 4 mới mở khúc tiếp).
- Mỗi **Subagent Layout** thực hiện trong ngữ cảnh sạch (fresh context window):
  1. Đọc trọn 1 lần `.agents\skills\pdf-to-html-vi-layout\si_layout.md`, `work\theme_head.html`, `work\chunks\chunk_XX.md` và `work\chunks\chunk_XX_manifest.json`.
  2. Mở xem lại ảnh `work\pages\page_<p>.png` đúng khoảng trang của khúc (tự chạy `powershell.exe -NoProfile -ExecutionPolicy Bypass -File 'tools\pdf_fallback_tools.ps1' -Action RenderPages -PdfPath '<RESOLVED_PDF>' -OutDir 'work\pages' -Pages '<p1>-<p2>'` nếu chưa có) rồi đối chiếu từng trang theo từng cụm `3–4` trang ngay trước khi viết HTML cho cụm đó.
  3. Ghi `work\chunks\chunk_XX_sections.html` (khúc `<= 6` trang ghi 1 lần; khúc `> 6` trang **ghi nối dần** theo từng cụm `3–4` trang ngay sau khi mở xem ảnh của cụm đó):
     - **Chỉ chứa mảnh HTML (HTML fragment only):** chỉ gồm các khối `<section id="pdf-page-N" class="pdf-page" data-page="N">...</section>` đúng thứ tự trang của khúc, cùng CSS cục bộ cô lập theo trang (page-scoped `<style>` using `#pdf-page-N ...` selectors only) nếu cần — **không** viết `<!DOCTYPE>`, `<html>`, `<head>`, `<body>`.
     - *Câu vắt qua ranh giới giữa hai khúc:* giữ nguyên mạch vắt trang (`</p>` cuối trang trước, `<p style="text-indent: 0;">` đầu trang sau, xóa `<!-- cont -->`; không kéo chữ sang khúc khác để các khúc chạy song song độc lập).

---

## 4. Lắp ghép, Auto-QA, Xuất PDF & Tự Dọn `work\` (Bước 4)

Sau khi toàn bộ các `chunk_XX_sections.html` hoàn tất, Agent chính chạy đúng 1 lệnh Bước 4 trong [`SKILL.md`](./SKILL.md):

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File 'tools\html_packager.ps1' -Action EmbedImages -HeadPath 'work\theme_head.html' -PlanPath 'work\chunks\plan.json' -OutHtmlPath 'output\<tên_file_gốc>_layout_vi.html' -PreserveLayout -AlsoPdf -CleanDir 'work'
```

- Công cụ tự lắp ghép các khúc ra `work\draft.html`, tự chuyển (hoist) các khối `<style>` scoped `#pdf-page-N` lên `<head>`, kiểm đủ trang `1..total_pages`, chặn trang bị tụt `> 60%` số từ so với `chunk_XX.md` (severe content drop guard), chạy trọn bộ Auto-QA dưới `-PreserveLayout`, nhúng Base64, xuất song song HTML + PDF vào `output\` và tự dọn sạch `work\`.
- Nếu fail lắp ghép hoặc Auto-QA, lỗi chỉ đích danh tệp khúc và số trang (`chunk_XX_sections.html`, `pdf-page-N`): sửa cục bộ đúng khúc đó rồi chạy lại lệnh trên. Xong thì trả lời người dùng đúng theo **Quy tắc phản hồi sau khi hoàn tất** ở Bước 4 của [`SKILL.md`](./SKILL.md).
