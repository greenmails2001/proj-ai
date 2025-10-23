# Hướng dẫn Commit cho proj-ai Repository

## Tổng quan

Tài liệu này hướng dẫn quy trình commit và quản lý code cho repository **proj-ai** (fork của open-webui), được clone tại `/u01/apps/n9/sources/webui-source/`.

## Repository Info

- **GitHub**: https://github.com/greenmails2001/proj-ai
- **Upstream**: https://github.com/open-webui/open-webui
- **Local Path**: `/u01/apps/n9/sources/webui-source/`

## Branch Strategy

### Branches chính:

1. **`main`** - Sync với upstream open-webui
   - Chứa code gốc từ open-webui/open-webui
   - Chỉ update khi pull từ upstream
   - KHÔNG commit customizations vào branch này

2. **`custom`** - Custom modifications
   - Chứa tất cả customizations cho project
   - Là branch chính để development
   - Được merge/rebase từ main khi cần update upstream

## Quy trình Commit

### Bước 1: Chuẩn bị

```bash
# Di chuyển vào thư mục proj-ai
cd /u01/apps/n9/sources/webui-source

# Kiểm tra branch hiện tại
git branch

# Chuyển sang branch custom (nếu chưa)
git checkout custom
```

### Bước 2: Quản lý Backup Files

**QUAN TRỌNG**: Các file backup KHÔNG nên commit lên repo

```bash
# Move các file backup vào thư mục bk/ (nếu có)
# Thư mục bk/ đã được gitignore, sẽ không bị track

# Ví dụ:
mv *.bk bk/
mv *.backup bk/
mv Dockerfile.*.bk* bk/
mv package*.bk* bk/
```

**Lưu ý**:
- Thư mục `/u01/apps/n9/sources/bk/` dùng để lưu backup lớn, KHÔNG push lên repo
- File `.gitignore` đã được config để exclude:
  - `bk/` directory
  - `*.bk`, `*.bk.*`, `*.backup` files

### Bước 3: Review Changes

```bash
# Xem tất cả thay đổi
git status

# Xem chi tiết modifications
git diff

# Xem staged changes
git diff --staged
```

### Bước 4: Stage Changes

```bash
# Stage tất cả thay đổi (cẩn thận với untracked files)
git add -A

# Hoặc stage selective
git add src/
git add package.json
git add .gitignore

# Kiểm tra lại
git status
```

### Bước 5: Commit

**Format commit message chuẩn:**

```bash
git commit -m "$(cat <<'EOF'
<Title: Summary của changes trong 1 dòng>

<Body: Chi tiết về changes>
- Point 1
- Point 2
- Point 3

<Optional: Impact/Breaking changes>

🤖 Generated with [Claude Code](https://claude.com/claude-code)

Co-Authored-By: Claude <noreply@anthropic.com>
EOF
)"
```

**Ví dụ commit message:**

```bash
git commit -m "$(cat <<'EOF'
Custom WebUI modifications and development setup

- Update .gitignore to exclude backup files and bk/ directory
- Add custom Dockerfile.dev variants for different Node versions
- Remove static assets (icons, favicons, images) - now served from custom volume
- Add ThreeBackground.svelte component for 3D background effects
- Add Integrations settings component
- Modify authentication page, layout, and various admin settings
- Update dependencies in package.json and package-lock.json
- Add development scripts and utilities

These customizations enable:
- Custom branding and UI theming
- Integration with n8n workflows
- Development workflow improvements
- Static asset management via Docker volumes

🤖 Generated with [Claude Code](https://claude.com/claude-code)

Co-Authored-By: Claude <noreply@anthropic.com>
EOF
)"
```

### Bước 6: Verify Commit

```bash
# Xem commit vừa tạo
git log --oneline -1

# Xem chi tiết commit
git show HEAD

# Xem tất cả files trong commit
git show --name-only HEAD
```

## Push lên GitHub

### Chuẩn bị Push

```bash
# Kiểm tra remote
git remote -v

# Expected output:
# origin    https://github.com/greenmails2001/proj-ai.git (fetch)
# origin    https://github.com/greenmails2001/proj-ai.git (push)
# upstream  https://github.com/open-webui/open-webui.git (fetch)
# upstream  https://github.com/open-webui/open-webui.git (push)
```

### Push với HTTPS (cần Personal Access Token)

```bash
# Push branch custom lên remote
git push origin custom

# Nếu là lần đầu push branch custom
git push -u origin custom
```

**Authentication**:
- Username: `greenmails2001`
- Password: Nhập **GitHub Personal Access Token** (PAT)

**Tạo PAT nếu chưa có**:
1. Vào https://github.com/settings/tokens
2. Click "Generate new token (classic)"
3. Chọn scope: `repo` (full control)
4. Copy token và dùng làm password

### Push với SSH (Nếu đã setup)

```bash
# Đổi remote URL sang SSH
git remote set-url origin git@github.com:greenmails2001/proj-ai.git

# Push
git push origin custom

# Hoặc push và set upstream
git push -u origin custom
```

**Lưu ý**: SSH cần có key đã được add vào GitHub account

## Update từ Upstream

### Sync main branch với upstream

```bash
# Checkout main branch
git checkout main

# Pull từ upstream
git pull upstream main

# Push main lên fork của mình
git push origin main
```

### Merge upstream changes vào custom branch

```bash
# Checkout custom branch
git checkout custom

# Merge main vào custom
git merge main

# Hoặc rebase custom lên main (cẩn thận với conflicts)
git rebase main

# Giải quyết conflicts nếu có
# ...

# Push changes
git push origin custom
```

## Common Tasks

### Kiểm tra unpushed commits

