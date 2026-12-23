#!/usr/bin/env python3
"""Scrape the official Eitaa Developer Documentation into Markdown files."""

from __future__ import annotations

import argparse
import html
import re
import sys
import time
from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit

import requests
from bs4 import BeautifulSoup, NavigableString
from markdownify import MarkdownConverter
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


START_URL = "https://developer.eitaa.com/docs/Home"
SITEMAP_URL = "https://developer.eitaa.com/sitemap.xml"
ALLOWED_HOST = "developer.eitaa.com"
DEFAULT_OUTPUT_DIR = "eitaa_docs"
DEFAULT_DELAY = 0.5
DEFAULT_TIMEOUT = 30.0
DEFAULT_RETRIES = 3

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36 EitaaDocsScraper/1.0"
)

CONTENT_SELECTORS = (
    "article .theme-doc-markdown",
    ".theme-doc-markdown",
    "article .markdown",
    "main article",
    "main",
    "article",
)

PAGE_ORDER = (
    "/docs/Home",
    "/docs/Introduction",
    "/docs/ArchitectureOverview",
    "/docs/QuickStart",
    "/docs/ManagementPanel",
    "/docs/Develop/JsSDK",
    "/docs/Develop/JsSDK/buttons",
    "/docs/Develop/JsSDK/init-data",
    "/docs/Develop/JsSDK/theme-params",
    "/docs/Develop/JsSDK/popups",
    "/docs/Develop/JsSDK/safe-area",
    "/docs/Develop/JsSDK/sensors",
    "/docs/Develop/JsSDK/haptic-feedback",
    "/docs/Develop/JsSDK/events",
    "/docs/Develop/JsSDK/open-link-and-download",
    "/docs/Develop/JsSDK/biometric-manager",
    "/docs/Develop/AuthorizationViaHash",
    "/docs/Develop/ValidateHash",
    "/docs/Develop/SendData",
    "/docs/Develop/SendMassage",
    "/docs/Develop/ShareText",
    "/docs/Develop/DisplayOnWeb",
    "/docs/Develop/FloatingButton",
    "/docs/ExamplesAndPackages/QuickExample",
    "/docs/ExamplesAndPackages/ComprehensiveExample",
    "/docs/ExamplesAndPackages/WordpressPlugin",
    "/docs/ExamplesAndPackages/JoomlaPlugin",
    "/docs/ExamplesAndPackages/FrontSamples/BottomButton",
    "/docs/ExamplesAndPackages/FinanceSampleNextJs",
    "/docs/ExamplesAndPackages/ToDoSampleNextJs",
    "/docs/ExamplesAndPackages/FrontendIntegrationPackage",
    "/docs/TestAndDebug",
    "/docs/PublishingRequirements",
    "/docs/FAQ",
    "/docs/WebNotice",
)

URL_SLUGS = {
    "/docs/Home": "home",
    "/docs/Introduction": "why_use_eitaa_apps",
    "/docs/ArchitectureOverview": "architecture_overview",
    "/docs/QuickStart": "quick_start",
    "/docs/ManagementPanel": "management_panel",
    "/docs/Develop/JsSDK": "jssdk_reference",
    "/docs/Develop/JsSDK/buttons": "jssdk_buttons",
    "/docs/Develop/JsSDK/init-data": "jssdk_init_data",
    "/docs/Develop/JsSDK/theme-params": "jssdk_theme_params",
    "/docs/Develop/JsSDK/popups": "jssdk_popups",
    "/docs/Develop/JsSDK/safe-area": "jssdk_safe_area",
    "/docs/Develop/JsSDK/sensors": "jssdk_sensors",
    "/docs/Develop/JsSDK/haptic-feedback": "jssdk_haptic_feedback",
    "/docs/Develop/JsSDK/events": "jssdk_events",
    "/docs/Develop/JsSDK/open-link-and-download": "jssdk_open_link_and_download",
    "/docs/Develop/JsSDK/biometric-manager": "jssdk_biometric_manager",
    "/docs/Develop/AuthorizationViaHash": "authorization_via_hash",
    "/docs/Develop/ValidateHash": "validate_hash",
    "/docs/Develop/SendData": "send_data",
    "/docs/Develop/SendMassage": "send_message",
    "/docs/Develop/ShareText": "share_text",
    "/docs/Develop/DisplayOnWeb": "display_on_web",
    "/docs/Develop/FloatingButton": "floating_button",
    "/docs/ExamplesAndPackages/QuickExample": "quick_example",
    "/docs/ExamplesAndPackages/ComprehensiveExample": "comprehensive_example",
    "/docs/ExamplesAndPackages/WordpressPlugin": "wordpress_plugin",
    "/docs/ExamplesAndPackages/JoomlaPlugin": "joomla_plugin",
    "/docs/ExamplesAndPackages/FrontSamples/BottomButton": "bottom_button_sample",
    "/docs/ExamplesAndPackages/FinanceSampleNextJs": "finance_sample_nextjs",
    "/docs/ExamplesAndPackages/ToDoSampleNextJs": "todo_sample_nextjs",
    "/docs/ExamplesAndPackages/FrontendIntegrationPackage": "frontend_integration_package",
    "/docs/TestAndDebug": "testing_and_debugging",
    "/docs/PublishingRequirements": "publishing_requirements",
    "/docs/FAQ": "faq",
    "/docs/WebNotice": "web_notice",
}

