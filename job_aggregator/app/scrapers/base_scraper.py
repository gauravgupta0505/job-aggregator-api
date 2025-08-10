import logging
import time
from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from datetime import datetime, date
from dataclasses import dataclass

from pydantic import BaseModel, Field, field_validator, model_validator
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import TimeoutException
from django.utils import timezone

from job_aggregator.app.models import Job
from job_aggregator.app.exceptions import ScrapingError, ValidationError

logger = logging.getLogger(__name__)


class JobDataModel(BaseModel):
    external_id: str = Field(..., description="Unique job ID from the source platform")
    source: str = Field(..., description="Source platform (linkedin, naukri, etc.)")

    title: str = Field(..., min_length=1, max_length=500, description="Job title")
    company: str = Field(..., min_length=1, max_length=200, description="Company name")
    location: str = Field(..., min_length=1, max_length=200, description="Job location")

    description: str = Field(
        default="", max_length=10000, description="Job description"
    )
    job_type: Optional[str] = Field(
        default=None, max_length=100, description="Job type/level"
    )
    experience: Optional[str] = Field(
        default=None, max_length=200, description="Experience requirements"
    )
    salary_range: Optional[str] = Field(
        default=None, max_length=200, description="Salary range"
    )

    skills: List[str] = Field(
        default_factory=list, description="Required skills/tech stack"
    )
    benefits: List[str] = Field(default_factory=list, description="Job benefits")
    requirements: List[str] = Field(
        default_factory=list, description="Job requirements"
    )

    rating: Optional[float] = Field(
        default=None, ge=0, le=5, description="Company rating"
    )
    applicants_count: Optional[int] = Field(
        default=None, ge=0, description="Number of applicants"
    )
    posted_time_ago: Optional[str] = Field(
        default=None, max_length=100, description="Time since posting"
    )

    url: Optional[str] = Field(
        default=None, max_length=1000, description="Job posting URL"
    )
    company_url: Optional[str] = Field(
        default=None, max_length=1000, description="Company URL"
    )

    posted_at: Optional[date] = Field(default=None, description="Job posting date")
    scraped_at: datetime = Field(
        default_factory=timezone.now, description="Scraping timestamp"
    )

    raw_data: Dict[str, Any] = Field(
        default_factory=dict, description="Raw scraped data"
    )

    @field_validator("title", "company", "location")
    @classmethod
    def clean_text_fields(cls, v):
        """Clean and normalize text fields."""
        if isinstance(v, str):
            return v.strip()
        return v

    @field_validator("skills", "benefits", "requirements")
    @classmethod
    def clean_list_fields(cls, v):
        """Clean and normalize list fields."""
        if isinstance(v, list):
            return [item.strip() for item in v if item and item.strip()]
        return v

    @field_validator("rating")
    @classmethod
    def validate_rating(cls, v):
        """Validate rating is within acceptable range."""
        if v is not None:
            if isinstance(v, str):
                try:
                    v = float(v)
                except ValueError:
                    return None
            if not (0 <= v <= 5):
                return None
        return v

    @model_validator(mode="after")
    def validate_required_fields(self):
        """Ensure required fields are present and valid."""
        if not self.external_id:
            raise ValueError("external_id is required")
        if not self.source:
            raise ValueError("source is required")
        if not self.title:
            raise ValueError("title is required")
        if not self.company:
            raise ValueError("company is required")
        if not self.location:
            raise ValueError("location is required")
        return self

    class Config:
        """Pydantic configuration."""

        validate_assignment = True
        extra = "forbid"  # Prevent additional fields
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            date: lambda v: v.isoformat(),
        }


