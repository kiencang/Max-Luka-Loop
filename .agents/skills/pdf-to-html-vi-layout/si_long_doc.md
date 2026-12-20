# Hướng dẫn Chế độ Tài liệu Dài — Điều phối Subagent (`pdf-to-html-vi-layout`)

> Tài liệu chuyên trách **dịch PDF dài `> 35` trang (tới `300` trang)** cho skill [`pdf-to-html-vi-layout`](./SKILL.md) trên Windows 10/11 (hỗ trợ cả PDF chuẩn lẫn PDF scan). Chỉ đọc trọn 1 lần tệp này sau Bước 1 khi `total_pages > 35` và môi trường hỗ trợ subagent có đủ quyền đọc/ghi tệp, xem ảnh và chạy lệnh PowerShell trong cùng workspace. *(Nếu `total_pages <= 35` hoặc môi trường không hỗ trợ subagent đủ quyền, bỏ qua tệp này và chạy trực tiếp Bước 2 → Bước 4 trong [`SKILL.md`](./SKILL.md).)*

---

## Vai trò Agent chính (Điều phối / Coordinator) & Nguyên tắc chung

Agent chính đóng vai **điều phối (coordinator)** — giữ ngữ cảnh gọn, không tự mở hàng chục ảnh trang gốc hay tự viết toàn bộ bản dịch/HTML; thay vào đó chia tài liệu thành các khúc (chunks) cân bằng `<= 25` trang để mỗi subagent làm việc trong một ngữ cảnh sạch hoàn toàn (fresh context window):

