#!/bin/bash
# ============================================================
# 爱马仕存档系统 v3 — 精简、可验证、双盘容灾
# ============================================================
# 设计原则：
#   1. 只备份不可重建的核心数据（~4MB），排除源码/venv/日志/缓存
#   2. 每份存档必须可验证（tar完整性 + 关键文件存在性）
#   3. 双盘容灾：本地court_archive + 勾盘court_storage
#   4. 保留最近5份（约20MB），够用不浪费
#
# 恢复方法：
#   tar -xzf hermes_backup_YYYYMMDD_HHMMSS.tar.gz -C /home/simon/
#   然后重新安装 hermes-agent（git clone + pip install）
#
# 用法：
#   ./hermes_archive_v3.sh          # 执行备份
#   ./hermes_archive_v3.sh verify   # 验证所有备份
#   ./hermes_archive_v3.sh restore  # 打印恢复指南
# ============================================================

set -uo pipefail

SRC="/home/simon/.hermes"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
FILENAME="hermes_backup_${TIMESTAMP}.tar.gz"

# 双盘目标
DEST_LOCAL="/mnt/court_archive/hermes_backups"
DEST_REMOTE="/mnt/hdd/hermes_backup/hermes_backups"

MAX_BACKUPS=5

# ============================================================
# 验证函数
# ============================================================
verify_backup() {
    local filepath="$1"
    local basename=$(basename "$filepath")
    
    echo "[VERIFY] 检查 $basename ..."
    
    # 1. tar完整性
    if ! tar -tzf "$filepath" >/dev/null 2>&1; then
        echo "[VERIFY] ❌ tar文件损坏: $filepath"
        return 1
    fi
    echo "[VERIFY] ✓ tar完整性通过"
    
    # 2. 关键文件存在性（用变量+字符串匹配，避免管道SIGPIPE问题）
    local missing=0
    local listing
    listing=$(tar -tzf "$filepath" 2>/dev/null || true)
    local key_files=".hermes/config.yaml .hermes/auth.json .hermes/.env .hermes/memories/MEMORY.md .hermes/memories/USER.md"
    for f in $key_files; do
        if [[ "$listing" != *"$f"* ]]; then
            echo "[VERIFY] ❌ 缺失关键文件: $f"
            missing=$((missing + 1))
        fi
    done
    
    if [ $missing -gt 0 ]; then
        echo "[VERIFY] ❌ 缺失 $missing 个关键文件，此备份不可用于恢复"
        return 1
    fi
    echo "[VERIFY] ✓ 所有关键文件存在"
    
    # 3. 文件大小合理性（核心数据至少10KB）
    local size=$(stat -c%s "$filepath" 2>/dev/null || echo 0)
    if [ "$size" -lt 10240 ]; then
        echo "[VERIFY] ⚠ 备份仅 $size 字节，可能不完整"
        return 1
    fi
    echo "[VERIFY] ✓ 文件大小合理 ($(( size / 1024 ))KB)"
    
    # 4. 统计内容
    local file_count=$(tar -tzf "$filepath" 2>/dev/null | wc -l)
    echo "[VERIFY] ✓ 包含 $file_count 个文件/目录"
    
    echo "[VERIFY] ✅ 备份验证通过: $basename"
    return 0
}

