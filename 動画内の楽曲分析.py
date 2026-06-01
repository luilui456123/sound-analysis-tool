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
import urllib.parse
import locale
from yt_dlp import YoutubeDL
from shazamio import Shazam
import imageio_ffmpeg
from ytmusicapi import YTMusic

# ==============================================================================
# --- 翻訳辞書 (i18n) ---
# ==============================================================================
LANG_DICT = {
    'ja': {
        'app_title': '動画楽曲特定ツール Pro', 'url_label': 'YouTube等の動画URL',
        'mode_1': '① 動画全体から抽出', 'mode_2': '② 指定範囲から抽出',
        'start': '開始:', 'end': '終了:', 'h': '時', 'm': '分', 's': '秒',
        'adv_set': '高度な設定 (オプション)',
        'demucs_chk': 'AI音源分離(Demucs)で実況声やノイズを除去する (※重い処理です)',
        'acr_lbl': 'ACRCloud APIキー (Shazamで失敗した時の予備データベース)',
        'btn_start': '解析を開始する', 'status_wait': '待機中...', 'result_plc': '結果がここに表示されます。',
        'err_url': 'URLを入力してください。', 'err_time': '時間は半角数字で入力してください。',
        'status_proc': '処理中...', 'status_done': '処理完了',
        's1': '1/5: 動画情報を取得中...', 's2': '2/5: 音声をダウンロード中...',
        's3_demucs': '3/5: AIでBGMを抽出中... ', 's3_cut': '3/5: 指定範囲の音声を切り出し中...',
        's4': '4/5: データベースと照合中... ', 's5': '5/5: 解析完了',
        'e_fetch': 'エラー: 音声の取得に失敗しました。', 'e_gen': 'エラー: 音声ファイルの生成に失敗しました。',
        'e_cut': 'エラー: 範囲の切り出しに失敗しました。', 'e_dur': 'エラー: 動画の総再生時間が取得できません。',
        'no_song': '楽曲を特定できませんでした。', 'found_list': '【検出された楽曲一覧】',
        't_title': '🎵 楽曲名:', 't_artist': '👤 アーティスト:', 't_label': '🏢 レーベル:', 't_detect': '検出:',
        'c_safe': '✅ 商用利用可の可能性あり（要規約確認）', 'c_warn': '⚠️ 著作権保護楽曲（商用利用不可の可能性）'
    },
    'en': {
        'app_title': 'Video Music Identifier Pro', 'url_label': 'Video URL (YouTube, etc.)',
        'mode_1': '1. Extract from entire video', 'mode_2': '2. Extract from specified range',
        'start': 'Start:', 'end': 'End:', 'h': 'h', 'm': 'm', 's': 's',
        'adv_set': 'Advanced Settings (Option)',
        'demucs_chk': 'Use AI Audio Separation (Demucs) to remove vocals/noise (Heavy)',
        'acr_lbl': 'ACRCloud API Key (Backup database if Shazam fails)',
        'btn_start': 'Start Analysis', 'status_wait': 'Waiting...', 'result_plc': 'Results will be displayed here.',
        'err_url': 'Please enter a URL.', 'err_time': 'Please enter time in half-width numbers.',
        'status_proc': 'Processing...', 'status_done': 'Analysis Complete',
        's1': '1/5: Fetching video info...', 's2': '2/5: Downloading audio...',
        's3_demucs': '3/5: Extracting BGM with AI... ', 's3_cut': '3/5: Cutting specified audio range...',
        's4': '4/5: Matching with database... ', 's5': '5/5: Analysis complete',
        'e_fetch': 'Error: Failed to fetch audio.', 'e_gen': 'Error: Failed to generate audio file.',
        'e_cut': 'Error: Failed to cut audio range.', 'e_dur': 'Error: Cannot get total video duration.',
        'no_song': 'Could not identify any song.', 'found_list': '[List of Detected Songs]',
        't_title': '🎵 Title:', 't_artist': '👤 Artist:', 't_label': '🏢 Label:', 't_detect': 'Source:',
        'c_safe': '✅ Possible Commercial Use (Check terms)', 'c_warn': '⚠️ Copyrighted (Likely not for commercial use)'
    },
    'zh': {
        'app_title': '视频背景音乐识别工具 Pro', 'url_label': '视频网址 (YouTube等)',
        'mode_1': '① 提取整个视频', 'mode_2': '② 提取指定范围',
        'start': '开始:', 'end': '结束:', 'h': '时', 'm': '分', 's': '秒',
        'adv_set': '高级设置 (可选)',
        'demucs_chk': '使用 AI 音频分离 (Demucs) 去除人声和噪音 (耗时较长)',
        'acr_lbl': 'ACRCloud API 密钥 (Shazam 失败时的备用数据库)',
        'btn_start': '开始分析', 'status_wait': '等待中...', 'result_plc': '结果将显示在这里。',
        'err_url': '请输入网址。', 'err_time': '请使用半角数字输入时间。',
        'status_proc': '处理中...', 'status_done': '处理完成',
        's1': '1/5: 正在获取视频信息...', 's2': '2/5: 正在下载音频...',
        's3_demucs': '3/5: 正在使用 AI 提取背景音乐... ', 's3_cut': '3/5: 正在裁剪指定范围的音频...',
        's4': '4/5: 正在与数据库匹配... ', 's5': '5/5: 分析完成',
        'e_fetch': '错误: 获取音频失败。', 'e_gen': '错误: 生成音频文件失败。',
        'e_cut': '错误: 裁剪音频失败。', 'e_dur': '错误: 无法获取视频总时长。',
        'no_song': '未能识别出任何歌曲。', 'found_list': '【检测到的歌曲列表】',
        't_title': '🎵 歌曲名:', 't_artist': '👤 艺术家:', 't_label': '🏢 唱片公司:', 't_detect': '来源:',
        'c_safe': '✅ 可能支持商用 (请检查条款)', 'c_warn': '⚠️ 受版权保护 (可能不支持商用)'
    },
    'ko': {
        'app_title': '동영상 배경음악 식별 도구 Pro', 'url_label': '동영상 URL (YouTube 등)',
        'mode_1': '① 동영상 전체에서 추출', 'mode_2': '② 지정된 범위에서 추출',
        'start': '시작:', 'end': '종료:', 'h': '시', 'm': '분', 's': '초',
        'adv_set': '고급 설정 (선택)',
        'demucs_chk': 'AI 오디오 분리(Demucs)를 사용하여 보컬/노이즈 제거 (무거운 작업)',
        'acr_lbl': 'ACRCloud API 키 (Shazam 실패 시 백업 데이터베이스)',
        'btn_start': '분석 시작', 'status_wait': '대기 중...', 'result_plc': '결과가 여기에 표시됩니다.',
        'err_url': 'URL을 입력해주세요.', 'err_time': '시간은 반각 숫자로 입력해주세요.',
        'status_proc': '처리 중...', 'status_done': '처리 완료',
        's1': '1/5: 동영상 정보 가져오는 중...', 's2': '2/5: 오디오 다운로드 중...',
        's3_demucs': '3/5: AI로 BGM 추출 중... ', 's3_cut': '3/5: 지정된 범위의 오디오 자르는 중...',
        's4': '4/5: 데이터베이스와 대조 중... ', 's5': '5/5: 분석 완료',
        'e_fetch': '오류: 오디오 가져오기 실패.', 'e_gen': '오류: 오디오 파일 생성 실패.',
        'e_cut': '오류: 오디오 범위 자르기 실패.', 'e_dur': '오류: 동영상 총 길이를 가져올 수 없습니다.',
        'no_song': '노래를 식별할 수 없습니다.', 'found_list': '[감지된 노래 목록]',
        't_title': '🎵 곡명:', 't_artist': '👤 아티스트:', 't_label': '🏢 레이블:', 't_detect': '출처:',
        'c_safe': '✅ 상업적 이용 가능성 있음 (약관 확인)', 'c_warn': '⚠️ 저작권 보호됨 (상업적 이용 불가 가능성)'
    },
    'es': {
        'app_title': 'Identificador de Música de Video Pro', 'url_label': 'URL del video (YouTube, etc.)',
        'mode_1': '1. Extraer del video completo', 'mode_2': '2. Extraer del rango especificado',
        'start': 'Inicio:', 'end': 'Fin:', 'h': 'h', 'm': 'm', 's': 's',
        'adv_set': 'Configuración Avanzada (Opcional)',
        'demucs_chk': 'Usar Separación de Audio AI (Demucs) para eliminar voces/ruido (Pesado)',
        'acr_lbl': 'Clave API de ACRCloud (Base de datos de respaldo si Shazam falla)',
        'btn_start': 'Iniciar Análisis', 'status_wait': 'Esperando...', 'result_plc': 'Los resultados se mostrarán aquí.',
        'err_url': 'Por favor, introduzca una URL.', 'err_time': 'Introduzca el tiempo en números.',
        'status_proc': 'Procesando...', 'status_done': 'Análisis Completo',
        's1': '1/5: Obteniendo info del video...', 's2': '2/5: Descargando audio...',
        's3_demucs': '3/5: Extrayendo BGM con IA... ', 's3_cut': '3/5: Cortando rango de audio...',
        's4': '4/5: Comparando con la base de datos... ', 's5': '5/5: Análisis completo',
        'e_fetch': 'Error: Fallo al obtener audio.', 'e_gen': 'Error: Fallo al generar archivo de audio.',
        'e_cut': 'Error: Fallo al cortar rango de audio.', 'e_dur': 'Error: No se puede obtener la duración.',
        'no_song': 'No se pudo identificar ninguna canción.', 'found_list': '[Lista de Canciones Detectadas]',
        't_title': '🎵 Título:', 't_artist': '👤 Artista:', 't_label': '🏢 Sello:', 't_detect': 'Fuente:',
        'c_safe': '✅ Posible uso comercial (Revisar términos)', 'c_warn': '⚠️ Protegido por derechos de autor'
    },
    'it': {
        'app_title': 'Identificatore Musica Video Pro', 'url_label': 'URL del video (YouTube, ecc.)',
        'mode_1': '1. Estrai dall\'intero video', 'mode_2': '2. Estrai da intervallo specifico',
        'start': 'Inizio:', 'end': 'Fine:', 'h': 'h', 'm': 'm', 's': 's',
        'adv_set': 'Impostazioni Avanzate (Opzionale)',
        'demucs_chk': 'Usa Separazione Audio AI (Demucs) per rimuovere voce/rumore (Pesante)',
        'acr_lbl': 'Chiave API ACRCloud (Database di backup se Shazam fallisce)',
        'btn_start': 'Avvia Analisi', 'status_wait': 'In attesa...', 'result_plc': 'I risultati appariranno qui.',
        'err_url': 'Inserisci un URL.', 'err_time': 'Inserisci il tempo in numeri.',
        'status_proc': 'Elaborazione...', 'status_done': 'Analisi Completata',
        's1': '1/5: Recupero info video...', 's2': '2/5: Download audio in corso...',
        's3_demucs': '3/5: Estrazione BGM con AI... ', 's3_cut': '3/5: Taglio audio in corso...',
        's4': '4/5: Confronto con il database... ', 's5': '5/5: Analisi completata',
        'e_fetch': 'Errore: Impossibile recuperare l\'audio.', 'e_gen': 'Errore: Impossibile creare il file.',
        'e_cut': 'Errore: Impossibile tagliare l\'audio.', 'e_dur': 'Errore: Impossibile ottenere la durata.',
        'no_song': 'Impossibile identificare il brano.', 'found_list': '[Brani Rilevati]',
        't_title': '🎵 Titolo:', 't_artist': '👤 Artista:', 't_label': '🏢 Etichetta:', 't_detect': 'Fonte:',
        'c_safe': '✅ Possibile uso commerciale (Verificare i termini)', 'c_warn': '⚠️ Protetto da copyright'
    },
    'fr': {
        'app_title': 'Identificateur de Musique Vidéo Pro', 'url_label': 'URL de la vidéo (YouTube, etc.)',
        'mode_1': '1. Extraire de toute la vidéo', 'mode_2': '2. Extraire de la plage spécifiée',
        'start': 'Début:', 'end': 'Fin:', 'h': 'h', 'm': 'm', 's': 's',
        'adv_set': 'Paramètres Avancés (Option)',
        'demucs_chk': 'Séparation Audio IA (Demucs) pour supprimer voix/bruit (Lourd)',
        'acr_lbl': 'Clé API ACRCloud (Base de données de secours)',
        'btn_start': 'Démarrer l\'analyse', 'status_wait': 'En attente...', 'result_plc': 'Les résultats s\'afficheront ici.',
        'err_url': 'Veuillez entrer une URL.', 'err_time': 'Veuillez entrer le temps en chiffres.',
        'status_proc': 'Traitement en cours...', 'status_done': 'Analyse Terminée',
        's1': '1/5: Récupération des infos...', 's2': '2/5: Téléchargement de l\'audio...',
        's3_demucs': '3/5: Extraction de la BGM via IA... ', 's3_cut': '3/5: Découpage de l\'audio...',
        's4': '4/5: Correspondance avec la base... ', 's5': '5/5: Analyse terminée',
        'e_fetch': 'Erreur: Échec de récupération.', 'e_gen': 'Erreur: Création du fichier échouée.',
        'e_cut': 'Erreur: Échec du découpage.', 'e_dur': 'Erreur: Impossible d\'obtenir la durée.',
        'no_song': 'Aucune chanson identifiée.', 'found_list': '[Liste des chansons détectées]',
        't_title': '🎵 Titre:', 't_artist': '👤 Artiste:', 't_label': '🏢 Label:', 't_detect': 'Source:',
        'c_safe': '✅ Usage commercial possible (Vérifier les termes)', 'c_warn': '⚠️ Protégé par droits d\'auteur'
    },
    'de': {
        'app_title': 'Video-Musik-Identifikator Pro', 'url_label': 'Video-URL (YouTube usw.)',
        'mode_1': '1. Aus ganzem Video extrahieren', 'mode_2': '2. Aus bestimmtem Bereich',
        'start': 'Start:', 'end': 'Ende:', 'h': 'h', 'm': 'm', 's': 's',
        'adv_set': 'Erweiterte Einstellungen (Option)',
        'demucs_chk': 'KI-Audio-Trennung (Demucs) für Gesang/Geräusche (Aufwendig)',
        'acr_lbl': 'ACRCloud API-Schlüssel (Backup-Datenbank)',
        'btn_start': 'Analyse starten', 'status_wait': 'Warten...', 'result_plc': 'Ergebnisse werden hier angezeigt.',
        'err_url': 'Bitte eine URL eingeben.', 'err_time': 'Bitte Zeit in Zahlen eingeben.',
        'status_proc': 'Verarbeitung...', 'status_done': 'Analyse abgeschlossen',
        's1': '1/5: Video-Info abrufen...', 's2': '2/5: Audio wird heruntergeladen...',
        's3_demucs': '3/5: BGM-Extraktion mit KI... ', 's3_cut': '3/5: Audiobereich zuschneiden...',
        's4': '4/5: Abgleich mit Datenbank... ', 's5': '5/5: Analyse abgeschlossen',
        'e_fetch': 'Fehler: Audioabruf fehlgeschlagen.', 'e_gen': 'Fehler: Dateierstellung fehlgeschlagen.',
        'e_cut': 'Fehler: Audio-Schnitt fehlgeschlagen.', 'e_dur': 'Fehler: Dauer nicht abrufbar.',
        'no_song': 'Es konnte kein Lied identifiziert werden.', 'found_list': '[Erkannte Lieder]',
        't_title': '🎵 Titel:', 't_artist': '👤 Künstler:', 't_label': '🏢 Label:', 't_detect': 'Quelle:',
        'c_safe': '✅ Mögliche kommerzielle Nutzung (AGB prüfen)', 'c_warn': '⚠️ Urheberrechtlich geschützt'
    },
    'pt': {
        'app_title': 'Identificador de Música de Vídeo Pro', 'url_label': 'URL do vídeo (YouTube, etc.)',
        'mode_1': '1. Extrair de todo o vídeo', 'mode_2': '2. Extrair do intervalo',
        'start': 'Início:', 'end': 'Fim:', 'h': 'h', 'm': 'm', 's': 's',
        'adv_set': 'Configurações Avançadas (Opção)',
        'demucs_chk': 'Usar Separação de Áudio IA (Demucs) para remover voz/ruído (Pesado)',
        'acr_lbl': 'Chave API ACRCloud (Banco de dados de backup)',
        'btn_start': 'Iniciar Análise', 'status_wait': 'Aguardando...', 'result_plc': 'Os resultados aparecerão aqui.',
        'err_url': 'Por favor, insira um URL.', 'err_time': 'Insira o tempo em números.',
        'status_proc': 'Processando...', 'status_done': 'Análise Concluída',
        's1': '1/5: Obtendo info do vídeo...', 's2': '2/5: Baixando áudio...',
        's3_demucs': '3/5: Extraindo BGM com IA... ', 's3_cut': '3/5: Cortando intervalo de áudio...',
        's4': '4/5: Correspondendo com o banco... ', 's5': '5/5: Análise concluída',
        'e_fetch': 'Erro: Falha ao obter áudio.', 'e_gen': 'Erro: Falha ao gerar arquivo.',
        'e_cut': 'Erro: Falha ao cortar áudio.', 'e_dur': 'Erro: Não foi possível obter a duração.',
        'no_song': 'Não foi possível identificar a música.', 'found_list': '[Músicas Detectadas]',
        't_title': '🎵 Título:', 't_artist': '👤 Artista:', 't_label': '🏢 Gravadora:', 't_detect': 'Fonte:',
        'c_safe': '✅ Possível uso comercial (Verifique os termos)', 'c_warn': '⚠️ Protegido por direitos autorais'
    }
}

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