LANGUAGE_ALIASES = {
    "js": "javascript",
    "javascript": "javascript",
    "ts": "typescript",
    "typescript": "typescript",
    "jsx": "jsx",
    "tsx": "tsx",
    "sh": "bash",
    "shell": "bash",
    "bash": "bash",
    "zsh": "bash",
    "py": "python",
    "python": "python",
    "html": "html",
    "htm": "html",
    "xml": "xml",
    "css": "css",
    "scss": "scss",
    "json": "json",
    "jsonc": "json",
    "http": "http",
    "text": "",
    "plaintext": "",
    "txt": "",
    "plain": "",
    "none": "",
}

LANGUAGE_NAMES = set(LANGUAGE_ALIASES) | {
    "java",
    "csharp",
    "c++",
    "cpp",
    "go",
    "rust",
    "php",
    "ruby",
    "sql",
    "yaml",
    "yml",
    "markdown",
    "md",
    "dockerfile",
    "powershell",
    "ps1",
    "cmd",
    "bat",
    "kotlin",
    "swift",
    "dart",
    "vue",
    "svelte",
}

SECTION_ORDER = (
    ("Getting Started", (None,)),
    ("Development", ("JS SDK", "Other Development Guides")),
    ("Examples & Packages", (None,)),
    ("Testing, Publishing & FAQ", (None,)),
    ("Other", (None,)),
)


@dataclass
class Page:
    url: str
    title: str
    content_html: str
    filename: str = ""


def configure_console() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def log(message: str) -> None:
    print(message, flush=True)


def normalize_url(url: str) -> str:
    parts = urlsplit(url.strip())
    scheme = parts.scheme.lower()
    netloc = parts.netloc.lower()
    if scheme == "https" and netloc.endswith(":443"):
        netloc = netloc[:-4]
    elif scheme == "http" and netloc.endswith(":80"):
        netloc = netloc[:-3]
    path = re.sub(r"/{2,}", "/", parts.path or "/")
    if path != "/":
        path = path.rstrip("/")
    return urlunsplit((scheme, netloc, path, "", ""))


def is_doc_url(url: str) -> bool:
    parts = urlsplit(url)
    if parts.scheme not in {"http", "https"}:
        return False
    if parts.netloc.lower() != ALLOWED_HOST:
        return False
    if not parts.path.startswith("/docs/"):
        return False
    last_segment = parts.path.rsplit("/", 1)[-1]
    if "." in last_segment and not last_segment.lower().endswith((".html", ".htm")):
        return False
    return True


def clean_text(value: str) -> str:
    value = value.replace("\u200b", "").replace("\ufeff", "")
    return re.sub(r"\s+", " ", value).strip()


def normalize_language(value: str) -> str:
    key = clean_text(value).lower()
    if not key:
        return ""
    if key in LANGUAGE_ALIASES:
        return LANGUAGE_ALIASES[key]
    return re.sub(r"[^a-z0-9_+#.-]+", "", key)


def is_language_name(value: str) -> bool:
    return clean_text(value).lower() in LANGUAGE_NAMES


