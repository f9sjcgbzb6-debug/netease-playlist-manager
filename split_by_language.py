import re
import time
from collections import defaultdict
import requests

try:
    from config import (
        API_BASE,
        PLAYLIST_ID,
        MUSIC_U,
        IS_PRIVATE,
        BATCH_SIZE,
        LANG_PLAYLIST_PREFIX,
    )
except ImportError:
    raise RuntimeError("请先将 config.example.py 复制为 config.py 并填入你的配置信息！")

session = requests.Session()
session.cookies.set("MUSIC_U", MUSIC_U)

# 粤语高频特有字集合
CANTONESE_CHARS = set("嘅咗喺啲佢乜咩咁唔係嗰嚟睇諗搵冇晒哋喺度點解邊個仲要")
# 闽南语/台语及常见其他方言高频特征词
OTHER_DIALECT_KEYWORDS = [
    "闽南语", "台语", "客家话", "四川话", "重庆话", "粤语" # 粤语单独优先判断
    "上海话", "吴语", "东北话", "陕西话", "长沙话", "方言版",
    "啥物", "按怎", "毋甘", "阮的", "伊的", "甲你", "拢是", "麦搁", "恰想也是你"
]


def clean_lyric(raw_lyric):
    """去除时间轴和作词作曲等元数据行，保留纯歌词文本"""
    lines = []
    for line in raw_lyric.splitlines():
        # 去掉 [00:12.34] 时间标签
        text = re.sub(r"\[\d{2}:\d{2}(?:\.\d+)?\]", "", line).strip()
        if not text:
            continue
        # 过滤常见的元数据说明行
        if re.match(r"^(作词|作曲|编曲|制作人|混音|母带|录音|监制|出品|Lyricist|Composer)\s*[:：]", text, re.I):
            continue
        lines.append(text)
    return "\n".join(lines)


def detect_language(song_name, album_name, lyric_text):
    """综合歌名、专辑名与纯歌词判定语种（中文细分国语/粤语/其他方言）"""
    meta_text = f"{song_name} {album_name}"
    combined_text = f"{meta_text}\n{lyric_text}"

    # 1. 显式标签优先判断
    if re.search(r"(粤语|粵語)", meta_text):
        return "中文-粤语"
    if re.search(r"(闽南语|台语|客家话|四川话|重庆话|上海话|吴语|东北话|方言)", meta_text):
        return "中文-其他方言"

    # 2. 字符集统计（基于纯歌词；若无歌词则退回使用歌名+专辑名）
    target_text = lyric_text if len(lyric_text) >= 15 else meta_text
    if not target_text.strip():
        return "纯音乐或未知"

    hiragana_katakana = len(re.findall(r"[\u3040-\u30ff]", target_text))
    hangul = len(re.findall(r"[\uac00-\ud7af]", target_text))
    cjk_han = len(re.findall(r"[\u4e00-\u9fff]", target_text))
    latin = len(re.findall(r"[a-zA-Z]", target_text))

    # 日语判定（假名出现一定次数即判定为日语，避免汉字干扰）
    if hiragana_katakana >= 3:
        return "日语"

    # 韩语判定
    if hangul >= 3:
        return "韩语"

    # 中文及方言细分判定
    if cjk_han >= 5 and cjk_han >= latin * 0.4:
        # 统计粤语特征字出现次数
        canto_hits = sum(1 for ch in target_text if ch in CANTONESE_CHARS)
        # 统计特征字出现种类（防止单一语气词如“唔”在国语歌中偶发误判）
        canto_unique = len({ch for ch in target_text if ch in CANTONESE_CHARS})
        if canto_hits >= 4 and canto_unique >= 2:
            return "中文-粤语"

        # 检查其他方言关键词（排除“粤语”）
        dialect_words = [w for w in OTHER_DIALECT_KEYWORDS if w != "粤语"]
        dialect_hits = sum(target_text.count(w) for w in dialect_words)
        if dialect_hits >= 2:
            return "中文-其他方言"

        return "中文-国语"

    # 欧美/英语判定
    if latin >= 10:
        return "英语及欧美"

    return "纯音乐或未知"