- **Viết chỉ thị trung lập, ánh xạ qua bộ chuyển đổi (adapter):** Mỗi môi trường agent (Antigravity, Claude Code, OpenCode…) có cách gọi subagent riêng — xem bảng ánh xạ trong tệp bộ chuyển đổi của môi trường đang chạy (nếu có). Mọi subagent đều phải chạy trong **cùng thư mục workspace** (không dùng workspace/worktree cô lập để cùng đọc/ghi `work\`).
- **Gửi brief mẫu nguyên văn:** Subagent **không** đọc tệp này, nên quy tắc chỉ tới được subagent qua lời giao việc (brief). Với mỗi subagent, gửi **nguyên văn** khối *Brief mẫu* của mục tương ứng (Mục 2 cho Subagent Dịch, Mục 3b cho Subagent Layout), chỉ thay các chỗ `<...>` — **không tóm tắt, không bỏ dòng, không diễn đạt lại**. Các giá trị cần điền:
  - `<WORKSPACE>`: đường dẫn tuyệt đối thư mục gốc dự án.
  - `<RESOLVED_PDF>`: đường dẫn PDF thực lấy từ dòng `Resolved PDF -> ...` ở Bước 1 (đặc biệt quan trọng khi PDF tải lên khung chat). Nếu `<WORKSPACE>` hoặc `<RESOLVED_PDF>` có dấu nháy đơn `'`, nhân đôi thành `''` trước khi điền vào cặp `'...'` của lệnh PowerShell trong brief.
  - `<XX>`: số thứ tự khúc 2 chữ số (`01`, `02`…); `<PREV_MD>`: đường dẫn bản dịch của khúc ngay trước (vd `work\chunks\chunk_01.md`), ghi `không có` ở khúc đầu.
  - `<ADAPTER_FILE>`: đường dẫn tệp bộ chuyển đổi của môi trường đang chạy (vd `.agents\adapters\claude-code.md`), hoặc `không có`.
- **Chạy lệnh PowerShell chuẩn Windows:** Mọi subagent tuân thủ quy tắc cứng **không gọi `python`/`python3`/`pip`**; mọi lệnh công cụ chạy nguyên văn các mẫu lệnh `tools\*.ps1` trong brief, mỗi lệnh chạy riêng một lần (không nối `&&`, `;`, `|`).
- **Luôn tạo subagent MỚI cho mỗi khúc:** Tuyệt đối **không tái sử dụng (do not reuse)** subagent đã chạy xong khúc trước cho khúc sau, để ngữ cảnh mỗi khúc luôn sạch như trang đầu.
- **Không chuyển nội dung giữa các khúc:** Agent chính không đọc bản dịch hay HTML của khúc nào và không chép gì từ khúc này sang khúc khác; khúc sau tự đọc phần cần thiết của khúc trước trên đĩa (Mục 2).
- **Báo cáo ngắn gọn 2–3 dòng:** Mỗi subagent chỉ trả về đường dẫn tệp đã ghi, khoảng trang, trạng thái OK/lỗi — **không** dán nội dung bản dịch hay HTML vào câu trả lời gửi về Agent chính.
- **Cập nhật tiến độ ngắn gọn cho người dùng (1 dòng kèm bước tiếp theo, không dừng lượt):** Vì thao tác bên trong subagent bị ẩn trên màn hình chính, ở mỗi mốc chuyển pha/khúc (sau `PlanChunks`, sau mỗi khúc dịch `k/K`, sau `CheckChunks`, sau khi chốt Global CSS, sau khi xong các khúc layout và trước khi chạy đóng gói Bước 4), Agent chính xuất **1 dòng tiến độ ngắn bằng tiếng Việt ngay trong cùng lượt gọi công cụ/subagent tiếp theo** (vd: *"Hoàn tất dịch Khúc 1/3 (trang 1–20). Đang dịch Khúc 2/3 (trang 21–40)..."*; *"Đã chốt giao diện chung. Đang dựng bố cục song song Khúc 1–3..."*). **Tuyệt đối không** dừng lượt hay hỏi xác nhận sau dòng tiến độ — luôn gọi ngay bước kế tiếp trong cùng lượt đó.
- **Dự phòng khi 1 khúc lỗi/timeout:** Chỉ chạy lại đúng khúc đó (brief mẫu mới), giữ nguyên các khúc đã xong; hoặc chia đôi: giao 2 subagent mới **nối tiếp nhau**, mỗi subagent một nửa khoảng trang (ghi thêm 1 dòng cuối brief mẫu: *"Chỉ làm trang `<a>`–`<b>` của khúc; ghi nối vào tệp khúc đã có nếu có."*), cùng ghi vào đúng `chunk_XX.md` (Pha Layout: `chunk_XX_sections.html`). Ở Pha Dịch, nửa sau nhìn lùi bằng khối trang cuối của nửa đầu vừa ghi trong chính `chunk_XX.md` thay cho tệp khúc trước. **Không** chạy lại `PlanChunks` (đổi cách chia sẽ làm lệch các khúc đã xong).
- **Làm tiếp khi phiên bị gián đoạn (hết hạn mức, lỗi giữa chừng):** nếu `work\chunks\plan.json` vẫn còn thì **không** chạy lại Bước 1 hay `PlanChunks`. Ở Pha Dịch, chạy `CheckChunks`: lệnh liệt kê mọi khúc thiếu hoặc rỗng trang — chỉ giao lại đúng các khúc đó (giữ nguyên các khúc đã đủ và `work\glossary.md`). Nếu đã có `work\theme_head.html`, giữ nguyên tệp này và các `chunk_XX_sections.html` đã có, chạy thẳng lệnh Mục 4: lỗi lắp ghép sẽ chỉ ra đúng khúc còn thiếu để giao lại.

---

## 1. Lập kế hoạch khúc (`PlanChunks`)

Ngay sau khi Bước 1 (`tools\extract_pdf_assets.ps1`) hoàn tất và báo `total_pages > 35`, tách `manifest.json` thành các khúc cân bằng `<= 25` trang:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File 'tools\pdf_fallback_tools.ps1' -Action PlanChunks -ManifestPath 'work\assets\manifest.json' -OutDir 'work\chunks' -MaxPages 25
```

- **Contract `-Action PlanChunks`:** `-ManifestPath` *(mặc định `work\assets\manifest.json`)*, `-OutDir` *(truyền `'work\chunks'`; nếu bỏ trống hoặc để `'.'` công cụ cũng tự dùng `work\chunks`)*, `-MaxPages <int>` *(`5–50`, mặc định `25`)*. Ghi `work\chunks\plan.json` và `work\chunks\chunk_XX_manifest.json` (gồm `start_page`, `end_page`, `chunk_index`, `chunk_count` và chỉ các hình/trang scan thuộc đúng khoảng trang của khúc đó) rồi in `Planned <K> chunks for <N> pages ... -> work/chunks/plan.json` cùng bảng tóm tắt các khúc ra stdout.

---

## 2. Pha Dịch (tuần tự từng khúc — sequential chunks — để nối thông `work\glossary.md`)

- Giao từng khúc `chunk_01` → `chunk_02` → … **tuần tự (sequentially)** (khúc trước hoàn tất mới tạo subagent mới cho khúc sau) để nối thông (append cumulatively) `work\glossary.md` và để khúc sau đọc được bản dịch của khúc trước.
- **Brief mẫu — Subagent Dịch** (gửi nguyên văn, thay `<WORKSPACE>`, `<RESOLVED_PDF>`, `<XX>`, `<PREV_MD>`, `<ADAPTER_FILE>`):

```text
Bạn là Subagent Dịch cho khúc chunk_<XX> của một tài liệu PDF dài, làm việc trong ngữ cảnh sạch. Thư mục dự án: <WORKSPACE> (mọi đường dẫn tương đối bên dưới tính từ đây). Tệp bộ chuyển đổi môi trường: <ADAPTER_FILE> — nếu có, đọc trọn tệp đó trước để dùng đúng công cụ đọc/ghi tệp và chạy lệnh.
Quy tắc cứng: không gọi python/python3/pip; mỗi lệnh `tools\*.ps1` chạy nguyên văn, riêng một lần (không nối &&, ;, |). KHÔNG mở tệp PDF gốc '<RESOLVED_PDF>' bằng công cụ đọc tệp (sẽ nạp cả cuốn vào ngữ cảnh) — chỉ dùng đường dẫn đó làm tham số -PdfPath của lệnh RenderPages; xem trang gốc qua ảnh `work\pages\page_<p>.png`.

1. Đọc trọn `.agents\skills\pdf-to-html-vi-layout\si_translation.md` và `work\chunks\chunk_<XX>_manifest.json` (gọi tắt: manifest khúc; có `start_page`, `end_page`, `chunk_index`, `chunk_count`, `figures`, `scanned_pages`). Mọi chỗ si_translation.md nói `work\translated.md` thì hiểu là `work\chunks\chunk_<XX>.md`.
2. Trang nhìn tới: nếu `chunk_index` < `chunk_count`, trang `end_page + 1` là trang nhìn tới — LUÔN xem trang này cùng các trang của khúc, CHỈ đọc để hiểu ngữ cảnh và nối câu (bước 5), KHÔNG dịch, KHÔNG ghi `<!-- p:<end_page + 1> -->`. Khúc cuối không có trang nhìn tới.
3. Hình: mở xem từng ảnh `work\assets\<file>` trong `figures` của manifest khúc (cắt bổ sung nếu cần ở bước 5).
4. Thuật ngữ và nhìn lùi (không dịch trùng trang nào):
   - Bản dịch của khúc trước: <PREV_MD>. Nếu là `không có` (khúc đầu): tạo `work\glossary.md` theo Mục 3 của si_translation.md.
   - Nếu có khúc trước: đọc `work\glossary.md` (bám sát thuật ngữ và mẫu `[HEADER]`/`[FOOTER]` đã chốt; chỉ ghi nối mục mới, không sửa mục cũ), và đọc đúng khối trang cuối `<!-- p:<start_page - 1> --> ... <!-- /p:<start_page - 1> -->` của tệp bản dịch khúc trước nêu trên (tìm số dòng của thẻ mở rồi chỉ đọc đoạn đó, không đọc cả tệp) để giữ liền mạch văn phong, đại từ, thuật ngữ, mục và bảng đang dở. Nếu mảnh câu cuối của khối đó đi kèm `<!-- cont -->` (câu vắt sang trang `start_page`): trang `start_page` mở đầu (ngay sau [HEADER]...[/HEADER] nếu có) bằng `<!-- cont -->` rồi dịch phần còn lại của câu gốc sao cho nối liền đúng ngữ pháp với mảnh đầu đã có; nếu khối đó kết thúc trọn câu thì không thêm `<!-- cont -->` và không dịch lặp phần đã có. Không sửa tệp của khúc trước.
5. Dịch theo từng cụm 5–6 trang, từ `start_page` đến `end_page` (cụm cuối gồm cả trang nhìn tới nếu có):
   - Ảnh trang chưa có trong `work\pages\` thì render cả cụm 1 lần: `powershell.exe -NoProfile -ExecutionPolicy Bypass -File 'tools\pdf_fallback_tools.ps1' -Action RenderPages -PdfPath '<RESOLVED_PDF>' -OutDir 'work\pages' -Pages '<p1>-<p2>'`. Không render lại trang đã có; giữ nguyên ảnh `work\pages\` để Pha Layout dùng lại.
   - Mở xem song song các ảnh trang của cụm, đối chiếu và dịch cụm đó.
   - Bước 1 đã dùng mô hình Egret tự tách hình kể cả trên trang scan (`scanned_pages` tự nó không phải lý do để cắt tay); chỉ khi **tự thấy** hình Nhóm B trong cụm bị sót hoặc cắt sai rõ ràng (thiếu một phần hình, mất nhãn trục/chú giải, dính chữ ngoài hình) mới ghi mảng JSON vào `work\chunks\chunk_<XX>_crop_spec.json` (mỗi phần tử gồm `page_png` là ảnh trang trong `work\pages\`, `box` [x0, y0, x1, y1] chuẩn hóa 0.0–1.0, `out_name`, `auto_trim: true`; ghi đè tệp spec cho mỗi lần cắt), chạy `powershell.exe -NoProfile -ExecutionPolicy Bypass -File 'tools\pdf_fallback_tools.ps1' -Action CropFromJson -SpecJson 'work\chunks\chunk_<XX>_crop_spec.json' -OutDir 'work\assets'`, mở xem ảnh vừa cắt rồi dùng `out_name` trong `[FIG: ...]`. KHÔNG cắt sơ đồ Nhóm A (để dựng HTML/CSS).
   - Nếu trang `end_page` dừng giữa một câu hoặc bảng vắt sang trang nhìn tới: dịch mảnh đầu sao cho khớp ý cả câu và đặt `<!-- cont -->` ngay sau mảnh đầu ở cuối trang `end_page` (theo si_translation.md); KHÔNG dịch phần còn lại (khúc sau sẽ dịch).
6. Ghi bản dịch ra `work\chunks\chunk_<XX>.md` đúng chuẩn Mục 4 của si_translation.md (khúc <= 6 trang ghi 1 lần; khúc > 6 trang ghi nối dần theo từng cụm ở bước 5): đủ cặp `<!-- p:N --> ... <!-- /p:N -->` cho mọi trang từ `start_page` đến `end_page` (N luôn là số trang gốc), dịch đầy đủ 100% nội dung (mọi đoạn văn, phụ lục, bảng biểu và trọn vẹn References kèm DOI/URL — tuyệt đối không tóm tắt hay rút gọn "..."), không viết mô tả CSS/màu sắc/pixel.
7. Chỉ báo về 2–3 dòng: `work\chunks\chunk_<XX>.md`, khoảng trang, OK/lỗi. Không dán nội dung bản dịch.
```

- Sau khi khúc cuối hoàn tất, Agent chính chạy lệnh kiểm tra toàn vẹn Pha Dịch:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File 'tools\pdf_fallback_tools.ps1' -Action CheckChunks -PlanPath 'work\chunks\plan.json' -GlossaryPath 'work\glossary.md'
```

- **Contract `-Action CheckChunks`:** `-PlanPath` *(mặc định `work\chunks\plan.json`)*, `-GlossaryPath` *(mặc định `work\glossary.md`)*. In 2 dòng: `[CHUNKS MD PASS] Chunks: <K>/<K> | Pages: <N>/<N> | Has LaTeX: yes|no | Fig-label blocks: <M> | Glossary entries: <G>` và `Sample pages for Global CSS (<S> pages): <p1> (first), <p2> (body), ...` (tự chọn tối thiểu `10` trang tiêu biểu rải đều trên toàn tài liệu theo nội dung thật để Mục 3a mở xem đúng đích danh). Lỗi liệt kê đúng khúc thiếu/rỗng trang hoặc có thẻ trang nằm ngoài khoảng của khúc (vd lỡ dịch trang nhìn tới): giao lại đúng khúc đó bằng brief mẫu mới rồi chạy lại `CheckChunks`.

---

## 3. Pha Dựng Layout (chốt khung 1 lần → chạy song song cuốn chiếu / rolling concurrency pool)

### 3a. Chốt Global CSS (`work\theme_head.html`)
- Đọc trọn 1 lần [si_layout.md](./si_layout.md), rồi mở xem **đủ tất cả** các ảnh trang mẫu tiêu biểu (representative sample pages) do `CheckChunks` liệt kê ở dòng `Sample pages for Global CSS` — không bỏ trang nào, kể cả trang trông giống nhau (tối thiểu `10` trang rải đều từ đầu, giữa đến cuối toàn bộ tài liệu gồm trang đầu, thân bài, bảng, hình/sơ đồ, callout, công thức/chú thích và phần cuối; mở song song `5` ảnh mỗi lượt, đủ số lượt cho hết danh sách — vd `10` trang là `2` lượt; tự chạy một lệnh `RenderPages` với `-Pages 'p1,p2,...'` cho các trang chưa có trong `work\pages\`).
- Ghi **1 tệp duy nhất** `work\theme_head.html` chứa trọn `<!DOCTYPE html>` đến hết `</head>`:
  - Global CSS chuẩn Mục 2 của [si_layout.md](./si_layout.md) (font `'Inter'` + fallback `'Segoe UI'`, `html { font-size: 18px; }`, `--page-width` và `--page-pad-x` chọn theo bố cục thân bài chính, bảng biến màu `--doc-*`, và hệ thống class dùng chung — shared design tokens & classes — cho toàn tài liệu). Với các class đặc thù định nghĩa thêm (hộp ví dụ, nhãn chương, kiểu bảng…), ghi kèm 1 dòng comment CSS ngắn (`/* ... */`) ngay trên class để mọi Subagent Layout ở Mục 3b dùng đồng bộ.
  - Nhúng đúng 1 thẻ `<script id="MathJax-script" ...>` bản `3.2.2` nếu `CheckChunks` báo `Has LaTeX: yes`.
  - **Không** viết nội dung trong `<body>`.

### 3b. Dựng từng khúc song song cuốn chiếu (rolling concurrency pool, max 3–4 active subagents)
- Khởi chạy đồng thời tối đa **3–4 subagent mới** trong cùng workspace cho 3–4 khúc đầu; **bất kỳ subagent nào hoàn tất trước thì tạo ngay 1 subagent mới** cho khúc kế tiếp cho đến hết (không chờ xong cả đợt 4 mới mở khúc tiếp).
- **Brief mẫu — Subagent Layout** (gửi nguyên văn, thay `<WORKSPACE>`, `<RESOLVED_PDF>`, `<XX>`, `<ADAPTER_FILE>`):

```text
Bạn là Subagent Layout cho khúc chunk_<XX> của một tài liệu PDF dài, làm việc trong ngữ cảnh sạch; các khúc khác do subagent khác dựng song song. Thư mục dự án: <WORKSPACE> (mọi đường dẫn tương đối bên dưới tính từ đây). Tệp bộ chuyển đổi môi trường: <ADAPTER_FILE> — nếu có, đọc trọn tệp đó trước để dùng đúng công cụ đọc/ghi tệp và chạy lệnh.
Quy tắc cứng: không gọi python/python3/pip; mỗi lệnh `tools\*.ps1` chạy nguyên văn, riêng một lần (không nối &&, ;, |). KHÔNG mở tệp PDF gốc '<RESOLVED_PDF>' bằng công cụ đọc tệp — chỉ dùng đường dẫn đó làm tham số -PdfPath của lệnh RenderPages; xem trang gốc qua ảnh `work\pages\page_<p>.png`.

1. Đọc trọn `.agents\skills\pdf-to-html-vi-layout\si_layout.md`, `work\theme_head.html`, `work\chunks\chunk_<XX>_manifest.json` (gọi tắt: manifest khúc; có `start_page`, `end_page`, `figures`) và `work\chunks\chunk_<XX>.md` (bản dịch của khúc).
2. Áp dụng si_layout.md với các điều chỉnh của chế độ khúc:
   - `work\translated.md` hiểu là `work\chunks\chunk_<XX>.md`; `work\draft.html` hiểu là `work\chunks\chunk_<XX>_sections.html`.
   - Global CSS đã chốt trong `work\theme_head.html`: dùng lại biến và class ở đó, KHÔNG sửa tệp này. Cần kiểu riêng thì đặt trong `<style>` cục bộ ngay trong tệp khúc, chỉ dùng bộ chọn `#pdf-page-N ...`.
   - Không viết `<!DOCTYPE>`, `<html>`, `<head>`, `<body>`, không thêm thẻ MathJax (đã có trong theme_head.html nếu cần).
   - Rà các điểm ở Mục 5 của si_layout.md cho các trang của khúc (bỏ phần cấu trúc `<head>`/`<body>`); KHÔNG chạy `tools\html_packager.ps1`.
3. Làm theo từng cụm 3–4 trang, lần lượt từ `start_page` đến `end_page` của manifest khúc: mở xem ảnh `work\pages\page_<p>.png` của từng trang trong cụm, không bỏ trang nào kể cả trang trông giống trang trước (ảnh chưa có thì render: `powershell.exe -NoProfile -ExecutionPolicy Bypass -File 'tools\pdf_fallback_tools.ps1' -Action RenderPages -PdfPath '<RESOLVED_PDF>' -OutDir 'work\pages' -Pages '<p1>-<p2>'`) rồi đối chiếu từng trang ngay trước khi viết HTML cho cụm đó. Không mở ảnh trang ngoài khoảng này.
4. Ghi `work\chunks\chunk_<XX>_sections.html` (khúc <= 6 trang ghi 1 lần; khúc > 6 trang ghi nối dần, mỗi lần ghi đúng một cụm 3–4 trang ngay sau khi xem ảnh của cụm đó, không gộp nhiều cụm vào một lần ghi): chỉ các khối `<section id="pdf-page-N" class="pdf-page" data-page="N">...</section>` đúng thứ tự từ `start_page` đến `end_page`, cùng `<style>` cục bộ nếu cần.
5. Câu vắt qua ranh giới với khúc trước/sau (`<!-- cont -->` ở đầu trang `start_page` hoặc cuối trang `end_page`): giữ nguyên chỗ ngắt (`</p>` cuối trang trước, `<p style="text-indent: 0;">` đầu trang sau, xóa `<!-- cont -->`); không kéo chữ sang khúc khác.
6. Chỉ báo về 2–3 dòng: `work\chunks\chunk_<XX>_sections.html`, khoảng trang, OK/lỗi. Không dán HTML.
```

---

## 4. Lắp ghép, Auto-QA, Xuất PDF & Tự Dọn `work\` (Bước 4)

Sau khi toàn bộ các `chunk_XX_sections.html` hoàn tất, Agent chính chạy đúng 1 lệnh Bước 4 trong [`SKILL.md`](./SKILL.md):

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File 'tools\html_packager.ps1' -Action EmbedImages -HeadPath 'work\theme_head.html' -PlanPath 'work\chunks\plan.json' -OutHtmlPath 'output\<tên_file_gốc>_layout_vi.html' -PreserveLayout -AlsoPdf -CleanDir 'work'
```

- Công cụ tự lắp ghép các khúc ra `work\draft.html`, tự chuyển (hoist) các khối `<style>` scoped `#pdf-page-N` lên `<head>`, kiểm đủ trang `1..total_pages`, chặn trang bị tụt `> 60%` số từ so với `chunk_XX.md` (severe content drop guard), chạy trọn bộ Auto-QA dưới `-PreserveLayout`, nhúng Base64, xuất song song HTML + PDF vào `output\` và tự dọn sạch `work\`.
- **Sửa lỗi đúng chỗ — KHÔNG sửa `work\draft.html`:** tệp này được lắp ghép lại từ các khúc mỗi lần chạy lệnh trên, nên mọi chỗ sửa trong đó sẽ mất.
  - Lỗi lắp ghép nêu đúng tệp khúc và trang (`chunk_XX_sections.html`, `pdf-page-N`): sửa cục bộ đúng tệp khúc đó.
  - Lỗi Auto-QA không nêu trang: tìm chuỗi bị báo lỗi trong `work\draft.html` (chỉ tìm số dòng và đọc đoạn quanh đó, **không** mở đọc cả tệp) để biết thuộc `pdf-page-N` nào, rồi sửa đúng `chunk_XX_sections.html` chứa trang đó.
  - Lỗi trong `<head>` (cỡ chữ gốc, font, MathJax, CSS chung): sửa ở `work\theme_head.html`.
  - Sửa xong chạy lại đúng lệnh trên. Xong thì trả lời người dùng đúng theo **Quy tắc phản hồi sau khi hoàn tất** ở Bước 4 của [`SKILL.md`](./SKILL.md).