# ============================================================
# 创建备份
# ============================================================
do_backup() {
    echo "[BACKUP] ========== 开始备份 $(date -Iseconds) =========="
    
    mkdir -p "$DEST_LOCAL"
    
    # 直接打包，不用数组避免展开问题
    # 只包含不可重建的核心数据
    tar -czf "${DEST_LOCAL}/${FILENAME}" \
        -C /home/simon \
        --ignore-failed-read \
        --exclude='*/__pycache__' \
        --exclude='*.pyc' \
        --exclude='*.pyo' \
        --exclude='*.log' \
        --exclude='*/logs/*' \
        --exclude='*/cache/*' \
        --exclude='*/audio_cache/*' \
        --exclude='*.db-wal' \
        --exclude='*.db-shm' \
        --exclude='*.tar.gz' \
        --exclude='*.pack' \
        --exclude='*.idx' \
        --exclude='*.swp' \
        --exclude='*.swo' \
        .hermes/config.yaml \
        .hermes/auth.json \
        .hermes/.env \
        .hermes/.hermes_history \
        .hermes/.skills_prompt_snapshot.json \
        .hermes/channel_directory.json \
        .hermes/CLAUDE.md \
        .hermes/SOUL.md \
        .hermes/memories \
        .hermes/skills \
        .hermes/sessions \
        .hermes/dugong \
        .hermes/scripts \
        .hermes/multi_agent/agents \
        .hermes/multi_agent/messages \
        .hermes/cron \
        .hermes/task_trees \
        .hermes/projects \
        .hermes/sync \
        .hermes/plugins \
        .hermes/checkpoints \
        .hermes/sandboxes \
        .hermes/local_patches \
        .hermes/hermes-agent/gateway \
        .hermes/hermes-agent/platforms \
        .hermes/hermes-agent/builtin_hooks \
        2>/dev/null
    
    # 检查是否生成
    if [ ! -f "${DEST_LOCAL}/${FILENAME}" ]; then
        echo "[BACKUP] ❌ 备份文件未生成"
        exit 1
    fi
    
    local size=$(du -h "${DEST_LOCAL}/${FILENAME}" | cut -f1)
    echo "[BACKUP] ✓ 本地备份完成: ${FILENAME} (${size})"
    
    # 验证
    if ! verify_backup "${DEST_LOCAL}/${FILENAME}"; then
        echo "[BACKUP] ❌ 验证失败，删除无效备份"
        rm -f "${DEST_LOCAL}/${FILENAME}"
        exit 1
    fi
    
    # 同步到勾盘
    sync_to_remote "${DEST_LOCAL}/${FILENAME}"
    
    # 清理旧备份
    cleanup_old "$DEST_LOCAL"
    cleanup_old "$DEST_REMOTE"
    
    echo "[BACKUP] ========== 备份完成 $(date -Iseconds) =========="
}

# ============================================================
# 同步到勾盘
# ============================================================
sync_to_remote() {
    local src_file="$1"
    local basename=$(basename "$src_file")
    
    # 检查HDD是否可用（autofs需要先访问触发挂载）
    ls /mnt/hdd/ >/dev/null 2>&1 || true
    sleep 1
    if [ ! -d /mnt/hdd/hermes_backup ] && ! mkdir -p /mnt/hdd/hermes_backup/hermes_backups 2>/dev/null; then
        echo "[SYNC] ⚠ HDD不可用，跳过同步"
        return 0
    fi
    
    mkdir -p "$DEST_REMOTE"
    
    # 复制文件
    cp -f "$src_file" "${DEST_REMOTE}/${basename}"
    
    # 验证勾盘副本（MD5对比）
    if [ -f "${DEST_REMOTE}/${basename}" ]; then
        local local_md5=$(md5sum "$src_file" | cut -d' ' -f1)
        local remote_md5=$(md5sum "${DEST_REMOTE}/${basename}" 2>/dev/null | cut -d' ' -f1)
        if [ "$local_md5" = "$remote_md5" ]; then
            echo "[SYNC] ✓ 勾盘同步完成并验证一致 (MD5: ${local_md5:0:8}...)"
        else
            echo "[SYNC] ❌ 勾盘MD5不一致，重试"
            cp -f "$src_file" "${DEST_REMOTE}/${basename}"
            local_md5=$(md5sum "$src_file" | cut -d' ' -f1)
            remote_md5=$(md5sum "${DEST_REMOTE}/${basename}" 2>/dev/null | cut -d' ' -f1)
            if [ "$local_md5" = "$remote_md5" ]; then
                echo "[SYNC] ✓ 重试成功"
            else
                echo "[SYNC] ❌ 重试仍不一致，请检查勾盘"
            fi
        fi
    else
        echo "[SYNC] ⚠ 勾盘同步失败"
    fi
}