def derive_slug(url: str) -> str:
    path = urlsplit(url).path
    if path.startswith("/docs/"):
        path = path[len("/docs/") :]
    path = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", path)
    path = re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", "_", path)
    return path


def sanitize_slug(value: str) -> str:
    slug = value.lower()
    slug = re.sub(r"[^a-z0-9]+", "_", slug)
    slug = re.sub(r"_+", "_", slug).strip("_")
    slug = slug[:80].rstrip("_")
    return slug or "page"


def decode_response(response: requests.Response) -> str:
    content_type = response.headers.get("Content-Type", "")
    match = re.search(r"charset=([\w.-]+)", content_type, re.I)
    encoding = match.group(1) if match else (response.apparent_encoding or "utf-8")
    try:
        return response.content.decode(encoding)
    except (LookupError, UnicodeDecodeError):
        return response.content.decode("utf-8", errors="replace")


def build_session(retries: int) -> requests.Session:
    retry = Retry(
        total=retries,
        connect=retries,
        read=retries,
        status=retries,
        backoff_factor=0.8,
        status_forcelist=(404, 408, 425, 429, 500, 502, 503, 504),
        allowed_methods=frozenset({"GET", "HEAD"}),
        respect_retry_after_header=True,
        raise_on_status=False,
    )
    adapter = HTTPAdapter(max_retries=retry, pool_connections=10, pool_maxsize=10)
    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "fa-IR,fa;q=0.9,en-US;q=0.8,en;q=0.7",
            "Connection": "keep-alive",
        }
    )
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session


class PoliteFetcher:
    def __init__(self, delay: float, timeout: float, retries: int) -> None:
        self.delay = max(0.0, delay)
        self.timeout = max(1.0, timeout)
        self.outer_retries = max(1, retries)
        self.session = build_session(max(0, retries))
        self.last_request_at = 0.0

    def _wait(self) -> None:
        if self.delay <= 0 or self.last_request_at <= 0:
            return
        elapsed = time.monotonic() - self.last_request_at
        remaining = self.delay - elapsed
        if remaining > 0:
            time.sleep(remaining)

    def get(self, url: str) -> requests.Response:
        last_error: Exception | None = None
        for attempt in range(1, self.outer_retries + 1):
            self._wait()
            try:
                response = self.session.get(
                    url,
                    timeout=(min(10.0, self.timeout), self.timeout),
                    allow_redirects=True,
                )
                self.last_request_at = time.monotonic()
                response.raise_for_status()
                return response
            except requests.RequestException as exc:
                self.last_request_at = time.monotonic()
                last_error = exc
                if attempt < self.outer_retries:
                    wait_seconds = min(2 ** attempt, 8)
                    log(
                        f"[!] Retry {attempt}/{self.outer_retries - 1} for {url}: {exc}"
                    )
                    time.sleep(wait_seconds)
        if last_error is not None:
            raise last_error
        raise RuntimeError(f"Unable to fetch {url}")


def extract_content(soup: BeautifulSoup):
    for selector in CONTENT_SELECTORS:
        element = soup.select_one(selector)
        if element is not None and element.get_text(" ", strip=True):
            return element
    return None


def extract_title(content, soup: BeautifulSoup) -> str:
    heading = content.find("h1")
    if heading is not None:
        title = clean_text(heading.get_text(" ", strip=True))
        if title:
            return title
    if soup.title is not None:
        raw_title = clean_text(soup.title.get_text(" ", strip=True))
        title = re.split(r"\s+-\s+", raw_title, maxsplit=1)[0].strip()
        if title:
            return title
    return "Untitled"


