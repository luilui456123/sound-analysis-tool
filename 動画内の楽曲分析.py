import os
import shutil
import subprocess
import tkinter as tk
from tkinter import messagebox, ttk
import asyncio
import threading
import math
import time
import hmac
import hashlib
import base64
import requests
from yt_dlp import YoutubeDL
from shazamio import Shazam
import imageio_ffmpeg
from ytmusicapi import YTMusic

# ==============================================================================
# --- 環境変数の強制上書き処理 ---
base_dir = os.path.dirname(os.path.abspath(__file__))
local_bin = os.path.join(base_dir, "local_bin")
os.makedirs(local_bin, exist_ok=True)
ffmpeg_symlink = os.path.join(local_bin, "ffmpeg")
ffmpeg_exe_win = os.path.join(local_bin, "ffmpeg.exe")

if os.name == 'nt':
    if not os.path.exists(ffmpeg_exe_win):
        try: shutil.copy(imageio_ffmpeg.get_ffmpeg_exe(), ffmpeg_exe_win)
        except Exception: pass
else:
    if not os.path.exists(ffmpeg_symlink):
        try:
            shutil.copy(imageio_ffmpeg.get_ffmpeg_exe(), ffmpeg_symlink)
            os.chmod(ffmpeg_symlink, 0o755)
        except Exception: pass

os.environ["PATH"] = local_bin + os.pathsep + os.environ.get("PATH", "")
# ==============================================================================

def get_total_seconds(h_str, m_str, s_str):
    try:
        return (int(h_str) if h_str.strip() else 0) * 3600 + \
               (int(m_str) if m_str.strip() else 0) * 60 + \
               (int(s_str) if s_str.strip() else 0)
    except ValueError:
        return -1

# YouTube Music 検索連携
def search_youtube_music(query):
    try:
        ytmusic = YTMusic()
        results = ytmusic.search(query, filter="songs", limit=1)
        if results:
            video_id = results[0].get('videoId')
            return f"https://music.youtube.com/watch?v={video_id}"
    except Exception:
        pass
    return "リンク取得失敗"

# 商用利用（著作権）の推測判定
def check_commercial_use(label, title):
    safe_labels = ["ncs", "nocopyrightsounds", "dova", "epidemic", "audiolibrary", "monstercat"]
    label_lower = str(label).lower()
    title_lower = str(title).lower()
    
    for safe in safe_labels:
        if safe in label_lower or safe in title_lower:
            return "✅ 商用利用可の可能性あり（要規約確認 / 例: NCS等）"
    return "⚠️ 著作権保護楽曲（商用利用不可・YouTube Content ID対象）"

# ACRCloud API 連携
def recognize_by_acrcloud(file_path, host, access_key, access_secret):
    requrl = f"https://{host}/v1/identify"
    http_method = "POST"
    http_uri = "/v1/identify"
    data_type = "audio"
    signature_version = "1"
    timestamp = str(int(time.time()))
    
    string_to_sign = '\n'.join([http_method, http_uri, access_key, data_type, signature_version, timestamp])
    sign = base64.b64encode(hmac.new(access_secret.encode('ascii'), string_to_sign.encode('ascii'), digestmod=hashlib.sha1).digest()).decode('ascii')

    try:
        with open(file_path, 'rb') as f:
            files = {'sample': f}
            data = {
                'access_key': access_key,
                'sample_bytes': os.path.getsize(file_path),
                'timestamp': timestamp,
                'signature': sign,
                'data_type': data_type,
                'signature_version': signature_version
            }
            r = requests.post(requrl, files=files, data=data, timeout=10)
            res = r.json()
            if res.get('status', {}).get('msg') == 'Success':
                music = res['metadata']['music'][0]
                title = music.get('title', '')
                artist = ", ".join([a.get('name', '') for a in music.get('artists', [])])
                label = music.get('label', '不明')
                return {'title': title, 'artist': artist, 'label': label, 'source': 'ACRCloud'}
    except Exception as e:
        print(f"ACRCloud Error: {e}")
    return None

