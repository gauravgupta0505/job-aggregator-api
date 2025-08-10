import logging
from typing import List, Optional, Any
from datetime import datetime, date
from bs4 import BeautifulSoup

from job_aggregator.app.scrapers.base_scraper import (
    BaseJobScraper,
    JobDataModel,
    ScrapingConfig,
)

logger = logging.getLogger(__name__)


class NaukriScraper(BaseJobScraper):

    def __init__(self, config: ScrapingConfig):
        super().__init__(config)
        self.base_url = "https://www.naukri.com"

    def _get_source_name(self) -> str:
        return "naukri"

    def _generate_search_url(self, page: int) -> str:
        keywords_clean = self.config.keywords.lower().replace(" ", "-")
        location_clean = self.config.location.lower().replace(" ", "-")

        if page == 1:
            return f"{self.base_url}/{keywords_clean}-jobs-in-{location_clean}"
        else:
            return f"{self.base_url}/{keywords_clean}-jobs-in-{location_clean}-{page}"

    def _extract_job_listings(self, soup: BeautifulSoup) -> List[Any]:
        try:
            job_listings = soup.find_all("div", class_="srp-jobtuple-wrapper")
            logger.debug(f"Naukri: Found {len(job_listings)} job listings on page")
            return job_listings
        except Exception as e:
            logger.error(f"Naukri: Error extracting job listings: {e}")
            return []

    def _extract_rating(self, rating_element) -> Optional[float]:
        try:
            if (
                rating_element is None
                or rating_element.find("span", class_="main-2") is None
            ):
                return None
            else:
                rating_text = rating_element.find("span", class_="main-2").text.strip()
                # Convert rating text to float (e.g., "4.2" -> 4.2)
                try:
                    return float(rating_text)
                except ValueError:
                    return None
        except Exception as e:
            logger.warning(f"Naukri: Error extracting rating: {e}")
            return None

    def _extract_tech_stack(self, tech_stack_element) -> List[str]:
        tech_stack = []
        try:
            if tech_stack_element and tech_stack_element.ul:
                for tech_item in tech_stack_element.ul.find_all(
                    "li", class_="dot-gt tag-li"
                ):
                    tech_name = tech_item.text.strip()
                    if tech_name:
                        tech_stack.append(tech_name)
        except Exception as e:
            logger.warning(f"Naukri: Error extracting tech stack: {e}")

        return tech_stack

    def _parse_job_data(
        self, job_element: Any, page_url: str
    ) -> Optional[JobDataModel]:

        try:
            job_soup = BeautifulSoup(str(job_element), "html.parser")

            # Extract job details from different rows
            row1 = job_soup.find("div", class_="row1")
            row2 = job_soup.find("div", class_="row2")
            row3 = job_soup.find("div", class_="row3")
            row4 = job_soup.find("div", class_="row4")
            row5 = job_soup.find("div", class_="row5")

            if not all([row1, row2, row3]):
                logger.warning(
                    "Naukri: Missing required job data elements, skipping job"
                )
                return None

            # Extract basic job information
            job_title = row1.a.text.strip() if row1.a else "Unknown Title"
            company_name = (
                row2.span.a.text.strip()
                if row2.span and row2.span.a
                else "Unknown Company"
            )
            rating = self._extract_rating(row2.span)

            # Extract job details
            job_details = row3.find("div", class_="job-details")
            experience = "Unknown"
            location = "Unknown"

            if job_details:
                exp_wrap = job_details.find("span", class_="exp-wrap")
                if exp_wrap and exp_wrap.span and exp_wrap.span.span:
                    experience = exp_wrap.span.span.text.strip()

                loc_wrap = job_details.find("span", class_="loc-wrap ver-line")
                if loc_wrap and loc_wrap.span and loc_wrap.span.span:
                    location = loc_wrap.span.span.text.strip()

            # Extract minimum requirements
            min_requirements = "Not specified"
            if row4 and row4.span:
                min_requirements = row4.span.text.strip()

            # Extract tech stack
            tech_stack = self._extract_tech_stack(row5)

            # Generate job ID (using title and company as unique identifier)
            job_id = f"naukri_{abs(hash(f'{job_title}_{company_name}'))}"

            # Build description
            description_parts = []
            if experience != "Unknown":
                description_parts.append(f"Experience: {experience}")
            if min_requirements != "Not specified":
                description_parts.append(f"Requirements: {min_requirements}")
            if tech_stack:
                description_parts.append(f"Tech Stack: {', '.join(tech_stack)}")

            description = (
                "\n".join(description_parts)
                if description_parts
                else "No additional details available"
            )

            # Create job data object using Pydantic model
            job_data = JobDataModel(
                external_id=job_id,
                source="naukri",
                title=job_title,
                company=company_name,
                location=location,
                description=description,
                job_type=experience,
                experience=experience,
                skills=tech_stack,
                requirements=(
                    [min_requirements] if min_requirements != "Not specified" else []
                ),
                rating=rating,
                url=page_url,
                raw_data={
                    "row1": str(row1) if row1 else None,
                    "row2": str(row2) if row2 else None,
                    "row3": str(row3) if row3 else None,
                    "row4": str(row4) if row4 else None,
                    "row5": str(row5) if row5 else None,
                },
            )

            logger.debug(f"Naukri: Parsed job: {job_title} at {company_name}")
            return job_data

        except Exception as e:
            logger.error(f"Naukri: Error parsing job data: {e}")
            return None


def scrape_naukri_jobs(keywords: str, location: str, max_pages: int = 10) -> int:
    config = ScrapingConfig(keywords=keywords, location=location, max_pages=max_pages)

    scraper = NaukriScraper(config)

    try:
        return scraper.run()
    except Exception as e:
        logger.error(f"Naukri scraping task failed: {e}")
        raise
