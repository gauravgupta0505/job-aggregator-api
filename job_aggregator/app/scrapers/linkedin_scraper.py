import logging
import time
import datetime
import re
import math
import requests
from typing import List, Dict, Optional, Any
from datetime import datetime, date
from bs4 import BeautifulSoup
import urllib.parse

from job_aggregator.app.scrapers.base_scraper import (
    BaseJobScraper,
    JobDataModel,
    ScrapingConfig,
)
from job_aggregator.app.exceptions import ScrapingError

logger = logging.getLogger(__name__)


class LinkedInScraper(BaseJobScraper):

    def __init__(self, config: ScrapingConfig):
        super().__init__(config)
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
        )

    def _get_source_name(self) -> str:
        return "linkedin"

    def _generate_search_url(self, page: int) -> str:
        """
        Generate LinkedIn search URL for given parameters.
        """
        # Encode special characters
        keywords_encoded = requests.utils.requote_uri(self.config.keywords)
        location_encoded = requests.utils.requote_uri(self.config.location)

        if page == 1:
            return f"https://www.linkedin.com/jobs/search/?keywords={keywords_encoded}&location={location_encoded}&f_TPR=r86400"
        else:
            return f"https://www.linkedin.com/jobs/search/?keywords={keywords_encoded}&location={location_encoded}&start={25 * (page - 1)}&f_TPR=r86400"

    def _extract_job_listings(self, soup: BeautifulSoup) -> List[Any]:
        """
        Extract job listing elements from page soup.
        """
        try:
            job_listings = soup.find_all("div", {"class": "base-card"})
            logger.debug(f"LinkedIn: Found {len(job_listings)} job listings on page")
            return job_listings
        except Exception as e:
            logger.error(f"LinkedIn: Error extracting job listings: {e}")
            return []

    def _extract_job_ids(self, soup: BeautifulSoup) -> List[str]:
        """
        Extract job IDs from the page HTML.

        """
        job_ids = []

        try:
            job_postings = soup.find_all("div", {"class": "base-card"})
            for job_posting in job_postings:
                job_id = job_posting.get("data-entity-urn", "").split(":")[-1]
                if job_id:
                    job_ids.append(job_id)

            logger.info(f"LinkedIn: Extracted {len(job_ids)} job IDs from page")

        except Exception as e:
            logger.error(f"LinkedIn: Error extracting job IDs: {e}")

        return job_ids

    def _extract_jobs_count(self, soup: BeautifulSoup) -> int:
        """Extract total number of jobs from search results."""
        try:
            results_text = soup.find("h1", class_="results-context-header__job-count").text.strip()
            count_match = re.search(r"(\d+(?:,\d+)*)", results_text)
            if count_match:
                count_str = count_match.group(1).replace(",", "")
                return int(count_str)
        except (AttributeError, ValueError):
            pass
        return 0

    def _scroll_to_bottom(self, sleep_time: int = 10) -> None:
        """Scroll to bottom of page to load all content."""
        try:
            last_height = self.driver.execute_script("return document.body.scrollHeight")

            while True:
                self.driver.execute_script(
                    "window.scrollTo(0, document.body.scrollHeight);"
                )

                time.sleep(2)

                new_height = self.driver.execute_script(
                    "return document.body.scrollHeight"
                )

                if new_height == last_height:
                    break

                last_height = new_height

            time.sleep(sleep_time)

        except Exception as e:
            logger.warning(f"LinkedIn: Error during scrolling: {e}")

    def _scrape_job_details(self, job_id: str) -> Optional[JobDataModel]:
        try:
            job_url = (
                f"https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{job_id}"
            )
            response = self.session.get(job_url, timeout=10)

            if response.status_code != 200:
                logger.warning(
                    f"LinkedIn: Failed to fetch job {job_id}: HTTP {response.status_code}"
                )
                return None

            soup = BeautifulSoup(response.text, "html.parser")

            title = self._extract_text(
                soup, "div", {"class": "top-card-layout__entity-info"}, "a"
            )
            company = self._extract_company_name(soup)
            location = self._extract_text(
                soup, "span", {"class": "topcard__flavor topcard__flavor--bullet"}
            )
            description = self._extract_job_description(soup)
            level = self._extract_level(soup)
            posted_time_ago = self._extract_text(
                soup,
                "span",
                {"class": "posted-time-ago__text topcard__flavor--metadata"},
            )
            applicants_count = self._extract_applicants_count(soup)

            if not all([title, company, location]):
                logger.warning(f"LinkedIn: Missing required fields for job {job_id}")
                return None

            job_data = JobDataModel(
                external_id=job_id,
                source="linkedin",
                title=title,
                company=company,
                location=location,
                description=self._clean_description(description or ""),
                job_type=level,
                posted_time_ago=posted_time_ago,
                applicants_count=applicants_count,
                url=f"https://www.linkedin.com/jobs/view/{job_id}",
                posted_at=self._parse_posted_date(posted_time_ago),
                raw_data={
                    "job_url": job_url,
                    "response_status": response.status_code,
                    "html_length": len(response.text),
                },
            )

            return job_data

        except Exception as e:
            logger.error(f"LinkedIn: Error scraping job {job_id}: {e}")
            return None

    def _parse_job_data(
        self, job_element: Any, page_url: str
    ) -> Optional[JobDataModel]:
        """Parse individual job data from element."""
        try:
            job_id = job_element.get("data-entity-urn", "").split(":")[-1]
            if not job_id:
                logger.warning("LinkedIn: No job ID found in element")
                return None

            return self._scrape_job_details(job_id)

        except Exception as e:
            logger.error(f"LinkedIn: Error parsing job element: {e}")
            return None

    def _extract_text(
        self, soup: BeautifulSoup, tag: str, attrs: Dict, sub_tag: str = None
    ) -> Optional[str]:
        """Extract text from HTML element."""
        try:
            element = soup.find(tag, attrs)
            if element:
                if sub_tag:
                    element = element.find(sub_tag)
                return element.get_text().strip() if element else None
        except Exception:
            pass
        return None

    def _extract_company_name(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract company name from job posting."""
        try:
            company_element = soup.find("div", {"class": "top-card-layout__card"})
            if company_element:
                img_element = company_element.find("img")
                if img_element:
                    return img_element.get("alt")
        except Exception:
            pass
        return None

    def _extract_job_description(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract and clean job description."""
        try:
            description_element = soup.find("div", {"class": "show-more-less-html"})
            if description_element:
                # Remove HTML tags and clean text
                text = description_element.get_text()
                # Remove common LinkedIn artifacts
                text = re.sub(r"Remove photo.*?Agree & Join", "", text, flags=re.DOTALL)
                text = re.sub(r"Sign in Save.*?Welcome back", "", text, flags=re.DOTALL)
                return text.strip()
        except Exception:
            pass
        return None

    def _extract_level(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract job level/seniority."""
        try:
            level_element = soup.find("ul", {"class": "description__job-criteria-list"})
            if level_element:
                level_item = level_element.find("li")
                if level_item:
                    text = level_item.get_text()
                    return text.replace("Seniority level", "").strip()
        except Exception:
            pass
        return None

    def _extract_applicants_count(self, soup: BeautifulSoup) -> Optional[int]:
        """Extract number of applicants."""
        try:
            applicants_element = soup.find(
                "span",
                {
                    "class": "num-applicants__caption topcard__flavor--metadata topcard__flavor--bullet"
                },
            )
            if applicants_element:
                text = applicants_element.get_text().strip()
                match = re.search(r"(\d+)", text)
                if match:
                    return int(match.group(1))
        except Exception:
            pass
        return None

    def _clean_description(self, text: str) -> str:
        """Clean and format job description text."""
        if not text:
            return ""

        soup = BeautifulSoup(text, "html.parser")
        text = soup.get_text()

        text = re.sub(r"\s+", " ", text)
        text = re.sub(r"•", "\n•", text)
        text = re.sub(r"([.!?])\s*([A-Z])", r"\1\n\2", text)

        return text.strip()

    def _parse_posted_date(self, posted_time_ago: str) -> Optional[date]:
        """Parse posted time ago into actual date."""
        if not posted_time_ago:
            return None

        try:
            parts = posted_time_ago.split()
            if len(parts) >= 2:
                number = int(parts[0])
                unit = parts[1].lower()

                if "day" in unit:
                    days = number
                elif "week" in unit:
                    days = number * 7
                elif "month" in unit:
                    days = number * 30
                elif "year" in unit:
                    days = number * 365
                else:
                    return None

                return datetime.now().date() - datetime.timedelta(days=days)

        except Exception as e:
            logger.error(f"LinkedIn: Error parsing posted date: {e}")

        return None

    def scrape_jobs(self) -> List[JobDataModel]:
        """Scrape jobs from LinkedIn."""
        try:
            self._setup_driver()

            first_page_url = self._generate_search_url(1)
            self.driver.get(first_page_url)

            time.sleep(3)

            soup = BeautifulSoup(self.driver.page_source, "html.parser")
            total_jobs = self._extract_jobs_count(soup)
            total_pages = min(
                math.ceil(min(self.config.max_jobs, total_jobs) / 25),
                self.config.max_pages,
            )

            all_jobs = []

            for page in range(1, total_pages + 1):
                if page > 1:
                    page_url = self._generate_search_url(page)
                    self.driver.get(page_url)
                    time.sleep(3)

                self._scroll_to_bottom()

                soup = BeautifulSoup(self.driver.page_source, "html.parser")
                job_ids = self._extract_job_ids(soup)

                for job_id in job_ids:
                    if len(all_jobs) >= self.config.max_jobs:
                        break

                    job_data = self._scrape_job_details(job_id)
                    if job_data:
                        all_jobs.append(job_data)

                    time.sleep(self.config.delay_between_jobs)

                if len(all_jobs) >= self.config.max_jobs:
                    break

                time.sleep(self.config.delay_between_pages)

            logger.info(f"LinkedIn: Scraped {len(all_jobs)} jobs")
            return all_jobs

        except Exception as e:
            logger.error(f"LinkedIn: Error during scraping: {e}")
            return []

        finally:
            if hasattr(self, "driver"):
                self.driver.quit()


def scrape_linkedin_jobs(keywords: str, location: str, max_jobs: int = 100) -> int:
    """
    Convenience function to scrape LinkedIn jobs and save to database.
    """
    config = ScrapingConfig(keywords=keywords, location=location, max_jobs=max_jobs)

    scraper = LinkedInScraper(config)

    try:
        return scraper.run()
    except Exception as e:
        logger.error(f"LinkedIn scraping task failed: {e}")
        raise