async def identify_song(video_url: str, mode: int, start_sec: int, end_sec: int, 
                        use_demucs: bool, acr_keys: dict, status_callback):
    
    audio_file = os.path.join(base_dir, "temp_audio.tmp")
    chunk_file = os.path.join(base_dir, "chunk_audio.wav")
    demucs_out_dir = os.path.join(base_dir, "separated", "htdemucs", "chunk_audio")
    no_vocals_file = os.path.join(demucs_out_dir, "no_vocals.wav")
    
    for f in [audio_file, chunk_file]:
        if os.path.exists(f):
            try: os.remove(f)
            except Exception: pass

    status_callback("1/5: 動画情報を取得中...")
    ydl_opts = {'format': 'bestaudio/best', 'outtmpl': audio_file, 'quiet': True, 'no_warnings': True}
    duration = 0
    
    try:
        with YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(video_url, download=False)
            duration = info.get('duration', 0)
            status_callback("2/5: 動画の音声をダウンロード中...")
            ydl.download([video_url])
    except Exception as e:
        return f"エラー: 音声の取得に失敗しました。"

    if not os.path.exists(audio_file): return "エラー: 音声ファイルの生成に失敗しました。"

    shazam = Shazam()
    ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()

    async def analyze_chunk(target_wav, chunk_idx=""):
        # AI音源分離 (Demucs) の適用
        if use_demucs:
            status_callback(f"3/5: AIでBGMを抽出中... {chunk_idx} (重い処理です)")
            try:
                # CPUで処理。-d cpuを指定してエラー回避
                cmd = ["demucs", "--two-stems=vocals", "-n", "htdemucs", "-d", "cpu", target_wav]
                subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True, cwd=base_dir)
                if os.path.exists(no_vocals_file):
                    target_wav = no_vocals_file
            except Exception as e:
                print(f"Demucs failed: {e}") # 失敗時は元のWAVのまま進む

        status_callback(f"4/5: 楽曲データベースと照合中... {chunk_idx}")
        result_data = None
        
        # 1. Shazamで検索
        try:
            out = await shazam.recognize_song(target_wav)
            if 'track' in out:
                result_data = {
                    'title': out['track']['title'],
                    'artist': out['track']['subtitle'],
                    'label': out['track'].get('hub', {}).get('providers', [{}])[0].get('caption', '不明'),
                    'source': 'Shazam'
                }
        except Exception: pass

        # 2. Shazamでダメなら ACRCloud で検索 (キーがあれば)
        if not result_data and acr_keys['host']:
            result_data = recognize_by_acrcloud(target_wav, acr_keys['host'], acr_keys['key'], acr_keys['secret'])

        if result_data:
            yt_link = search_youtube_music(f"{result_data['title']} {result_data['artist']}")
            copyright_status = check_commercial_use(result_data['label'], result_data['title'])
            
            res_str = (f"🎵 楽曲名: {result_data['title']}\n"
                       f"👤 アーティスト: {result_data['artist']}\n"
                       f"🏢 レーベル: {result_data['label']} (検出: {result_data['source']})\n"
                       f"{copyright_status}\n"
                       f"▶️ YouTube: {yt_link}\n")
            return res_str, result_data['title']
        return None, None

    # ==========================================================================
    # モード2: 指定範囲の解析
    # ==========================================================================
    if mode == 2:
        target_file = audio_file
        if start_sec > 0 or end_sec > 0:
            status_callback("3/5: 指定された範囲の音声を切り出し中...")
            cmd = [ffmpeg_path, "-y"]
            if start_sec > 0: cmd.extend(["-ss", str(start_sec)])
            if end_sec > 0: cmd.extend(["-to", str(end_sec)])
            cmd.extend(["-i", audio_file, "-vn", chunk_file])
            try:
                subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True)
                if os.path.exists(chunk_file): target_file = chunk_file
            except Exception: return "エラー: 範囲の切り出しに失敗しました。"

        res_str, _ = await analyze_chunk(target_file)
        
        # クリーンアップ
        for f in [audio_file, chunk_file]:
            if os.path.exists(f):
                try: os.remove(f)
                except Exception: pass
        
        status_callback("5/5: 解析完了")
        return res_str if res_str else "楽曲を特定できませんでした。"

    # ==========================================================================
    # モード1: チャンク解析（全楽曲抽出）
    # ==========================================================================
    elif mode == 1:
        if duration == 0: return "エラー: 動画の総再生時間が取得できません。"
        
        CHUNK_INTERVAL = 30
        total_chunks = math.ceil(duration / CHUNK_INTERVAL)
        found_songs = []
        seen_titles = set()

        for i in range(total_chunks):
            offset = i * CHUNK_INTERVAL
            cmd = [ffmpeg_path, "-y", "-ss", str(offset), "-t", "15", "-i", audio_file, "-vn", chunk_file]
            try:
                subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
                if os.path.exists(chunk_file):
                    res_str, title = await analyze_chunk(chunk_file, f"[{i+1}/{total_chunks}]")
                    if res_str and title not in seen_titles:
                        seen_titles.add(title)
                        m, s = divmod(offset, 60); h, m = divmod(m, 60)
                        found_songs.append(f"【{h:02d}:{m:02d}:{s:02d}付近】\n{res_str}")
            except Exception: continue
        
        for f in [audio_file, chunk_file]:
            if os.path.exists(f):
                try: os.remove(f)
                except Exception: pass
        
        status_callback("5/5: 解析完了")
        return "【検出された楽曲一覧】\n\n" + "\n".join(found_songs) if found_songs else "動画内に楽曲を特定できませんでした。"

