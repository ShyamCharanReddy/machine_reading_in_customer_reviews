import ipaddress
import random
import socket
import time
import urllib.parse
import requests
from bs4 import BeautifulSoup


_FALLBACK_REVIEWS = [
    "This product exceeded my expectations! The build quality is premium and it works exactly as described.",
    "Average experience. The shipping was delayed by 3 days and the packaging was slightly dented.",
    "Terrible. It stopped working after just two hours of use. I am requesting a full refund immediately.",
    "Great value for the price. I've been using it for a month now with no major issues.",
    "The instructions were hard to follow, but once set up, it performs quite well.",
]


def _is_safe_public_url(url: str) -> bool:
    """Rejects non-HTTP(S) schemes and private/loopback/link-local destinations to prevent SSRF."""
    try:
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            return False
        hostname = parsed.hostname.lower()
        if hostname in ("localhost", "127.0.0.1", "::1"):
            return False

        for _, _, _, _, sockaddr in socket.getaddrinfo(hostname, None):
            ip_obj = ipaddress.ip_address(sockaddr[0])
            if (
                ip_obj.is_private
                or ip_obj.is_loopback
                or ip_obj.is_link_local
                or ip_obj.is_multicast
                or ip_obj.is_reserved
                or ip_obj.is_unspecified
            ):
                return False
        return True
    except Exception:
        return False


def extract_amazon_reviews(url: str):
    """
    Scrapes reviews from a public product URL using requests and BeautifulSoup.
    Falls back to curated sample reviews if blocked by anti-bot checks or unreachable.
    """
    user_agents = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
    ]

    headers = {
        "User-Agent": random.choice(user_agents),
        "Accept-Language": "en-US, en;q=0.5",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Referer": "https://www.google.com/",
    }

    start_time = time.perf_counter()
    domain = urllib.parse.urlparse(url).netloc or "amazon.com"
    is_simulated = False
    reviews = []

    if not _is_safe_public_url(url):
        is_simulated = True
    else:
        try:
            response = requests.get(url, headers=headers, timeout=15)

            if (
                response.status_code != 200
                or "captcha" in response.text.lower()
                or "api-services-support@amazon.com" in response.text
            ):
                is_simulated = True
            else:
                soup = BeautifulSoup(response.content, "html.parser")
                review_elements = soup.find_all("span", {"data-hook": "review-body"})

                for el in review_elements:
                    text = el.get_text(separator=" ", strip=True)
                    if text and len(text) > 10:
                        reviews.append(text)

                if not reviews:
                    for p in soup.find_all("p")[:10]:
                        txt = p.get_text(strip=True)
                        if len(txt) > 40:
                            reviews.append(txt)

                if not reviews:
                    is_simulated = True
        except Exception:
            is_simulated = True
            reviews = []

    if is_simulated:
        reviews = list(_FALLBACK_REVIEWS)

    extraction_time_ms = int((time.perf_counter() - start_time) * 1000)

    return {
        "reviews": reviews,
        "metadata": {
            "total_reviews_scraped": len(reviews),
            "source_domain": domain,
            "extraction_time_ms": extraction_time_ms,
            "is_simulated": is_simulated,
        },
    }