def discover_and_fetch(
    fetcher: PoliteFetcher,
    start_url: str,
    sitemap_url: str,
    use_sitemap: bool,
) -> tuple[list[Page], list[tuple[str, str]]]:
    queue: deque[str] = deque()
    queued: set[str] = set()

    def enqueue(raw_url: str) -> None:
        normalized = normalize_url(raw_url)
        if is_doc_url(normalized) and normalized not in queued:
            queued.add(normalized)
            queue.append(normalized)

    enqueue(start_url)

    if use_sitemap:
        try:
            response = fetcher.get(sitemap_url)
            sitemap_text = decode_response(response)
            sitemap_urls = [
                normalize_url(html.unescape(raw_url))
                for raw_url in re.findall(
                    r"<loc>\s*(.*?)\s*</loc>", sitemap_text, flags=re.I | re.S
                )
            ]
            doc_urls = [url for url in sitemap_urls if is_doc_url(url)]
            log(f"[+] Sitemap: {len(doc_urls)} documentation URLs discovered")
            for url in doc_urls:
                enqueue(url)
        except Exception as exc:
            log(f"[!] Sitemap unavailable ({exc}); continuing with recursive crawl")

    pages: list[Page] = []
    failed: list[tuple[str, str]] = []
    visited: set[str] = set()

    while queue:
        url = queue.popleft()
        if url in visited:
            continue
        visited.add(url)
        try:
            response = fetcher.get(url)
            soup = BeautifulSoup(decode_response(response), "html.parser")
            content = extract_content(soup)
            if content is None:
                raise ValueError("no documentation content container found")
            pages.append(
                Page(
                    url=url,
                    title=extract_title(content, soup),
                    content_html=str(content),
                )
            )
            for anchor in soup.select("a[href]"):
                href = (anchor.get("href") or "").strip()
                if not href or href.startswith(
                    ("#", "javascript:", "mailto:", "tel:", "data:")
                ):
                    continue
                enqueue(urljoin(url, href))
            log(f"[+] Fetched: {url}")
        except Exception as exc:
            failed.append((url, str(exc)))
            log(f"[!] Failed: {url} -> {exc}")

    return pages, failed


def sort_pages(pages: list[Page]) -> list[Page]:
    order = {
        normalize_url(urljoin(START_URL, path)): index
        for index, path in enumerate(PAGE_ORDER)
    }
    return sorted(pages, key=lambda page: (order.get(page.url, len(order)), page.url))


def assign_filenames(pages: list[Page]) -> None:
    used: set[str] = set()
    for index, page in enumerate(pages, 1):
        path = urlsplit(page.url).path
        slug = URL_SLUGS.get(path) or derive_slug(page.url)
        slug = sanitize_slug(slug)
        base = f"{index:02d}_{slug}"
        filename = f"{base}.md"
        suffix = 2
        while filename.lower() in used:
            filename = f"{base}_{suffix}.md"
            suffix += 1
        used.add(filename.lower())
        page.filename = filename


def remove_boilerplate(root: BeautifulSoup) -> None:
    for element in list(root.select("script, style, noscript, template, svg")):
        if element.find_parent(["pre", "code"]) is not None:
            continue
        element.decompose()
    for element in list(root.select("a.hash-link, button.info-card-btn")):
        if element.find_parent(["pre", "code"]) is not None:
            continue
        element.decompose()
    for anchor in list(root.select('a[href^="#"]')):
        if not clean_text(anchor.get_text(" ", strip=True)):
            anchor.decompose()


def extract_code_language(pre) -> str:
    classes = list(pre.get("class", []))
    code = pre.find("code")
    if code is not None:
        classes.extend(code.get("class", []))
    for class_name in classes:
        if class_name.startswith("language-"):
            return normalize_language(class_name[len("language-") :])
    return ""


def resolve_code_language_and_title(language: str, title: str) -> tuple[str, str]:
    if not title:
        return language, ""
    title_language = normalize_language(title) if is_language_name(title) else ""
    if not language and title_language:
        return title_language, ""
    if is_language_name(title) and title_language == language:
        return language, ""
    return language, title


def prepare_code_blocks(root: BeautifulSoup) -> None:
    for pre in list(root.select("pre")):
        container = pre.find_parent(
            "div", class_=re.compile(r"(?:^|\s)theme-code-block(?:\s|$)")
        )
        title = ""
        if container is not None:
            title_element = container.select_one('[class*="codeBlockTitle"]')
            if title_element is not None:
                title = clean_text(title_element.get_text(" ", strip=True))
                title_element.decompose()
        language, title = resolve_code_language_and_title(
            extract_code_language(pre), title
        )
        pre["data-md-language"] = language
        pre["data-md-title"] = title


