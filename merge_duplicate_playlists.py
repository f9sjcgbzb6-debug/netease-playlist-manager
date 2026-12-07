import time
from collections import defaultdict
import requests

try:
    from config import API_BASE, MUSIC_U, BATCH_SIZE, DRY_RUN
except ImportError:
    raise RuntimeError("请先确保 config.py 存在并配置了 API_BASE 和 MUSIC_U！")

session = requests.Session()
session.cookies.set("MUSIC_U", MUSIC_U)

# 只合并以该前缀开头的歌单（留空字符串 "" 则检查你创建的所有同名歌单）
TARGET_PREFIX = "年度歌单-"


def get_my_created_playlists():
    """获取当前登录账号自己创建的所有歌单"""
    # 先获取当前用户 UID
    status_resp = session.get(f"{API_BASE}/login/status", params={"timestamp": int(time.time() * 1000)})
    status_data = status_resp.json()
    uid = status_data.get("data", {}).get("profile", {}).get("userId")
    if not uid:
        raise RuntimeError(f"获取用户信息失败，请检查 MUSIC_U 是否有效: {status_data}")

    # 获取用户歌单列表
    pl_resp = session.get(f"{API_BASE}/user/playlist", params={"uid": uid, "limit": 1000, "timestamp": int(time.time() * 1000)})
    pl_data = pl_resp.json()
    if pl_data.get("code") != 200:
        raise RuntimeError(f"获取歌单列表失败: {pl_data}")

    # 仅筛选自己创建的歌单（排除收藏的他人歌单和默认“我喜欢的音乐”）
    created = []
    for pl in pl_data.get("playlist", []):
        if pl.get("userId") == uid and pl.get("specialType") != 5:
            if not TARGET_PREFIX or pl["name"].startswith(TARGET_PREFIX):
                created.append(pl)
    return created


def get_playlist_track_ids(pid):
    """获取指定歌单内的所有歌曲 ID 列表"""
    resp = session.get(f"{API_BASE}/playlist/detail", params={"id": pid, "timestamp": int(time.time() * 1000)})
    data = resp.json()
    if data.get("code") != 200:
        raise RuntimeError(f"获取歌单 {pid} 详情失败: {data}")
    return [str(item["id"]) for item in data["playlist"].get("trackIds", [])]


def add_tracks(pid, song_ids):
    """分批添加歌曲到主歌单"""
    ordered_ids = list(reversed(song_ids))
    for i in range(0, len(ordered_ids), BATCH_SIZE):
        batch = ordered_ids[i:i + BATCH_SIZE]
        session.get(f"{API_BASE}/playlist/tracks", params={
            "op": "add",
            "pid": pid,
            "tracks": ",".join(batch),
            "timestamp": int(time.time() * 1000)
        })
        time.sleep(1.5)


def delete_playlist(pid):
    """删除多余的重复歌单"""
    resp = session.get(f"{API_BASE}/playlist/delete", params={"id": pid, "timestamp": int(time.time() * 1000)})
    return resp.json().get("code") == 200


def main():
    playlists = get_my_created_playlists()
    groups = defaultdict(list)
    for pl in playlists:
        groups[pl["name"]].append(pl)

    # 筛选出数量 >= 2 的同名歌单
    duplicates = {name: pls for name, pls in groups.items() if len(pls) > 1}

    if not duplicates:
        print("没有发现重复的同名歌单，无需合并。")
        return

    print(f"共发现 {len(duplicates)} 组重复歌单：\n")
    for name, pls in sorted(duplicates.items()):
        # 按歌曲数量降序排列，保留歌曲最多的作为主歌单
        pls_sorted = sorted(pls, key=lambda x: x.get("trackCount", 0), reverse=True)
        main_pl = pls_sorted[0]
        extra_pls = pls_sorted[1:]

        print(f"【{name}】")
        print(f"  -> 保留主歌单：ID {main_pl['id']}（当前 {main_pl['trackCount']} 首）")
        for ep in extra_pls:
            print(f"  -> 待合并并删除：ID {ep['id']}（当前 {ep['trackCount']} 首）")

        if DRY_RUN:
            continue

        # 执行实际合并
        main_tracks = set(get_playlist_track_ids(main_pl["id"]))
        tracks_to_add = []
        for ep in extra_pls:
            ep_tracks = get_playlist_track_ids(ep["id"])
            for tid in ep_tracks:
                if tid not in main_tracks:
                    tracks_to_add.append(tid)
                    main_tracks.add(tid)

        if tracks_to_add:
            print(f"     正在将 {len(tracks_to_add)} 首不重复歌曲导入主歌单...")
            add_tracks(main_pl["id"], tracks_to_add)

        for ep in extra_pls:
            if delete_playlist(ep["id"]):
                print(f"     已删除多余歌单 ID: {ep['id']}")
            else:
                print(f"     [!] 删除歌单 ID: {ep['id']} 失败，请手动删除")
            time.sleep(1)

    if DRY_RUN:
        print("\n[当前为 DRY_RUN 预览模式，未执行任何修改]")
        print("确认以上合并方案无误后，请将 config.py 中的 DRY_RUN 改为 False 再运行。")
    else:
        print("\n全部同名歌单合并完成！")


if __name__ == "__main__":
    main()