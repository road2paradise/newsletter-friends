"""Tell photos and videos apart in the form's "Image / Video" answers."""

import re
from functools import lru_cache
from urllib.parse import urlparse

import requests

YOUTUBE = re.compile(
    r"(?:youtube\.com/(?:watch\?(?:[^#]*&)?v=|shorts/|live/|embed/)|youtu\.be/)([\w-]{11})"
)
OTHER_VIDEO_SITES = re.compile(r"https?://(?:[\w-]+\.)*(?:vimeo|tiktok)\.com/", re.IGNORECASE)
VIDEO_FILE = re.compile(r"\.(?:mp4|mov|m4v|avi|mkv|webm|3gp)\b", re.IGNORECASE)


def media_column(columns, number):
    """Return the sheet column for a photo slot, old name or new."""
    combined = f"Image / Video {number}"
    return combined if combined in columns else f"Image {number}"


def split_links(cell):
    """Return the web links in a cell; uploads of several files are comma-separated."""
    return [
        link for link in re.split(r"[,\s]+", str(cell))
        if re.match(r"https?://", link, re.IGNORECASE)
    ]


def _drive_id(link):
    if "drive.google.com/" not in link:
        return None
    match = re.search(r"[?&]id=([\w-]+)", link) or re.search(r"/d/([\w-]+)", link)
    return match.group(1) if match else None


@lru_cache(maxsize=512)
def _drive_file_is_video(file_id):
    # stream=True reads only the headers, not the file itself.
    with requests.get(
        f"https://drive.google.com/uc?export=view&id={file_id}",
        timeout=15,
        stream=True,
    ) as response:
        response.raise_for_status()
        content_type = response.headers.get("Content-Type", "").lower()
        if content_type.startswith("video/"):
            return True
        if content_type.startswith("text/html"):
            # Drive shows a warning page for files too big to virus-scan. That
            # means a video here, unless it is the sign-in page of a private file.
            return urlparse(response.url).hostname != "accounts.google.com"
        return bool(VIDEO_FILE.search(response.headers.get("Content-Disposition", "")))


def _drive_thumbnail(file_id):
    """Return the video's still image URL, or '' while Drive has none to show."""
    url = f"https://drive.google.com/thumbnail?id={file_id}&sz=w1000"
    try:
        with requests.get(url, timeout=15, stream=True) as response:
            content_type = response.headers.get("Content-Type", "")
            if response.ok and content_type.startswith("image/"):
                return url
            reason = f"HTTP {response.status_code}, {content_type or 'no content type'}"
    except requests.RequestException as error:
        reason = type(error).__name__
    print(f"No video thumbnail from Drive ({reason}); showing the button only.")
    return ""


def video_details(link):
    """Return (thumbnail_url or '', watch_url) for a video, or None for a photo."""
    youtube = YOUTUBE.search(link)
    if youtube:
        return f"https://img.youtube.com/vi/{youtube.group(1)}/hqdefault.jpg", link
    if OTHER_VIDEO_SITES.match(link):
        return "", link

    file_id = _drive_id(link)
    if not file_id:
        return None
    try:
        is_video = _drive_file_is_video(file_id)
    except requests.RequestException as error:
        print(f"Could not check Drive file type, treating as a photo: {error}")
        return None
    if not is_video:
        return None
    return (
        _drive_thumbnail(file_id),
        f"https://drive.google.com/file/d/{file_id}/view",
    )
