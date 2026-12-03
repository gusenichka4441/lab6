import json
import os
import uuid
from datetime import datetime
from hashlib import md5

from flask import (Flask, flash, redirect, render_template, request,
                   send_from_directory, url_for)

app = Flask(__name__)
app.secret_key = "some-secret-key-for-flash-messages"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
DATA_DIR = os.path.join(BASE_DIR, "data")
FILEBASE_PATH = os.path.join(DATA_DIR, "filebase.json")

FORBIDDEN_EXTENSIONS = {".exe", ".sh", ".php", ".js"}

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(DATA_DIR, exist_ok=True)


def load_filebase():
    if not os.path.exists(FILEBASE_PATH):
        return {}
    with open(FILEBASE_PATH, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return {}


def save_filebase(filebase):
    with open(FILEBASE_PATH, "w", encoding="utf-8") as f:
        json.dump(filebase, f, ensure_ascii=False, indent=2)


def calculate_md5(file_path):
    hash_sum = md5()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            hash_sum.update(chunk)
    return hash_sum.hexdigest()


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        file = request.files.get("file")

        if not file or file.filename == "":
            flash("Файл не выбран.", "error")
            return redirect(url_for("index"))

        filename = file.filename
        ext = os.path.splitext(filename)[1].lower()

        if ext in FORBIDDEN_EXTENSIONS:
            flash(f"Загрузка файлов с расширением {ext} запрещена.", "error")
            return redirect(url_for("index"))

        if not ext:
            flash("Не удалось определить расширение файла.", "error")
            return redirect(url_for("index"))

        uuid_name = str(uuid.uuid4())
        subdir = os.path.join(UPLOAD_DIR, uuid_name[:2], uuid_name[2:4])
        os.makedirs(subdir, exist_ok=True)
        stored_name = uuid_name + ext
        file_path = os.path.join(subdir, stored_name)
        file.save(file_path)

        md5_hash = calculate_md5(file_path)
        filebase = load_filebase()

        if md5_hash in filebase:
            os.remove(file_path)
            flash("Такой файл уже был загружен ранее: совпадает MD5-хэш.", "error")
            return redirect(url_for("index"))

        rel_path = f"uploads/{uuid_name[:2]}/{uuid_name[2:4]}/{stored_name}"
        filebase[md5_hash] = {
            "user_filename": filename,
            "uuidfilename": uuid_name + ext,
            "file_path": rel_path,
            "date": datetime.now().isoformat(),
        }
        save_filebase(filebase)
        flash(f"Файл «{filename}» успешно загружен.", "success")

    return render_template("upload.html", filebase=load_filebase())


@app.route("/uploads/<a>/<b>/<filename>")
def uploaded_file(a, b, filename):
    return send_from_directory(os.path.join(UPLOAD_DIR, a, b), filename)


if __name__ == "__main__":
    app.run(debug=True)
