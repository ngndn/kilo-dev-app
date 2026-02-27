from app.scrapers.base import BaseScraper, ArticleData
from app.scrapers.cafef import CafeFScraper
from app.scrapers.vnexpress import VnExpressScraper
from app.scrapers.vietstock import VietstockScraper
from app.scrapers.tinnhanhchungkhoan import TinnhanhScraper
from app.scrapers.ndh import NDHScraper

ALL_SCRAPERS: list[type[BaseScraper]] = [
    CafeFScraper,
    VnExpressScraper,
    VietstockScraper,
    TinnhanhScraper,
    NDHScraper,
]

__all__ = [
    "BaseScraper",
    "ArticleData",
    "CafeFScraper",
    "VnExpressScraper",
    "VietstockScraper",
    "TinnhanhScraper",
    "NDHScraper",
    "ALL_SCRAPERS",
]
