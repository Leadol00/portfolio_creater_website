from flask import Flask, render_template, request, redirect
import sqlite3
import uuid
import json
from werkzeug.utils import secure_filename
import os
import requests

conn = sqlite3.connect("database.db", check_same_thread=False)
cursor = conn.cursor()
conn.commit()

app = Flask(__name__)


@app.route('/portfolio/<uuid>')
def view_portfolio(uuid):

    tool_icons = {
        "Python": "🐍", "Flask":"🪶", "HTML": "🗒️", "CSS": "🎨", "HTML/CSS": "✏️", "Git": "⚒️", "GitHub": "🦞",
        "Telegram": "✈️", "SQL": "📫", "SQLite": "📘", "JavaScript": "⚡", "JS": "⚡", "Jinja": "🧩"
    }

    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()


    cursor.execute("SELECT * FROM portfolio WHERE uuid = ?", (uuid,))
    row = cursor.fetchone()


    if row is None:
        return "Портфолио не найдено", 404

    user = dict(row)

    skills_str = user.get("skills", "") or ""
    skills = [s.strip() for s in skills_str.split(",") if s.strip()]

    github_username = (user.get("github") or "").strip()
    github_url = None
    projects = []

    if github_username:
        github_url = f"https://api.github.com/users/{github_username}/repos"

        try:
            response = requests.get(github_url)
            if response.status_code == 200:
                repos = response.json()

                for repo in repos[:6]:
                    projects.append({
                        "title": repo.get("name"),
                        "description": repo.get("description") or "Без описания",
                        "link": repo.get("html_url")
                    })
            else:
                projects.append({
                    "title": "Ошибка",
                    "description": "Не удалось получить проекты с GitHub",
                    "link": None
                })

        except:
            projects.append({
                "title": "Ошибка",
                "description": "GitHub недоступен или пользователь не найден",
                "link": None
            })

    else:
        projects.append({
            "title": "Нет GitHub",
            "description": "Пользователь не указал GitHub профиль",
            "link": None
        })
    return render_template(
        "portfolio_template.html",
        uuid=user["uuid"],
        name=user["name"],
        bio=user.get("bio", ""),
        avatar=user.get("avatar", ""),
        telegram=user.get("telegram", ""),
        skills=skills,
        projects=projects,
        tool_icons=tool_icons,
    )


@app.route("/form")
def form():
    return render_template("form.html")


@app.route("/")
def hello():
    cursor.execute("SELECT * FROM portfolio")
    raw_data = cursor.fetchall()
    print(raw_data)
    tool_icons = {
        "Python": "🐍", "Flask": "🪶", "HTML": "🗒️", "CSS": "🎨", "HTML/CSS": "✏️", "Git": "⚒️", "GitHub": "🦞",
        "Telegram": "✈️", "SQL": "📫", "SQLite": "📘", "JavaScript": "⚡", "JS": "⚡", "Jinja": "🧩"
    }

    filter_skill = request.args.get("skills")
    if filter_skill:
        filter_skill = filter_skill.strip().lower()
    else:
        filter_skill = None

    portfolios = []
    for uuid, name, avatar, bio, skills_str, _, __, ___ in raw_data:
        skills = []
        for s in skills_str.split(","):
            s = s.strip()
            if s:
                skills.append(s)
        skills_lower = [s.lower() for s in skills]

        if filter_skill is None or filter_skill in skills_lower:
            portfolios.append((uuid, name, avatar, bio, skills))
    return render_template("all_portfolios.html",
    portfolios=raw_data,
    tool_icons=tool_icons,
    current_skill=filter_skill or ""

    )



@app.route("/generate", methods=['POST'])
def generate():
    form = request.form
    name = form.get('name')
    bio = form.get('about')
    github = form.get('github', '').strip().replace('https://github.com/', '').replace('/', '')
    telegram = form.get('telegram')
    skills = form.get('skills')

    avatar = request.files.get('avatar')
    uid = str(uuid.uuid4())
    avatar_filename = ''

    if avatar and avatar.filename:
        filename = secure_filename(f"{uid}_{avatar.filename}")
        avatar_path = f"static/uploads/{filename}"
        avatar.save(avatar_path)
        avatar_filename = avatar_path.replace("static/", "")

    cursor.execute('''
        INSERT INTO portfolio (uuid, name, bio, github, telegram, avatar, skills)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (uid, name, bio, github, telegram, avatar_filename, skills))
    conn.commit()

    return redirect("/")


if __name__ == "__main__":
    app.run(debug=True)