def convert_admonitions(root: BeautifulSoup) -> None:
    for admonition in list(root.select(".theme-admonition")):
        heading_element = admonition.select_one('[class*="admonitionHeading"]')
        content_element = admonition.select_one('[class*="admonitionContent"]')
        heading = (
            clean_text(heading_element.get_text(" ", strip=True))
            if heading_element is not None
            else ""
        )
        if not heading:
            heading = "Note"
            for class_name in admonition.get("class", []):
                if class_name.startswith("theme-admonition-"):
                    heading = class_name[len("theme-admonition-") :].replace(
                        "-", " "
                    ).title()
                    break
        blockquote = root.new_tag("blockquote")
        heading_paragraph = root.new_tag("p")
        strong = root.new_tag("strong")
        strong.string = heading
        heading_paragraph.append(strong)
        blockquote.append(heading_paragraph)
        if content_element is not None:
            for child in list(content_element.children):
                blockquote.append(child.extract())
        admonition.replace_with(blockquote)


def rewrite_links(
    root: BeautifulSoup,
    base_url: str,
    current_filename: str,
    url_to_filename: dict[str, str],
) -> None:
    for anchor in list(root.select("a[href]")):
        href = (anchor.get("href") or "").strip()
        if not href:
            del anchor["href"]
            continue
        lower = href.lower()
        if lower.startswith("javascript:"):
            del anchor["href"]
            continue
        if href.startswith("#") or lower.startswith(("mailto:", "tel:", "data:")):
            continue
        absolute = urljoin(base_url, href)
        parts = urlsplit(absolute)
        page_url = normalize_url(absolute)
        target = url_to_filename.get(page_url)
        if target is not None:
            fragment = f"#{parts.fragment}" if parts.fragment else ""
            anchor["href"] = (
                (fragment or target) if target == current_filename else target + fragment
            )
        else:
            anchor["href"] = absolute


def rewrite_media(root: BeautifulSoup, base_url: str) -> None:
    for image in root.select("img[src]"):
        src = (image.get("src") or "").strip()
        if src and not src.lower().startswith("data:"):
            image["src"] = urljoin(base_url, src)
        if image.get("alt") is not None:
            image["alt"] = clean_text(image.get("alt") or "")
        next_node = image.next_sibling
        if getattr(next_node, "name", None) == "img" or (
            isinstance(next_node, NavigableString)
            and str(next_node)
            and not str(next_node)[0].isspace()
        ):
            image.insert_after(" ")
    for video in root.select("video"):
        video["data-md-title"] = "Video"
        poster = (video.get("poster") or "").strip()
        if poster:
            video["poster"] = urljoin(base_url, poster)
        src = (video.get("src") or "").strip()
        if src:
            video["src"] = urljoin(base_url, src)
        for source in video.select("source[src]"):
            source_src = (source.get("src") or "").strip()
            if source_src:
                source["src"] = urljoin(base_url, source_src)


def normalize_text_nodes(root: BeautifulSoup) -> None:
    for node in list(root.find_all(string=True)):
        parent = node.parent
        if parent is None:
            continue
        if parent.name in {"pre", "code", "script", "style", "textarea"}:
            continue
        if parent.find_parent(["pre", "code"]) is not None:
            continue
        original = str(node)
        normalized = re.sub(r"\s+", " ", original)
        if normalized != original:
            node.replace_with(normalized)


def prepare_content(
    root: BeautifulSoup,
    base_url: str,
    current_filename: str,
    url_to_filename: dict[str, str],
) -> None:
    remove_boilerplate(root)
    prepare_code_blocks(root)
    convert_admonitions(root)
    rewrite_links(root, base_url, current_filename, url_to_filename)
    rewrite_media(root, base_url)
    normalize_text_nodes(root)


def extract_code_text(pre) -> str:
    lines = pre.select(".token-line")
    if lines:
        code = "\n".join(line.get_text() for line in lines)
    else:
        code = pre.get_text()
    code = code.replace("\r\n", "\n").replace("\r", "\n")
    return code.strip("\n")


def code_fence(code: str) -> str:
    max_run = max((len(match.group(0)) for match in re.finditer(r"`+", code)), default=0)
    return "`" * max(3, max_run + 1)


def escape_caption(value: str) -> str:
    return value.replace("\\", "\\\\").replace("*", "\\*").replace("`", "\\`")