def search_youtube_music(query):
    try:
        ytmusic = YTMusic()
        results = ytmusic.search(query, filter="songs", limit=1)
        if results:
            video_id = results[0].get('videoId')
            return f"https://music.youtube.com/watch?v={video_id}"
    except Exception:
        pass
    return ""

def generate_search_links(title, artist):
    query = urllib.parse.quote(f"{title} {artist}")
    spotify = f"https://open.spotify.com/search/{query}"
    audiostock = f"https://audiostock.jp/audio/search?keywords={query}"
    nash = f"https://www.nash.jp/nml/search/result?keyword={query}"
    return spotify, audiostock, nash

def check_commercial_use(label, title, t):
    safe_labels = ["ncs", "nocopyrightsounds", "dova", "epidemic", "audiolibrary", "monstercat"]
    label_lower = str(label).lower()
    title_lower = str(title).lower()
    
    for safe in safe_labels:
        if safe in label_lower or safe in title_lower:
            return t['c_safe']
    return t['c_warn']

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
                label = music.get('label', 'Unknown')
                return {'title': title, 'artist': artist, 'label': label, 'source': 'ACRCloud'}
    except Exception as e:
        print(f"ACRCloud Error: {e}")
    return None

async def identify_song(video_url: str, mode: int, start_sec: int, end_sec: int, 
                        use_demucs: bool, acr_keys: dict, status_callback, t: dict):
    
    audio_file = os.path.join(base_dir, "temp_audio.tmp")
    chunk_file = os.path.join(base_dir, "chunk_audio.wav")
    demucs_out_dir = os.path.join(base_dir, "separated", "htdemucs", "chunk_audio")
    no_vocals_file = os.path.join(demucs_out_dir, "no_vocals.wav")
    
    for f in [audio_file, chunk_file]:
        if os.path.exists(f):
            try: os.remove(f)
            except Exception: pass

    status_callback(t['s1'])
    ydl_opts = {'format': 'bestaudio/best', 'outtmpl': audio_file, 'quiet': True, 'no_warnings': True}
    duration = 0
    
    try:
        with YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(video_url, download=False)
            duration = info.get('duration', 0)
            status_callback(t['s2'])
            ydl.download([video_url])
    except Exception:
        return t['e_fetch']

    if not os.path.exists(audio_file): return t['e_gen']

    shazam = Shazam()
    ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()

    async def analyze_chunk(target_wav, chunk_idx=""):
        if use_demucs:
            status_callback(f"{t['s3_demucs']} {chunk_idx}")
            try:
                cmd = ["demucs", "--two-stems=vocals", "-n", "htdemucs", "-d", "cpu", target_wav]
                subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True, cwd=base_dir)
                if os.path.exists(no_vocals_file):
                    target_wav = no_vocals_file
            except Exception as e:
                print(f"Demucs failed: {e}")

        status_callback(f"{t['s4']} {chunk_idx}")
        result_data = None
        
        try:
            out = await shazam.recognize_song(target_wav)
            if 'track' in out:
                result_data = {
                    'title': out['track']['title'],
                    'artist': out['track']['subtitle'],
                    'label': out['track'].get('hub', {}).get('providers', [{}])[0].get('caption', 'Unknown'),
                    'source': 'Shazam'
                }
        except Exception: pass

        if not result_data and acr_keys['host']:
            result_data = recognize_by_acrcloud(target_wav, acr_keys['host'], acr_keys['key'], acr_keys['secret'])

        if result_data:
            yt_link = search_youtube_music(f"{result_data['title']} {result_data['artist']}")
            copyright_status = check_commercial_use(result_data['label'], result_data['title'], t)
            spotify_link, audiostock_link, nash_link = generate_search_links(result_data['title'], result_data['artist'])
            yt_text = yt_link if yt_link else t['link_fail']
            
            res_str = (f"{t['t_title']} {result_data['title']}\n"
                       f"{t['t_artist']} {result_data['artist']}\n"
                       f"{t['t_label']} {result_data['label']} ({t['t_detect']} {result_data['source']})\n"
                       f"{copyright_status}\n"
                       f"▶️ YouTube: {yt_text}\n"
                       f"🟢 Spotify: {spotify_link}\n"
                       f"🟡 Audiostock: {audiostock_link}\n"
                       f"🔵 Nash Music: {nash_link}\n")
            return res_str, result_data['title']
        return None, None

    if mode == 2:
        target_file = audio_file
        if start_sec > 0 or end_sec > 0:
            status_callback(t['s3_cut'])
            cmd = [ffmpeg_path, "-y"]
            if start_sec > 0: cmd.extend(["-ss", str(start_sec)])
            if end_sec > 0: cmd.extend(["-to", str(end_sec)])
            cmd.extend(["-i", audio_file, "-vn", chunk_file])
            try:
                subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True)
                if os.path.exists(chunk_file): target_file = chunk_file
            except Exception: return t['e_cut']

        res_str, _ = await analyze_chunk(target_file)
        
        for f in [audio_file, chunk_file]:
            if os.path.exists(f):
                try: os.remove(f)
                except Exception: pass
        
        status_callback(t['s5'])
        return res_str if res_str else t['no_song']

    elif mode == 1:
        if duration == 0: return t['e_dur']
        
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
                        found_songs.append(f"【{h:02d}:{m:02d}:{s:02d}】\n{res_str}")
            except Exception: continue
        
        for f in [audio_file, chunk_file]:
            if os.path.exists(f):
                try: os.remove(f)
                except Exception: pass
        
        status_callback(t['s5'])
        return f"{t['found_list']}\n\n" + "\n".join(found_songs) if found_songs else t['no_song']


class SongIdentifierApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Video Music Identifier Pro")
        self.root.geometry("700x750")
        self.root.resizable(False, False)
        
        self.BG_COLOR = "#2b2b2b"
        self.FG_COLOR = "#ffffff"
        self.ENTRY_BG = "#1e1e1e"
        self.ACCENT_COLOR = "#56a8f5"
        
        self.root.configure(bg=self.BG_COLOR)
        
        # --- i18n Setup ---
        self.lang_map = {
            '日本語': 'ja', 'English': 'en', '中文': 'zh', '한국어': 'ko',
            'Español': 'es', 'Italiano': 'it', 'Français': 'fr', 'Deutsch': 'de', 'Português': 'pt'
        }
        
        default_code = 'en'
        try:
            sys_lang, _ = locale.getdefaultlocale()
            if sys_lang:
                for code in ['ja', 'zh', 'ko', 'es', 'it', 'fr', 'de', 'pt']:
                    if sys_lang.startswith(code):
                        default_code = code
                        break
        except Exception:
            pass

        default_name = [k for k, v in self.lang_map.items() if v == default_code][0]
        
        self.lang_var = tk.StringVar(value=default_name)
        self.lang_cb = ttk.Combobox(root, textvariable=self.lang_var, values=list(self.lang_map.keys()), state="readonly", width=12)
        self.lang_cb.place(relx=0.96, rely=0.02, anchor=tk.NE)
        self.lang_cb.bind("<<ComboboxSelected>>", self.change_language)

        # --- UI Components ---
        self.title_label = tk.Label(root, font=("Helvetica", 16, "bold"), bg=self.BG_COLOR, fg=self.FG_COLOR)
        self.title_label.pack(pady=(25, 5))

        self.url_label = tk.Label(root, bg=self.BG_COLOR, fg=self.FG_COLOR)
        self.url_label.pack()
        self.url_entry = tk.Entry(root, width=60, font=("Helvetica", 12), bg=self.ENTRY_BG, fg=self.FG_COLOR, insertbackground=self.FG_COLOR)
        self.url_entry.pack(pady=5)
        
        self.mode_var = tk.IntVar(value=2)
        mode_frame = tk.Frame(root, bg=self.BG_COLOR)
        mode_frame.pack(pady=5)
        self.rb1 = tk.Radiobutton(mode_frame, variable=self.mode_var, value=1, command=self.toggle_mode, bg=self.BG_COLOR, fg=self.FG_COLOR, selectcolor=self.ENTRY_BG)
        self.rb1.grid(row=0, column=0, padx=10)
        self.rb2 = tk.Radiobutton(mode_frame, variable=self.mode_var, value=2, command=self.toggle_mode, bg=self.BG_COLOR, fg=self.FG_COLOR, selectcolor=self.ENTRY_BG)
        self.rb2.grid(row=0, column=1, padx=10)
        
        self.time_frame = tk.Frame(root, bg=self.BG_COLOR)
        self.time_frame.pack(pady=5)
        
        self.lbl_s = tk.Label(self.time_frame, bg=self.BG_COLOR, fg=self.FG_COLOR)
        self.lbl_s.grid(row=0, column=0)
        self.s_h = tk.Entry(self.time_frame, width=3, bg=self.ENTRY_BG, fg=self.FG_COLOR, insertbackground=self.FG_COLOR); self.s_h.grid(row=0, column=1)
        self.lbl_sh = tk.Label(self.time_frame, bg=self.BG_COLOR, fg=self.FG_COLOR); self.lbl_sh.grid(row=0, column=2)
        self.s_m = tk.Entry(self.time_frame, width=3, bg=self.ENTRY_BG, fg=self.FG_COLOR, insertbackground=self.FG_COLOR); self.s_m.grid(row=0, column=3)
        self.lbl_sm = tk.Label(self.time_frame, bg=self.BG_COLOR, fg=self.FG_COLOR); self.lbl_sm.grid(row=0, column=4)
        self.s_s = tk.Entry(self.time_frame, width=3, bg=self.ENTRY_BG, fg=self.FG_COLOR, insertbackground=self.FG_COLOR); self.s_s.grid(row=0, column=5)
        self.lbl_ss = tk.Label(self.time_frame, bg=self.BG_COLOR, fg=self.FG_COLOR); self.lbl_ss.grid(row=0, column=6, padx=(0,15))
        
        self.lbl_e = tk.Label(self.time_frame, bg=self.BG_COLOR, fg=self.FG_COLOR)
        self.lbl_e.grid(row=0, column=7)
        self.e_h = tk.Entry(self.time_frame, width=3, bg=self.ENTRY_BG, fg=self.FG_COLOR, insertbackground=self.FG_COLOR); self.e_h.grid(row=0, column=8)
        self.lbl_eh = tk.Label(self.time_frame, bg=self.BG_COLOR, fg=self.FG_COLOR); self.lbl_eh.grid(row=0, column=9)
        self.e_m = tk.Entry(self.time_frame, width=3, bg=self.ENTRY_BG, fg=self.FG_COLOR, insertbackground=self.FG_COLOR); self.e_m.grid(row=0, column=10)
        self.lbl_em = tk.Label(self.time_frame, bg=self.BG_COLOR, fg=self.FG_COLOR); self.lbl_em.grid(row=0, column=11)
        self.e_s = tk.Entry(self.time_frame, width=3, bg=self.ENTRY_BG, fg=self.FG_COLOR, insertbackground=self.FG_COLOR); self.e_s.grid(row=0, column=12)
        self.lbl_es = tk.Label(self.time_frame, bg=self.BG_COLOR, fg=self.FG_COLOR); self.lbl_es.grid(row=0, column=13)

        self.adv_frame = tk.LabelFrame(root, bg=self.BG_COLOR, fg=self.ACCENT_COLOR, padx=10, pady=5)
        self.adv_frame.pack(pady=10, fill=tk.X, padx=30)
        
        self.demucs_var = tk.BooleanVar(value=False)
        self.chk_demucs = tk.Checkbutton(self.adv_frame, variable=self.demucs_var, bg=self.BG_COLOR, fg=self.FG_COLOR, selectcolor=self.ENTRY_BG)
        self.chk_demucs.pack(anchor=tk.W)
        
        self.lbl_acr = tk.Label(self.adv_frame, bg=self.BG_COLOR, fg=self.FG_COLOR)
        self.lbl_acr.pack(anchor=tk.W, pady=(5,0))
        
        key_frame = tk.Frame(self.adv_frame, bg=self.BG_COLOR)
        key_frame.pack(fill=tk.X)
        tk.Label(key_frame, text="Host:", bg=self.BG_COLOR, fg=self.FG_COLOR).grid(row=0, column=0, sticky=tk.E)
        self.acr_host = tk.Entry(key_frame, width=15, bg=self.ENTRY_BG, fg=self.FG_COLOR, insertbackground=self.FG_COLOR); self.acr_host.grid(row=0, column=1, padx=2)
        tk.Label(key_frame, text="Key:", bg=self.BG_COLOR, fg=self.FG_COLOR).grid(row=0, column=2, sticky=tk.E)
        self.acr_key = tk.Entry(key_frame, width=15, bg=self.ENTRY_BG, fg=self.FG_COLOR, insertbackground=self.FG_COLOR); self.acr_key.grid(row=0, column=3, padx=2)
        tk.Label(key_frame, text="Secret:", bg=self.BG_COLOR, fg=self.FG_COLOR).grid(row=0, column=4, sticky=tk.E)
        self.acr_secret = tk.Entry(key_frame, width=15, bg=self.ENTRY_BG, fg=self.FG_COLOR, insertbackground=self.FG_COLOR, show="*"); self.acr_secret.grid(row=0, column=5, padx=2)

        self.start_button = tk.Button(root, command=self.start_analysis, width=20, height=2, highlightbackground=self.BG_COLOR)
        self.start_button.pack(pady=10)
        
        self.result_label = tk.Label(root, font=("Helvetica", 12, "bold"), bg=self.BG_COLOR, fg=self.ACCENT_COLOR)
        self.result_label.pack(pady=5)

        self.result_text = tk.Text(root, height=13, width=65, font=("Helvetica", 11), bg=self.ENTRY_BG, fg=self.FG_COLOR, borderwidth=1, relief=tk.SOLID)
        self.result_text.pack(pady=5)
        self.result_text.config(state=tk.DISABLED)

        self.update_ui_texts()
        self.toggle_mode()

    def get_t(self):
        return LANG_DICT[self.lang_map[self.lang_var.get()]]

    def change_language(self, event=None):
        self.update_ui_texts()

    def update_ui_texts(self):
        t = self.get_t()
        self.root.title(t['app_title'])
        self.title_label.config(text=t['app_title'])
        self.url_label.config(text=t['url_label'])
        self.rb1.config(text=t['mode_1'])
        self.rb2.config(text=t['mode_2'])
        
        self.lbl_s.config(text=t['start'])
        self.lbl_e.config(text=t['end'])
        self.lbl_sh.config(text=t['h']); self.lbl_eh.config(text=t['h'])
        self.lbl_sm.config(text=t['m']); self.lbl_em.config(text=t['m'])
        self.lbl_ss.config(text=t['s']); self.lbl_es.config(text=t['s'])
        
        self.adv_frame.config(text=t['adv_set'])
        self.chk_demucs.config(text=t['demucs_chk'])
        self.lbl_acr.config(text=t['acr_lbl'])
        self.start_button.config(text=t['btn_start'])
        
        if self.result_label.cget("text") in [v['status_wait'] for v in LANG_DICT.values()] or self.result_label.cget("text") == "":
            self.result_label.config(text=t['status_wait'])
            
        current_text = self.result_text.get("1.0", tk.END).strip()
        if current_text in [v['result_plc'] for v in LANG_DICT.values()] or current_text == "":
            self.set_result_text(t['result_plc'])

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
        t = self.get_t()
        self.root.after(0, lambda: self.result_label.config(text=t['status_done']))
        self.root.after(0, lambda: self.set_result_text(result))
        self.root.after(0, lambda: self.start_button.config(state=tk.NORMAL))

    def run_analysis_thread(self, url, mode, start_sec, end_sec, use_demucs, acr_keys, t):
        result = asyncio.run(identify_song(url, mode, start_sec, end_sec, use_demucs, acr_keys, self.update_status, t))
        self.on_analysis_complete(result)

    def start_analysis(self):
        t = self.get_t()
        url = self.url_entry.get().strip()
        mode = self.mode_var.get()
        if not url:
            messagebox.showwarning("Error", t['err_url'])
            return
            
        start_sec, end_sec = 0, 0
        if mode == 2:
            start_sec = get_total_seconds(self.s_h.get(), self.s_m.get(), self.s_s.get())
            end_sec = get_total_seconds(self.e_h.get(), self.e_m.get(), self.e_s.get())
            if start_sec == -1 or end_sec == -1:
                messagebox.showwarning("Error", t['err_time'])
                return

        use_demucs = self.demucs_var.get()
        acr_keys = {
            'host': self.acr_host.get().strip(),
            'key': self.acr_key.get().strip(),
            'secret': self.acr_secret.get().strip()
        }

        self.start_button.config(state=tk.DISABLED)
        self.set_result_text(t['status_proc'])
        thread = threading.Thread(target=self.run_analysis_thread, args=(url, mode, start_sec, end_sec, use_demucs, acr_keys, t))
        thread.daemon = True
        thread.start()

if __name__ == "__main__":
    root = tk.Tk()
    app = SongIdentifierApp(root)
    root.mainloop()