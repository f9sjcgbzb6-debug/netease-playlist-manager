import time
import requests

# ================= 配置区域 =================
try:
    from config import (
        API_BASE,
        PLAYLIST_ID,
        MUSIC_U,
        BATCH_SIZE,
        DRY_RUN,
    )
except ImportError:
    raise RuntimeError("请先将 config.example.py 复制为 config.py 并填入你的配置信息！")
# ===========================================

session = requests.Session()
session.cookies.set("MUSIC_U", MUSIC_U)


def get_songs_to_delete(playlist_id):
    """获取歌单详情，区分灰色无版权歌曲与正常歌曲"""
    url = f"{API_BASE}/playlist/detail"
    resp = session.get(url, params={"id": playlist_id, "timestamp": int(time.time() * 1000)})
    data = resp.json()

    if data.get("code") != 200:
        raise RuntimeError(f"获取歌单详情失败: {data}")

    # 构建歌曲 ID 到歌名的映射（方便预览）
    tracks_map = {str(t["id"]): t["name"] for t in data["playlist"].get("tracks", [])}
    privileges = data.get("privileges", [])

    grey_songs = []
    normal_songs = []

    for priv in privileges:
        song_id = str(priv["id"])
        song_name = tracks_map.get(song_id, f"未知歌名({song_id})")
        # st < 0 代表版权下架/变灰不可播放
        if priv.get("st", 0) < 0:
            grey_songs.append((song_id, song_name))
        else:
            normal_songs.append((song_id, song_name))

    return grey_songs, normal_songs


def delete_tracks_from_playlist(pid, song_ids):
    """分批从歌单中删除指定歌曲"""
    url = f"{API_BASE}/playlist/tracks"
    total = len(song_ids)

    for i in range(0, total, BATCH_SIZE):
        batch = song_ids[i:i + BATCH_SIZE]
        params = {
            "op": "del",
            "pid": pid,
            "tracks": ",".join(batch),
            "timestamp": int(time.time() * 1000)
        }
        resp = session.get(url, params=params)
        data = resp.json()

        body_code = data.get("body", {}).get("code", data.get("code"))
        if body_code == 200:
            print(f"    已删除 {min(i + BATCH_SIZE, total)} / {total} 首")
        else:
            print(f"    [!] 批次删除异常: {data}")

        time.sleep(1.5)


def main():
    grey_songs, normal_songs = get_songs_to_delete(PLAYLIST_ID)

    print(f"扫描完成：")
    print(f"  - 灰色无版权歌曲（将保留）：{len(grey_songs)} 首")
    print(f"  - 正常有版权歌曲（待删除）：{len(normal_songs)} 首")

    if grey_songs:
        print("\n即将保留的灰色歌曲示例（前 10 首）：")
        for sid, name in grey_songs[:10]:
            print(f"  * {name} (ID: {sid})")

    if not normal_songs:
        print("\n没有需要删除的正常歌曲，程序结束。")
        return

    if DRY_RUN:
        print("\n[当前为 DRY_RUN 预览模式，未执行实际删除]")
        print("确认以上统计符合预期后，请将脚本中的 DRY_RUN 改为 False 再运行。")
        return

    print("\n开始批量删除正常歌曲...")
    delete_ids = [sid for sid, _ in normal_songs]
    delete_tracks_from_playlist(PLAYLIST_ID, delete_ids)
    print("\n清理完成！原歌单现在仅保留灰色无版权歌曲。")


if __name__ == "__main__":
    main()