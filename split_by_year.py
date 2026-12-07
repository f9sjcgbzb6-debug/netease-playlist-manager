import time
from collections import defaultdict
from datetime import datetime
import requests

# ================= 配置区域 =================
try:
    from config import (
        API_BASE,
        PLAYLIST_ID,
        MUSIC_U,
        PLAYLIST_PREFIX,
        IS_PRIVATE,
        BATCH_SIZE,
    )
except ImportError:
    raise RuntimeError("请先将 config.example.py 复制为 config.py 并填入你的配置信息！")
# ===========================================

session = requests.Session()
# 设置登录态 Cookie
session.cookies.set("MUSIC_U", MUSIC_U)


def get_playlist_tracks_by_year(playlist_id):
    """获取歌单所有歌曲 ID 及加入时间，并按年份分组"""
    url = f"{API_BASE}/playlist/detail"
    resp = session.get(url, params={"id": playlist_id, "timestamp": int(time.time() * 1000)})
    data = resp.json()

    if data.get("code") != 200:
        raise RuntimeError(f"获取歌单详情失败: {data}")

    track_ids_info = data["playlist"].get("trackIds", [])
    print(f"成功读取原歌单《{data['playlist']['name']}》，共 {len(track_ids_info)} 首歌曲。")

    year_groups = defaultdict(list)
    for item in track_ids_info:
        song_id = str(item["id"])
        added_at_ms = item.get("at", 0)  # 毫秒级 Unix 时间戳
        if added_at_ms > 0:
            year = str(datetime.fromtimestamp(added_at_ms / 1000).year)
        else:
            year = "未知年份"
        year_groups[year].append(song_id)

    return year_groups


def create_playlist(name, private=False):
    """创建新歌单并返回新歌单 ID"""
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
    """分批将歌曲添加到指定歌单"""
    url = f"{API_BASE}/playlist/tracks"
    # 注意：原 trackIds 默认按添加时间倒序（最新在前），
    # 反转列表后再依次添加，可使新歌单保持与原歌单一致的时间顺序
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

        # 接口在 status=200 或 body.code=200 时表示成功
        body_code = data.get("body", {}).get("code", data.get("code"))
        if body_code == 200:
            print(f"    已添加 {min(i + BATCH_SIZE, total)} / {total} 首")
        else:
            print(f"    [!] 批次添加异常: {data}")

        # 每次请求间隔 1.5 秒，避免触发网易云频率限制
        time.sleep(1.5)


def main():
    year_groups = get_playlist_tracks_by_year(PLAYLIST_ID)

    # 按年份升序依次处理
    for year in sorted(year_groups.keys()):
        songs = year_groups[year]
        new_name = f"{PLAYLIST_PREFIX}{year}"
        print(f"\n正在处理 {year} 年的歌曲（共 {len(songs)} 首）...")
        new_pid = create_playlist(new_name, private=IS_PRIVATE)
        time.sleep(1)
        add_tracks_to_playlist(new_pid, songs)

    print("\n全部年份歌单拆分完成！")


if __name__ == "__main__":
    main()