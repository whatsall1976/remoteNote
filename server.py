"""Serve the teleprompter and its workspace prompt library on a trusted network."""

import argparse
import hashlib
import json
import os
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from ipaddress import IPv4Address
from pathlib import Path
from threading import Lock
from urllib.parse import parse_qs, urlsplit


ROOT = Path(__file__).resolve().parent
PROMPTS = ROOT / ".prompts"
PROMPT_LOCK = Lock()
MAX_BODY_BYTES = 8 * 1024 * 1024
PAGES = {"/": "index.html", "/index.html": "index.html", "/keytest.html": "keytest.html"}


class PromptError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def valid_name(name):
    return (
        bool(name)
        and name == name.strip()
        and not name.startswith(".")
        and len(name.encode("utf-8")) <= 200
        and all(ord(char) >= 32 and char not in '/\\:*?"<>|\x7f' for char in name)
    )


def list_prompts():
    if not PROMPTS.exists():
        return []
    return sorted(
        path.stem for path in PROMPTS.glob("*.html")
        if not path.is_symlink() and path.is_file() and valid_name(path.stem)
    )


def read_prompt(path):
    if path.is_symlink() or not path.is_file():
        raise PromptError(404, "找不到所选提示词")
    try:
        return path.read_bytes()
    except FileNotFoundError as error:
        raise PromptError(404, "找不到所选提示词") from error


def version(data):
    return '"' + hashlib.sha256(data).hexdigest() + '"'


def write_prompt(path, data):
    PROMPTS.mkdir(exist_ok=True)
    pending = tempfile.NamedTemporaryFile(dir=PROMPTS, delete=False)
    temporary = Path(pending.name)
    try:
        with pending:
            pending.write(data)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, content_type, body):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def send_json(self, status, body):
        self.reply(status, "application/json; charset=utf-8", json.dumps(body).encode())

    def read_html(self):
        if self.headers.get_content_type() != "application/json":
            raise PromptError(415, "需要发送 JSON 格式的提示词")
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length > MAX_BODY_BYTES:
                raise PromptError(413, "提示词内容超过 8 MB")
            if length < 1:
                raise ValueError
            html = json.loads(self.rfile.read(length))["html"]
            if not isinstance(html, str):
                raise ValueError
            return html.encode("utf-8")
        except (ValueError, TypeError, KeyError) as error:
            raise PromptError(400, "无法读取提示词内容") from error

    def prompt_action(self, query):
        if self.command == "GET" and not query:
            with PROMPT_LOCK:
                self.check_prompt_directory()
                return {"names": list_prompts()}

        names = parse_qs(query, keep_blank_values=True).get("name", [])
        if len(names) != 1 or not valid_name(names[0]):
            raise PromptError(400, "请输入有效的提示词名称，名称不能以点开头或包含文件路径符号")
        name = names[0]
        path = PROMPTS / (name + ".html")

        if self.command == "PUT":
            data = self.read_html()
            with PROMPT_LOCK:
                self.check_prompt_directory()
                if self.headers.get("If-None-Match") == "*":
                    if path.exists() or path.is_symlink():
                        raise PromptError(409, "已存在同名提示词，请使用其他名称")
                elif self.headers.get("If-Match") != version(read_prompt(path)):
                    raise PromptError(412, "提示词已在别处更新，请重新加载后再保存")
                write_prompt(path, data)
                return {"name": name, "version": version(data)}

        with PROMPT_LOCK:
            self.check_prompt_directory()
            if self.command == "GET":
                data = read_prompt(path)
                return {"name": name, "html": data.decode("utf-8"), "version": version(data)}
            if self.command == "DELETE":
                if path.is_symlink() or not path.is_file():
                    raise PromptError(404, "找不到所选提示词")
                path.unlink()
                return {}
        raise PromptError(405, "工作区不支持此操作")

    def check_prompt_directory(self):
        if PROMPTS.is_symlink():
            raise PromptError(500, "工作区提示词目录不可用")

    def handle_request(self):
        host = self.headers.get("Host", "").partition(":")[0].lower()
        if host != "localhost":
            try:
                IPv4Address(host)
            except ValueError:
                self.send_error(403)
                return

        target = urlsplit(self.path)
        if target.path == "/api/prompts":
            try:
                result = self.prompt_action(target.query)
            except PromptError as error:
                self.send_json(error.status, {"error": str(error)})
            except (OSError, UnicodeError) as error:
                self.log_error("Workspace prompt error: %s", error)
                self.send_json(500, {"error": "无法读取或写入工作区提示词"})
            else:
                self.send_json(200, result)
        elif self.command in ("GET", "HEAD") and target.path in PAGES:
            html = (ROOT / PAGES[target.path]).read_bytes()
            self.reply(200, "text/html; charset=utf-8", html)
        else:
            self.send_error(404)

    do_GET = do_HEAD = do_PUT = do_DELETE = handle_request


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bind", default="127.0.0.1", help="IPv4 address to listen on")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    with ThreadingHTTPServer((args.bind, args.port), Handler) as server:
        print(f"remoteNote listening on {args.bind}:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