def get_song_lyric(song_id):
    """获取单首歌曲歌词"""
    url = f"{API_BASE}/lyric"
    try:
        resp = session.get(url, params={"id": song_id}, timeout=10)
        data = resp.json()
        raw_lrc = data.get("lrc", {}).get("lyric", "")
        return clean_lyric(raw_lrc)
    except Exception:
        return ""


def get_playlist_tracks_by_language(playlist_id):
    """获取歌单所有歌曲并按语种分组"""
    url = f"{API_BASE}/playlist/detail"
    resp = session.get(url, params={"id": playlist_id, "timestamp": int(time.time() * 1000)})
    data = resp.json()

    if data.get("code") != 200:
        raise RuntimeError(f"获取歌单详情失败: {data}")

    track_ids = [str(item["id"]) for item in data["playlist"].get("trackIds", [])]
    total = len(track_ids)
    print(f"成功读取原歌单《{data['playlist']['name']}》，共 {total} 首歌曲，开始逐首识别语种...")

    # 批量获取歌曲详情（歌名、专辑名）
    tracks_meta = {}
    for i in range(0, total, 200):
        batch_ids = ",".join(track_ids[i:i + 200])
        detail_resp = session.get(f"{API_BASE}/song/detail", params={"ids": batch_ids})
        detail_data = detail_resp.json()
        for song in detail_data.get("songs", []):
            tracks_meta[str(song["id"])] = {
                "name": song.get("name", ""),
                "album": song.get("al", {}).get("name", "")
            }

    lang_groups = defaultdict(list)
    for idx, sid in enumerate(track_ids, 1):
        meta = tracks_meta.get(sid, {"name": "", "album": ""})
        lyric = get_song_lyric(sid)
        lang = detect_language(meta["name"], meta["album"], lyric)
        lang_groups[lang].append(sid)

        if idx % 20 == 0 or idx == total:
            print(f"  识别进度: {idx} / {total} (最近一首: 《{meta['name']}》 -> {lang})")
        # 歌词接口请求适当延时，防止触发风控
        time.sleep(0.35)

    return lang_groups


def create_playlist(name, private=False):
    url = f"{API_BASE}/playlist/create"
    params = {
        "name": name,
        "privacy": 10 if private else 0,
        "timestamp": int(time.time() * 1000)
    }
    resp = session.get(url, params=params)
    data = resp.json()
    if data.get("code") != 200:
        raise RuntimeError(f"创建歌单《{name}》失败: {data}")
    new_pid = data["id"]
    print(f"[+] 已创建歌单《{name}》 (ID: {new_pid})")
    return new_pid


def add_tracks_to_playlist(pid, song_ids):
    url = f"{API_BASE}/playlist/tracks"
    ordered_ids = list(reversed(song_ids))
    total = len(ordered_ids)

    for i in range(0, total, BATCH_SIZE):
        batch = ordered_ids[i:i + BATCH_SIZE]
        params = {
            "op": "add",
            "pid": pid,
            "tracks": ",".join(batch),
            "timestamp": int(time.time() * 1000)
        }
        resp = session.get(url, params=params)
        data = resp.json()
        body_code = data.get("body", {}).get("code", data.get("code"))
        if body_code == 200:
            print(f"    已添加 {min(i + BATCH_SIZE, total)} / {total} 首")
        else:
            print(f"    [!] 批次添加异常: {data}")
        time.sleep(1.5)


def main():
    lang_groups = get_playlist_tracks_by_language(PLAYLIST_ID)

    print("\n语种识别统计结果：")
    for lang, songs in lang_groups.items():
        print(f"  - {lang}: {len(songs)} 首")

    for lang, songs in lang_groups.items():
        if not songs:
            continue
        new_name = f"{LANG_PLAYLIST_PREFIX}{lang}"
        print(f"\n正在创建并导入【{lang}】（共 {len(songs)} 首）...")
        new_pid = create_playlist(new_name, private=IS_PRIVATE)
        time.sleep(1)
        add_tracks_to_playlist(new_pid, songs)

    print("\n全部语种歌单拆分完成！")


if __name__ == "__main__":
    main()