class EitaaMarkdownConverter(MarkdownConverter):
    def convert_pre(self, el, text, parent_tags):
        code = extract_code_text(el)
        if not code.strip():
            return ""
        language = el.get("data-md-language", "") or ""
        title = clean_text(el.get("data-md-title", "") or "")
        caption = f"**{escape_caption(title)}**\n\n" if title else ""
        fence = code_fence(code)
        return f"\n\n{caption}{fence}{language}\n{code}\n{fence}\n\n"

    def convert_video(self, el, text, parent_tags):
        src = el.get("src") or ""
        if not src:
            source = el.find("source", attrs={"src": True})
            if source is not None:
                src = source.get("src") or ""
        poster = el.get("poster") or ""
        label = clean_text(el.get("data-md-title") or "Video") or "Video"
        if src and poster:
            return f"[![{label}]({poster})]({src})"
        if src:
            return f"[{label}]({src})"
        if poster:
            return f"![{label}]({poster})"
        return ""


def collapse_blank_lines(markdown_text: str) -> str:
    lines = markdown_text.split("\n")
    result: list[str] = []
    in_fence = False
    fence_char = ""
    fence_length = 0
    blank_count = 0

    for line in lines:
        match = re.match(r"^\s*(?:>\s*)*(`{3,}|~{3,})", line)
        if match:
            marker = match.group(1)
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
                fence_length = len(marker)
            elif marker[0] == fence_char and len(marker) >= fence_length:
                if line[match.end() :].strip() == "":
                    in_fence = False
            result.append(line)
            blank_count = 0
            continue
        if in_fence:
            result.append(line)
            continue
        if line.strip() == "":
            blank_count += 1
            if blank_count <= 1:
                result.append("")
        else:
            blank_count = 0
            result.append(line)

    return "\n".join(result).strip() + "\n"


def convert_markdown(root: BeautifulSoup) -> str:
    converter = EitaaMarkdownConverter(
        heading_style="ATX",
        bullets="-",
        strong_em_symbol="*",
        escape_asterisks=True,
        escape_underscores=True,
        table_infer_header=True,
        newline_style="spaces",
        strip_pre="strip",
    )
    markdown_text = converter.convert_soup(root)
    markdown_text = markdown_text.replace("\r\n", "\n").replace("\r", "\n")
    markdown_text = markdown_text.replace("\u200b", "")
    markdown_text = re.sub(r"\[\s*\]\(#[^)]*\)", "", markdown_text)
    return collapse_blank_lines(markdown_text)


def page_section(page: Page) -> tuple[str, str | None]:
    path = urlsplit(page.url).path
    if path.startswith("/docs/Develop/JsSDK"):
        return "Development", "JS SDK"
    if path.startswith("/docs/Develop/"):
        return "Development", "Other Development Guides"
    if path.startswith("/docs/ExamplesAndPackages/"):
        return "Examples & Packages", None
    if path in {
        "/docs/TestAndDebug",
        "/docs/PublishingRequirements",
        "/docs/FAQ",
        "/docs/WebNotice",
    }:
        return "Testing, Publishing & FAQ", None
    if path in {
        "/docs/Home",
        "/docs/Introduction",
        "/docs/ArchitectureOverview",
        "/docs/QuickStart",
        "/docs/ManagementPanel",
    }:
        return "Getting Started", None
    return "Other", None


def escape_link_text(value: str) -> str:
    return value.replace("\\", "\\\\").replace("[", "\\[").replace("]", "\\]")


