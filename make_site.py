# -*- coding: utf-8 -*-
"""生成可部署的静态站点目录 _site/。

2026-12-06 起字音站 Pages 改用 legacy 分支部署（gh-pages 分支），
GitHub Actions 的 deploy-pages 通道在该日持续超时（5 次 ×10 分钟），
故把产物同步到一个 orphan 分支由 Pages 内置构建。

用法：
    python make_site.py                # 生成 ./_site
    python make_site.py --push         # 生成并强推 gh-pages 分支

产物结构（与 static.yml 里 Prepare static site 完全等价）：
    _site/index.html       ← templates/index_static.html（改一处 data 相对路径）
    _site/data/*.json
    _site/fonts/*.woff2 + OFL.txt
    _site/.nojekyll
"""
import os, sys, glob, shutil, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "_site")
TPL = os.path.join(HERE, "templates", "index_static.html")

OLD = "new URL('../data/' + fileName, window.location.href)"
NEW = "new URL('data/' + fileName, window.location.href)"


def build():
    if os.path.isdir(OUT):
        for root, dirs, files in os.walk(OUT, topdown=False):
            for f in files:
                os.remove(os.path.join(root, f))
            for d in dirs:
                os.rmdir(os.path.join(root, d))
        os.rmdir(OUT)
    os.makedirs(os.path.join(OUT, "data"))
    os.makedirs(os.path.join(OUT, "fonts"))

    html = open(TPL, encoding="utf-8").read()
    n = html.count(OLD)
    if n != 1:
        sys.exit("模板中 data 相對路徑出現 %d 次（期望 1），請先確認模板未改動" % n)
    html = html.replace(OLD, NEW)
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(html)

    jsons = sorted(glob.glob(os.path.join(HERE, "data", "*.json")))
    for p in jsons:
        shutil.copy2(p, os.path.join(OUT, "data", os.path.basename(p)))

    fonts = sorted(glob.glob(os.path.join(HERE, "fonts", "*.woff2")))
    for p in fonts:
        shutil.copy2(p, os.path.join(OUT, "fonts", os.path.basename(p)))
    ofl = os.path.join(HERE, "fonts", "OFL.txt")
    if os.path.exists(ofl):
        shutil.copy2(ofl, os.path.join(OUT, "fonts", "OFL.txt"))

    open(os.path.join(OUT, ".nojekyll"), "w").close()

    total = sum(os.path.getsize(os.path.join(r, f))
                for r, _, fs in os.walk(OUT) for f in fs)
    print("生成 %s：index.html %d B／data %d 檔／fonts %d 檔／合計 %.2f MB"
          % (OUT, os.path.getsize(os.path.join(OUT, "index.html")),
             len(jsons), len(fonts), total / 1048576.0))


def push():
    """把 _site 推到 orphan 分支 gh-pages（單提交，強推）。"""
    build()
    tmp = os.path.join(HERE, "_ghp_tmp")
    if os.path.isdir(tmp):
        shutil.rmtree(tmp)
    os.makedirs(tmp)
    for name in os.listdir(OUT):
        s = os.path.join(OUT, name)
        d = os.path.join(tmp, name)
        if os.path.isdir(s):
            shutil.copytree(s, d)
        else:
            shutil.copy2(s, d)
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    cmds = [
        ["git", "init", "-q", "-b", "gh-pages"],
        ["git", "add", "-A"],
        ["git", "-c", "user.name=SiqYin", "-c", "user.email=siqyin@users.noreply.github.com",
         "commit", "-q", "-m", "deploy: 字音站靜態產物"],
        ["git", "remote", "add", "origin", "https://github.com/SiqYin/wugniu_zyinzozin.git"],
        ["git", "push", "-f", "origin", "gh-pages"],
    ]
    for c in cmds:
        r = subprocess.run(c, cwd=tmp, env=env, capture_output=True, text=True, encoding="utf-8")
        print("$", " ".join(c[:3]), "→ rc=%d" % r.returncode, (r.stderr or r.stdout).strip()[-200:])
        if r.returncode != 0:
            sys.exit("失敗：%s" % c)
    shutil.rmtree(tmp)
    print("gh-pages 已更新")


if __name__ == "__main__":
    if "--push" in sys.argv:
        push()
    else:
        build()