class ScrapingConfig(BaseModel):
    keywords: str = Field(..., description="Job search keywords")
    location: str = Field(..., description="Job location")
    max_pages: int = Field(
        default=10, ge=1, le=100, description="Maximum pages to scrape"
    )
    max_jobs: int = Field(
        default=100, ge=1, le=1000, description="Maximum jobs to scrape"
    )
    delay_between_pages: int = Field(
        default=5, ge=1, le=60, description="Delay between page requests"
    )
    delay_between_jobs: int = Field(
        default=1, ge=0, le=10, description="Delay between job requests"
    )
    headless: bool = Field(default=True, description="Run browser in headless mode")
    timeout: int = Field(default=30, ge=10, le=120, description="WebDriver timeout")

    @field_validator("keywords", "location")
    @classmethod
    def clean_search_terms(cls, v):
        """Clean search terms."""
        if isinstance(v, str):
            return v.strip()
        return v


class BaseJobScraper(ABC):
    def __init__(self, config: ScrapingConfig):
        self.config = config
        self.driver: Optional[webdriver.Chrome] = None
        self.wait: Optional[WebDriverWait] = None
        self.source_name: str = self._get_source_name()
        self._validate_config()

        logger.info(
            f"Initialized {self.source_name} scraper with config: {config.dict()}"
        )

    @abstractmethod
    def _get_source_name(self) -> str:
        """
        Return the source name for this scraper.
        Must be implemented by child classes.
        """
        pass

    @abstractmethod
    def _generate_search_url(self, page: int) -> str:
        """
        Generate search URL for the given page.
        Must be implemented by child classes.
        """
        pass

    @abstractmethod
    def _extract_job_listings(self, soup) -> List[Any]:
        """
        Extract job listing elements from page soup.
        Must be implemented by child classes.
        """
        pass

    @abstractmethod
    def _parse_job_data(
        self, job_element: Any, page_url: str
    ) -> Optional[JobDataModel]:
        """
        Parse individual job data from element.
        Must be implemented by child classes.
        """
        pass

    def _validate_config(self) -> None:
        """Validate scraper configuration."""
        try:
            self.config = ScrapingConfig(**self.config.dict())
        except Exception as e:
            raise ValidationError(f"Invalid scraper configuration: {e}")

    def _setup_driver(self) -> None:
        """Initialize Chrome WebDriver with optimal settings."""
        try:
            options = Options()

            if self.config.headless:
                options.add_argument("--headless")

            # Performance optimizations
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")
            options.add_argument("--disable-gpu")
            options.add_argument("--disable-extensions")
            options.add_argument("--disable-plugins")
            options.add_argument("--disable-images")
            options.add_argument("--blink-settings=imagesEnabled=false")

            options.add_argument(
                "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            )

            options.add_argument("--window-size=1920,1080")

            self.driver = webdriver.Chrome(options=options)
            self.wait = WebDriverWait(self.driver, self.config.timeout)

            logger.info(
                f"{self.source_name}: Chrome WebDriver initialized successfully"
            )

        except Exception as e:
            logger.error(f"{self.source_name}: Failed to initialize WebDriver: {e}")
            raise ScrapingError(f"WebDriver initialization failed: {e}")

    def _scrape_page(self, url: str) -> List[JobDataModel]:
        """
        Scrape a single page of job listings.
        """
        try:
            logger.info(f"{self.source_name}: Scraping page: {url}")

            self.driver.get(url)
            time.sleep(3)

            current_url = self.driver.current_url
            if current_url != url:
                logger.warning(
                    f"{self.source_name}: Redirected from {url} to {current_url}"
                )

            page_source = self.driver.page_source
            from bs4 import BeautifulSoup

            soup = BeautifulSoup(page_source, "html.parser")

            job_elements = self._extract_job_listings(soup)

            if not job_elements:
                logger.warning(
                    f"{self.source_name}: No job listings found on page: {url}"
                )
                return []

            jobs_data = []
            for job_element in job_elements:
                try:
                    job_data = self._parse_job_data(job_element, url)
                    if job_data:
                        jobs_data.append(job_data)

                        if self.config.delay_between_jobs > 0:
                            time.sleep(self.config.delay_between_jobs)

                except Exception as e:
                    logger.error(f"{self.source_name}: Error parsing job element: {e}")
                    continue

            logger.info(
                f"{self.source_name}: Successfully parsed {len(jobs_data)} jobs from page"
            )
            return jobs_data

        except TimeoutException:
            logger.error(f"{self.source_name}: Timeout while scraping page: {url}")
            return []
        except Exception as e:
            logger.error(f"{self.source_name}: Error scraping page {url}: {e}")
            return []

    def scrape_jobs(self) -> List[JobDataModel]:
        """
        Main method to scrape jobs.
        Implements the common scraping logic while delegating specific parsing to child classes.
        """
        try:
            logger.info(
                f"{self.source_name}: Starting job scraping for '{self.config.keywords}' in '{self.config.location}'"
            )

            # Setup WebDriver
            self._setup_driver()

            all_jobs_data = []

            for page in range(1, self.config.max_pages + 1):
                try:
                    logger.info(
                        f"{self.source_name}: Scraping page {page}/{self.config.max_pages}"
                    )

                    url = self._generate_search_url(page)

                    page_jobs = self._scrape_page(url)

                    if not page_jobs:
                        logger.info(
                            f"{self.source_name}: No more jobs found on page {page}, stopping"
                        )
                        break

                    all_jobs_data.extend(page_jobs)

                    if len(all_jobs_data) >= self.config.max_jobs:
                        all_jobs_data = all_jobs_data[: self.config.max_jobs]
                        logger.info(
                            f"{self.source_name}: Reached maximum jobs limit ({self.config.max_jobs})"
                        )
                        break

                    if page < self.config.max_pages:
                        time.sleep(self.config.delay_between_pages)

                except Exception as e:
                    logger.error(f"{self.source_name}: Error scraping page {page}: {e}")
                    continue

            logger.info(
                f"{self.source_name}: Successfully scraped {len(all_jobs_data)} jobs from {self.config.max_pages} pages"
            )
            return all_jobs_data

        except Exception as e:
            logger.error(f"{self.source_name}: Scraping failed: {e}")
            raise ScrapingError(f"{self.source_name} scraping failed: {e}")

        finally:
            if self.driver:
                self.driver.quit()
                logger.info(f"{self.source_name}: WebDriver closed")

    def save_to_database(self, jobs_data: List[JobDataModel]) -> int:
        """
        Save scraped jobs to Django database.
        """
        saved_count = 0

        for job_data in jobs_data:
            try:
                existing_job = Job.objects.filter(
                    external_id=job_data.external_id, source=job_data.source
                ).first()

                if existing_job:
                    logger.debug(
                        f"{self.source_name}: Job {job_data.external_id} already exists, skipping"
                    )
                    continue

                job = Job.objects.create(
                    external_id=job_data.external_id,
                    source=job_data.source,
                    title=job_data.title,
                    company=job_data.company,
                    location=job_data.location,
                    description=job_data.description,
                    job_type=job_data.job_type,
                    url=job_data.url,
                    posted_at=job_data.posted_at,
                    scraped_at=job_data.scraped_at,
                )

                saved_count += 1
                logger.debug(
                    f"{self.source_name}: Saved job {job_data.external_id} to database"
                )

            except Exception as e:
                logger.error(
                    f"{self.source_name}: Error saving job {job_data.external_id}: {e}"
                )
                continue

        logger.info(
            f"{self.source_name}: Successfully saved {saved_count} jobs to database"
        )
        return saved_count

    def run(self) -> int:
        """
        Convenience method to scrape jobs and save to database.
        """
        try:
            # Scrape jobs
            jobs_data = self.scrape_jobs()

            # Save to database
            saved_count = self.save_to_database(jobs_data)

            return saved_count

        except Exception as e:
            logger.error(f"{self.source_name}: Scraping task failed: {e}")
            raise


def create_scraper(source: str, config: ScrapingConfig) -> BaseJobScraper:
    """
    Factory function to create appropriate scraper based on source.
    """
    source = source.lower()

    if source == "linkedin":
        from job_aggregator.app.scrapers.linkedin_scraper import LinkedInScraper

        return LinkedInScraper(config)
    elif source == "naukri":
        from job_aggregator.app.scrapers.naukri_scraper import NaukriScraper

        return NaukriScraper(config)
    else:
        raise ValueError(f"Unsupported source: {source}")