def build_readme(pages: list[Page], crawled_at: datetime, source_url: str) -> str:
    grouped: dict[str, dict[str | None, list[Page]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for page in pages:
        section, subsection = page_section(page)
        grouped[section][subsection].append(page)

    lines = [
        "# Eitaa Developer Documentation",
        "",
        "Local Markdown knowledge base generated from the official Eitaa Developer Documentation.",
        "",
        f"- **Source:** <{source_url}>",
        f"- **Crawled at:** {crawled_at.isoformat(timespec='seconds')}",
        f"- **Pages:** {len(pages)}",
        "",
        "## Table of Contents",
        "",
    ]

    for section, subsections in SECTION_ORDER:
        if section not in grouped:
            continue
        lines.append(f"### {section}")
        lines.append("")
        for subsection in subsections:
            items = grouped[section].get(subsection, [])
            if not items:
                continue
            if subsection:
                lines.append(f"#### {subsection}")
                lines.append("")
            for page in items:
                title = escape_link_text(page.title)
                lines.append(f"- [{title}]({page.filename}) — <{page.url}>")
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def write_utf8(path: Path, text: str) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def clean_output_dir(output_dir: Path) -> None:
    if not output_dir.exists():
        return
    for path in output_dir.glob("*.md"):
        if path.name == "README.md" or re.match(r"^\d{2,}_.+\.md$", path.name):
            path.unlink()
            log(f"[-] Removed stale file: {path}")


def write_outputs(
    pages: list[Page],
    output_dir: Path,
    crawled_at: datetime,
    source_url: str,
) -> tuple[list[Page], list[tuple[str, str]]]:
    output_dir.mkdir(parents=True, exist_ok=True)
    url_to_filename = {page.url: page.filename for page in pages}
    saved: list[Page] = []
    failed: list[tuple[str, str]] = []

    for page in pages:
        try:
            root = BeautifulSoup(page.content_html, "html.parser")
            prepare_content(root, page.url, page.filename, url_to_filename)
            markdown_text = convert_markdown(root)
            output_path = output_dir / page.filename
            write_utf8(output_path, markdown_text)
            saved.append(page)
            log(f"[+] Scraped: {page.url} -> Saved: {output_path}")
        except Exception as exc:
            failed.append((page.url, str(exc)))
            log(f"[!] Failed to convert: {page.url} -> {exc}")

    readme_path = output_dir / "README.md"
    write_utf8(readme_path, build_readme(saved, crawled_at, source_url))
    log(f"[+] Saved: {readme_path}")
    return saved, failed


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Scrape Eitaa Developer Documentation into Markdown files."
    )
    parser.add_argument(
        "--output",
        default=DEFAULT_OUTPUT_DIR,
        help=f"Output directory (default: {DEFAULT_OUTPUT_DIR})",
    )
    parser.add_argument(
        "--start-url",
        default=START_URL,
        help=f"Documentation entry point (default: {START_URL})",
    )
    parser.add_argument(
        "--sitemap-url",
        default=SITEMAP_URL,
        help=f"Sitemap URL used to discover collapsed sections (default: {SITEMAP_URL})",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=DEFAULT_DELAY,
        help=f"Minimum delay between requests in seconds (default: {DEFAULT_DELAY})",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=DEFAULT_TIMEOUT,
        help=f"Request timeout in seconds (default: {DEFAULT_TIMEOUT})",
    )
    parser.add_argument(
        "--retries",
        type=int,
        default=DEFAULT_RETRIES,
        help=f"Retry attempts for failed requests (default: {DEFAULT_RETRIES})",
    )
    parser.add_argument(
        "--clean",
        action="store_true",
        help="Remove previously generated Markdown files before writing",
    )
    parser.add_argument(
        "--no-sitemap",
        action="store_true",
        help="Disable sitemap discovery and use recursive crawling only",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    configure_console()
    args = parse_args(argv)
    output_dir = Path(args.output).expanduser().resolve()

    log("[=] Eitaa Developer Documentation scraper")
    log(f"[=] Start URL: {args.start_url}")
    log(f"[=] Output directory: {output_dir}")

    if args.clean:
        clean_output_dir(output_dir)

    fetcher = PoliteFetcher(
        delay=args.delay,
        timeout=args.timeout,
        retries=args.retries,
    )
    pages, fetch_failures = discover_and_fetch(
        fetcher=fetcher,
        start_url=args.start_url,
        sitemap_url=args.sitemap_url,
        use_sitemap=not args.no_sitemap,
    )

    if not pages:
        log("[!] No documentation pages were scraped.")
        for url, error in fetch_failures:
            log(f"[!] {url} -> {error}")
        return 1

    pages = sort_pages(pages)
    assign_filenames(pages)
    crawled_at = datetime.now(timezone.utc).astimezone()
    saved, write_failures = write_outputs(
        pages, output_dir, crawled_at, args.start_url
    )
    all_failures = fetch_failures + write_failures

    log(
        f"[=] Crawl complete: {len(saved)} pages saved, "
        f"{len(all_failures)} failed."
    )
    log(f"[=] README: {output_dir / 'README.md'}")

    if all_failures:
        for url, error in all_failures:
            log(f"[!] {url} -> {error}")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