class SongIdentifierApp:
    def __init__(self, root):
        self.root = root
        self.root.title("動画楽曲特定ツール Pro")
        self.root.geometry("650x700")
        self.root.resizable(False, False)
        
        self.BG_COLOR = "#2b2b2b"
        self.FG_COLOR = "#ffffff"
        self.ENTRY_BG = "#1e1e1e"
        self.ACCENT_COLOR = "#56a8f5"
        self.WARN_COLOR = "#f5a623"
        
        self.root.configure(bg=self.BG_COLOR)
        
        # --- UI構成 ---
        self.title_label = tk.Label(root, text="動画楽曲特定ツール Pro", font=("Helvetica", 16, "bold"), bg=self.BG_COLOR, fg=self.FG_COLOR)
        self.title_label.pack(pady=(15, 5))

        # URL入力
        tk.Label(root, text="YouTube等の動画URL", bg=self.BG_COLOR, fg=self.FG_COLOR).pack()
        self.url_entry = tk.Entry(root, width=60, font=("Helvetica", 12), bg=self.ENTRY_BG, fg=self.FG_COLOR, insertbackground=self.FG_COLOR)
        self.url_entry.pack(pady=5)
        
        # モード選択
        self.mode_var = tk.IntVar(value=2)
        mode_frame = tk.Frame(root, bg=self.BG_COLOR)
        mode_frame.pack(pady=5)
        tk.Radiobutton(mode_frame, text="① 動画全体から抽出", variable=self.mode_var, value=1, command=self.toggle_mode, bg=self.BG_COLOR, fg=self.FG_COLOR, selectcolor=self.ENTRY_BG).grid(row=0, column=0, padx=10)
        tk.Radiobutton(mode_frame, text="② 指定範囲から抽出", variable=self.mode_var, value=2, command=self.toggle_mode, bg=self.BG_COLOR, fg=self.FG_COLOR, selectcolor=self.ENTRY_BG).grid(row=0, column=1, padx=10)
        
        # 時間指定
        self.time_frame = tk.Frame(root, bg=self.BG_COLOR)
        self.time_frame.pack(pady=5)
        tk.Label(self.time_frame, text="開始:", bg=self.BG_COLOR, fg=self.FG_COLOR).grid(row=0, column=0)
        self.s_h = tk.Entry(self.time_frame, width=3, bg=self.ENTRY_BG, fg=self.FG_COLOR, insertbackground=self.FG_COLOR); self.s_h.grid(row=0, column=1)
        tk.Label(self.time_frame, text="時", bg=self.BG_COLOR, fg=self.FG_COLOR).grid(row=0, column=2)
        self.s_m = tk.Entry(self.time_frame, width=3, bg=self.ENTRY_BG, fg=self.FG_COLOR, insertbackground=self.FG_COLOR); self.s_m.grid(row=0, column=3)
        tk.Label(self.time_frame, text="分", bg=self.BG_COLOR, fg=self.FG_COLOR).grid(row=0, column=4)
        self.s_s = tk.Entry(self.time_frame, width=3, bg=self.ENTRY_BG, fg=self.FG_COLOR, insertbackground=self.FG_COLOR); self.s_s.grid(row=0, column=5)
        tk.Label(self.time_frame, text="秒", bg=self.BG_COLOR, fg=self.FG_COLOR).grid(row=0, column=6, padx=(0,15))
        
        tk.Label(self.time_frame, text="終了:", bg=self.BG_COLOR, fg=self.FG_COLOR).grid(row=0, column=7)
        self.e_h = tk.Entry(self.time_frame, width=3, bg=self.ENTRY_BG, fg=self.FG_COLOR, insertbackground=self.FG_COLOR); self.e_h.grid(row=0, column=8)
        tk.Label(self.time_frame, text="時", bg=self.BG_COLOR, fg=self.FG_COLOR).grid(row=0, column=9)
        self.e_m = tk.Entry(self.time_frame, width=3, bg=self.ENTRY_BG, fg=self.FG_COLOR, insertbackground=self.FG_COLOR); self.e_m.grid(row=0, column=10)
        tk.Label(self.time_frame, text="分", bg=self.BG_COLOR, fg=self.FG_COLOR).grid(row=0, column=11)
        self.e_s = tk.Entry(self.time_frame, width=3, bg=self.ENTRY_BG, fg=self.FG_COLOR, insertbackground=self.FG_COLOR); self.e_s.grid(row=0, column=12)
        tk.Label(self.time_frame, text="秒", bg=self.BG_COLOR, fg=self.FG_COLOR).grid(row=0, column=13)

        # 高度な設定フレーム
        adv_frame = tk.LabelFrame(root, text="高度な設定 (オプション)", bg=self.BG_COLOR, fg=self.ACCENT_COLOR, padx=10, pady=5)
        adv_frame.pack(pady=10, fill=tk.X, padx=30)
        
        self.demucs_var = tk.BooleanVar(value=False)
        tk.Checkbutton(adv_frame, text="AI音源分離(Demucs)で実況声やノイズを除去する (※処理が非常に重くなります)", 
                       variable=self.demucs_var, bg=self.BG_COLOR, fg=self.FG_COLOR, selectcolor=self.ENTRY_BG).pack(anchor=tk.W)
        
        tk.Label(adv_frame, text="ACRCloud APIキー (Shazamで失敗した時の予備データベース)", bg=self.BG_COLOR, fg=self.FG_COLOR).pack(anchor=tk.W, pady=(5,0))
        
        key_frame = tk.Frame(adv_frame, bg=self.BG_COLOR)
        key_frame.pack(fill=tk.X)
        tk.Label(key_frame, text="Host:", bg=self.BG_COLOR, fg=self.FG_COLOR).grid(row=0, column=0, sticky=tk.E)
        self.acr_host = tk.Entry(key_frame, width=15, bg=self.ENTRY_BG, fg=self.FG_COLOR, insertbackground=self.FG_COLOR); self.acr_host.grid(row=0, column=1, padx=2)
        tk.Label(key_frame, text="Key:", bg=self.BG_COLOR, fg=self.FG_COLOR).grid(row=0, column=2, sticky=tk.E)
        self.acr_key = tk.Entry(key_frame, width=15, bg=self.ENTRY_BG, fg=self.FG_COLOR, insertbackground=self.FG_COLOR); self.acr_key.grid(row=0, column=3, padx=2)
        tk.Label(key_frame, text="Secret:", bg=self.BG_COLOR, fg=self.FG_COLOR).grid(row=0, column=4, sticky=tk.E)
        self.acr_secret = tk.Entry(key_frame, width=15, bg=self.ENTRY_BG, fg=self.FG_COLOR, insertbackground=self.FG_COLOR, show="*"); self.acr_secret.grid(row=0, column=5, padx=2)

        self.start_button = tk.Button(root, text="解析を開始する", command=self.start_analysis, width=20, height=2, highlightbackground=self.BG_COLOR)
        self.start_button.pack(pady=10)
        
        self.result_label = tk.Label(root, text="待機中...", font=("Helvetica", 12, "bold"), bg=self.BG_COLOR, fg=self.ACCENT_COLOR)
        self.result_label.pack(pady=5)

        self.result_text = tk.Text(root, height=10, width=65, font=("Helvetica", 11), bg=self.ENTRY_BG, fg=self.FG_COLOR, borderwidth=1, relief=tk.SOLID)
        self.result_text.pack(pady=5)
        self.result_text.insert(tk.END, "結果がここに表示されます。")
        self.result_text.config(state=tk.DISABLED)

        self.toggle_mode()

    def toggle_mode(self):
        state = tk.NORMAL if self.mode_var.get() == 2 else tk.DISABLED
        for entry in [self.s_h, self.s_m, self.s_s, self.e_h, self.e_m, self.e_s]:
            entry.config(state=state)

    def set_result_text(self, text):
        self.result_text.config(state=tk.NORMAL)
        self.result_text.delete("1.0", tk.END)
        self.result_text.insert(tk.END, text)
        self.result_text.config(state=tk.DISABLED)

    def update_status(self, message):
        self.root.after(0, lambda: self.result_label.config(text=message))

    def on_analysis_complete(self, result):
        self.root.after(0, lambda: self.result_label.config(text="処理完了"))
        self.root.after(0, lambda: self.set_result_text(result))
        self.root.after(0, lambda: self.start_button.config(state=tk.NORMAL))

    def run_analysis_thread(self, url, mode, start_sec, end_sec, use_demucs, acr_keys):
        result = asyncio.run(identify_song(url, mode, start_sec, end_sec, use_demucs, acr_keys, self.update_status))
        self.on_analysis_complete(result)

    def start_analysis(self):
        url = self.url_entry.get().strip()
        mode = self.mode_var.get()
        if not url:
            messagebox.showwarning("エラー", "URLを入力してください。")
            return
            
        start_sec, end_sec = 0, 0
        if mode == 2:
            start_sec = get_total_seconds(self.s_h.get(), self.s_m.get(), self.s_s.get())
            end_sec = get_total_seconds(self.e_h.get(), self.e_m.get(), self.e_s.get())
            if start_sec == -1 or end_sec == -1:
                messagebox.showwarning("エラー", "時間は半角数字で入力してください。")
                return

        use_demucs = self.demucs_var.get()
        acr_keys = {
            'host': self.acr_host.get().strip(),
            'key': self.acr_key.get().strip(),
            'secret': self.acr_secret.get().strip()
        }

        self.start_button.config(state=tk.DISABLED)
        self.set_result_text("処理中...")
        thread = threading.Thread(target=self.run_analysis_thread, args=(url, mode, start_sec, end_sec, use_demucs, acr_keys))
        thread.daemon = True
        thread.start()

if __name__ == "__main__":
    root = tk.Tk()
    app = SongIdentifierApp(root)
    root.mainloop()