```bash
# Xem commits local chưa push
git log origin/custom..HEAD --oneline

# Hoặc
git log origin/custom..custom --oneline
```

### Tạo branch mới từ custom

```bash
# Tạo feature branch từ custom
git checkout custom
git checkout -b feature/my-new-feature

# Làm việc và commit
git add .
git commit -m "Add new feature"

# Push feature branch
git push -u origin feature/my-new-feature
```

### Stash changes tạm thời

```bash
# Lưu changes tạm thời
git stash push -m "WIP: working on feature X"

# List stashes
git stash list

# Apply stash
git stash apply stash@{0}

# Drop stash
git stash drop stash@{0}
```

### Xóa branch không cần thiết

```bash
# Xóa local branch (safe delete)
git branch -d branch-name

# Force delete
git branch -D branch-name

# Xóa remote branch
git push origin --delete branch-name
```

## File Structure

### Files nên commit:

✅ **Source code**:
- `src/**/*.svelte`
- `src/**/*.ts`
- `backend/**/*.py`
- `package.json`, `package-lock.json`

✅ **Configuration**:
- `.gitignore`
- `Dockerfile.dev` (main version)
- `vite.config.ts`
- `tailwind.config.js`

✅ **Documentation**:
- `README.md`
- `docs/**/*.md`

✅ **Scripts**:
- `scripts/**/*.sh`

### Files KHÔNG nên commit:

❌ **Backup files**:
- `*.bk`, `*.bk.*`, `*.backup`
- `*.old`, `*.org`
- Dockerfile.dev.bk*
- package*.bk*

❌ **Large directories**:
- `bk/` (local backups)
- `node_modules/`
- `build/`, `dist/`

❌ **Environment files**:
- `.env` (chỉ commit `.env.example`)

❌ **Generated files**:
- `*.log`
- `.cache/`

## Best Practices

### 1. Commit Messages

- **Dòng đầu**: Summary ngắn gọn (< 72 chars)
- **Body**: Chi tiết changes, tại sao thay đổi
- **Footer**: Breaking changes, references

### 2. Commit Frequency

- Commit thường xuyên với atomic changes
- Mỗi commit nên đại diện cho một logical unit of work
- KHÔNG commit quá nhiều changes cùng lúc

### 3. Branch Management

- Luôn làm việc trên `custom` branch, KHÔNG trên `main`
- `main` chỉ dùng để sync với upstream
- Tạo feature branches khi làm tính năng lớn

### 4. Before Commit

- ✅ Review tất cả changes với `git diff`
- ✅ Test code locally
- ✅ Remove debug code, console.log
- ✅ Check không commit secrets/credentials
- ✅ Ensure backup files đã move vào bk/

### 5. After Commit

- ✅ Verify commit với `git show HEAD`
- ✅ Test build sau khi commit
- ✅ Push lên GitHub để backup

## Troubleshooting

### Commit nhầm file

```bash
# Uncommit nhưng giữ changes
git reset --soft HEAD~1

# Unstage file cụ thể
git restore --staged <file>

# Commit lại
git add <correct-files>
git commit -m "message"
```

### Push bị reject

```bash
# Pull changes từ remote trước
git pull origin custom

# Hoặc pull với rebase
git pull --rebase origin custom

# Giải quyết conflicts nếu có
# Sau đó push
git push origin custom
```

### Merge conflicts

```bash
# Khi merge bị conflict
git status  # Xem conflicted files

# Edit files để resolve conflicts
# Tìm markers: <<<<<<<, =======, >>>>>>>

# Sau khi resolve
git add <resolved-files>
git commit  # Hoặc git merge --continue
```

## Security Notes

### KHÔNG commit:

🚫 API keys, tokens, passwords
🚫 `.env` files (chỉ commit `.env.example`)
🚫 Database credentials
🚫 Private certificates/keys
🚫 Personal information

### Nếu commit nhầm secrets:

```bash
# Remove file khỏi history (NGUY HIỂM!)
git filter-branch --force --index-filter \
  "git rm --cached --ignore-unmatch <file-path>" \
  --prune-empty --tag-name-filter cat -- --all

# Force push (sau khi backup!)
git push origin --force --all

# Tốt hơn: Rotate/revoke secrets ngay lập tức
```

## Integration với n9 Repo

### Quan hệ giữa n9 và proj-ai:

```
n9 repo (https://github.com/greenmails2001/n9)
├── custom/webui-custom/        ← Customization layer (patches, scripts, docs)
│   ├── components/             ← Custom Svelte components
│   ├── scripts/                ← Installation scripts
│   ├── docs/                   ← Patch documentation
│   └── README.md
├── sources/webui-source/       ← proj-ai repo (NOT tracked by n9)
│   └── .git/                   ← Separate git repository
└── docker-compose.yml          ← References both repos

proj-ai repo (https://github.com/greenmails2001/proj-ai)
├── src/                        ← Full WebUI source code
├── backend/                    ← Backend Python code
├── docs/                       ← This documentation
└── [Full open-webui codebase]
```

### Workflow:

1. **Customizations được thiết kế** → Lưu vào `n9/custom/webui-custom/`
2. **Customizations được implement** → Commit vào `proj-ai/custom` branch
3. **Scripts apply customizations** → Từ `n9/custom/webui-custom/scripts/`

## Links

- **proj-ai GitHub**: https://github.com/greenmails2001/proj-ai
- **n9 GitHub**: https://github.com/greenmails2001/n9
- **Upstream open-webui**: https://github.com/open-webui/open-webui
- **GitHub PAT**: https://github.com/settings/tokens

---

**Last Updated**: 2025-10-23
**Maintained by**: N9 Stack Team
