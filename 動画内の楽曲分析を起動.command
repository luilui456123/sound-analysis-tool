#!/bin/bash
cd "$(dirname "$0")"

# 1. 安定版Python 3.11のパスを直接指定して環境を構築する
PYTHON311=$(which python3.11)
if [ -z "$PYTHON311" ]; then
    echo "【エラー】Python 3.11が見つかりません。'brew install python@3.11' を実行してください。"
    read -p "Enterキーを押して終了します..."
    exit 1
fi

# 2. 仮想環境が3.14で作られていたら問答無用で削除
if [ -d "venv" ]; then
    VENV_VER=$(./venv/bin/python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
    if [ "$VENV_VER" != "3.11" ]; then
        echo "【警告】不適合なPythonバージョン ($VENV_VER) を検知。リセットします..."
        rm -rf venv
    fi
fi

# 3. 仮想環境の構築
if [ ! -d "venv" ]; then
    echo "Python 3.11 で環境を再構築中..."
    "$PYTHON311" -m venv venv
fi

# 4. Rust環境を最新にアップデート
echo "Rustコンパイラを更新しています..."
export PATH="$HOME/.cargo/bin:$PATH"
rustup update

source venv/bin/activate

echo "ライブラリをインストール中..."
# 明示的にpython3.11の実行ファイルからpipを呼び出す
./venv/bin/python3 -m pip install yt-dlp shazamio imageio-ffmpeg requests ytmusicapi demucs torchaudio

echo "========================================="
echo "アプリを起動します..."
echo "========================================="
./venv/bin/python3 "動画内の楽曲分析.py"

read -p "終了しました。Enterキーを押してください..."