# ============================================================
# 清理旧备份
# ============================================================
cleanup_old() {
    local dest="$1"
    if [ ! -d "$dest" ]; then
        return 0
    fi
    
    cd "$dest"
    local total=$(ls hermes_backup_*.tar.gz 2>/dev/null | wc -l)
    if [ "$total" -gt "$MAX_BACKUPS" ]; then
        ls -t hermes_backup_*.tar.gz 2>/dev/null | tail -n +$((MAX_BACKUPS + 1)) | xargs -r rm -f
        local removed=$((total - MAX_BACKUPS))
        echo "[CLEAN] 清理 ${dest}: 删除 ${removed} 份旧备份，保留 ${MAX_BACKUPS} 份"
    else
        echo "[CLEAN] ${dest}: 当前 ${total} 份，无需清理"
    fi
}

# ============================================================
# 验证所有备份
# ============================================================
do_verify() {
    echo "[VERIFY] ========== 验证所有备份 =========="
    
    local all_ok=true
    
    for dest in "$DEST_LOCAL" "$DEST_REMOTE"; do
        if [ ! -d "$dest" ]; then
            echo "[VERIFY] ⚠ 目录不存在: $dest"
            continue
        fi
        
        echo ""
        echo "--- $dest ---"
        local latest=$(ls -t "$dest"/hermes_backup_*.tar.gz 2>/dev/null | head -1)
        if [ -z "$latest" ]; then
            echo "[VERIFY] ⚠ 无备份文件"
            continue
        fi
        
        if ! verify_backup "$latest"; then
            all_ok=false
        fi
    done
    
    echo ""
    if $all_ok; then
        echo "[VERIFY] ✅ 所有备份验证通过"
    else
        echo "[VERIFY] ❌ 存在无效备份，请检查"
    fi
}

# ============================================================
# 恢复指南
# ============================================================
do_restore() {
    local latest=$(ls -t "$DEST_LOCAL"/hermes_backup_*.tar.gz 2>/dev/null | head -1)
    if [ -z "$latest" ]; then
        latest=$(ls -t "$DEST_REMOTE"/hermes_backup_*.tar.gz 2>/dev/null | head -1)
    fi
    
    if [ -z "$latest" ]; then
        echo "[RESTORE] ❌ 未找到任何备份文件"
        exit 1
    fi
    
    echo "============================================"
    echo "  爱马仕系统恢复指南"
    echo "============================================"
    echo ""
    echo "最新备份: $latest"
    echo "备份时间: $(echo $latest | grep -oP '\d{8}_\d{6}')"
    echo ""
    echo "恢复步骤:"
    echo "  1. 停止 Hermes Gateway"
    echo "     pkill -f hermes-gateway"
    echo ""
    echo "  2. 备份当前损坏的目录（可选）"
    echo "     mv /home/simon/.hermes /home/simon/.hermes.broken"
    echo ""
    echo "  3. 解压备份"
    echo "     mkdir -p /home/simon/.hermes"
    echo "     tar -xzf $latest -C /home/simon/"
    echo ""
    echo "  4. 重新安装 hermes-agent（源码不在备份中）"
    echo "     cd /home/simon/.hermes"
    echo "     git clone https://github.com/nousresearch/hermes-agent.git"
    echo "     cd hermes-agent && pip install -e ."
    echo ""
    echo "  5. 重启 Gateway"
    echo "     hermes gateway start"
    echo ""
    echo "  6. 验证恢复"
    echo "     hermes status"
    echo "============================================"
}

# ============================================================
# 主入口
# ============================================================
case "${1:-backup}" in
    backup)
        do_backup
        ;;
    verify)
        do_verify
        ;;
    restore)
        do_restore
        ;;
    *)
        echo "用法: $0 {backup|verify|restore}"
        exit 1
        ;;
esac
