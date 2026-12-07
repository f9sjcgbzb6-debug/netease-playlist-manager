# 复制本文件并重命名为 config.py，然后填入你的真实信息

API_BASE = "http://localhost:3000"
PLAYLIST_ID = "你的目标歌单ID"
MUSIC_U = "你的MUSIC_U_Cookie值"

# 拆分歌单相关配置
PLAYLIST_PREFIX = "年度歌单-"
IS_PRIVATE = False  # True 为隐私歌单，False 为公开歌单

# 清理脚本安全开关（True 为预览模式，False 为正式删除）
DRY_RUN = True
BATCH_SIZE = 50

# 按语种拆分相关配置
LANG_PLAYLIST_PREFIX = "语种歌单-"