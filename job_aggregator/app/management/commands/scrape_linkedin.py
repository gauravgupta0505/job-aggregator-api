"""
Django management command to scrape LinkedIn jobs using the new class-based architecture.
Usage: python manage.py scrape_linkedin --keywords "data scientist" --location "New York" --max-jobs 50 --max-pages 5
"""

from django.core.management.base import BaseCommand, CommandError
import logging

from job_aggregator.app.scrapers.linkedin_scraper import LinkedInScraper
from job_aggregator.app.scrapers.base_scraper import ScrapingConfig

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Scrape LinkedIn jobs using the new class-based scraper architecture"

    def add_arguments(self, parser):
        parser.add_argument(
            "--keywords", 
            type=str, 
            required=True, 
            help="Job search keywords"
        )
        parser.add_argument(
            "--location", 
            type=str, 
            required=True, 
            help="Job location"
        )
        parser.add_argument(
            "--max-jobs",
            type=int,
            default=50,
            help="Maximum number of jobs to scrape (default: 50)",
        )
        parser.add_argument(
            "--max-pages",
            type=int,
            default=5,
            help="Maximum number of pages to scrape (default: 5)",
        )
        parser.add_argument(
            "--delay-jobs",
            type=int,
            default=2,
            help="Delay between job scrapes in seconds (default: 2)",
        )
        parser.add_argument(
            "--delay-pages",
            type=int,
            default=3,
            help="Delay between page scrapes in seconds (default: 3)",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Show what would be scraped without actually scraping"
        )
        parser.add_argument(
            "--verbose",
            action="store_true",
            help="Enable verbose logging"
        )

    def handle(self, *args, **options):
        keywords = options["keywords"]
        location = options["location"]
        max_jobs = options["max_jobs"]
        max_pages = options["max_pages"]
        delay_jobs = options["delay_jobs"]
        delay_pages = options["delay_pages"]
        dry_run = options["dry_run"]
        verbose = options["verbose"]

        # Set logging level
        if verbose:
            logging.getLogger().setLevel(logging.DEBUG)

        self.stdout.write(
            self.style.SUCCESS(
                f'Starting LinkedIn scraping for "{keywords}" in "{location}"'
            )
        )
        self.stdout.write(
            f"Configuration: max_jobs={max_jobs}, max_pages={max_pages}, "
            f"delays: jobs={delay_jobs}s, pages={delay_pages}s"
        )

        if dry_run:
            self.stdout.write(
                self.style.WARNING("DRY RUN MODE - No actual scraping will occur")
            )

        try:
            # Create scraper configuration
            scraper_config = ScrapingConfig(
                keywords=keywords,
                location=location,
                max_jobs=max_jobs,
                max_pages=max_pages,
                delay_between_jobs=delay_jobs,
                delay_between_pages=delay_pages,
            )

            # Initialize scraper
            scraper = LinkedInScraper(scraper_config)

            if dry_run:
                # Show what would be scraped
                self.stdout.write("DRY RUN - Scraper configuration:")
                self.stdout.write(f"  Keywords: {scraper_config.keywords}")
                self.stdout.write(f"  Location: {scraper_config.location}")
                self.stdout.write(f"  Max Jobs: {scraper_config.max_jobs}")
                self.stdout.write(f"  Max Pages: {scraper_config.max_pages}")
                self.stdout.write(f"  Job Delay: {scraper_config.delay_between_jobs}s")
                self.stdout.write(f"  Page Delay: {scraper_config.delay_between_pages}s")
                
                # Show estimated results
                estimated_jobs = min(max_jobs, max_pages * 25)  # Assume ~25 jobs per page
                self.stdout.write(f"  Estimated jobs to scrape: {estimated_jobs}")
                
                return

            # Run scraper
            self.stdout.write("Initializing LinkedIn scraper...")
            
            # Show progress
            self.stdout.write("Starting job scraping...")
            self.stdout.write("This may take several minutes depending on the number of pages...")
            
            # Run the scraper
            saved_count = scraper.run()

            # Display results
            self.stdout.write(
                self.style.SUCCESS(
                    f"✅ LinkedIn scraping completed successfully!"
                )
            )
            self.stdout.write(f"📊 Jobs scraped and saved: {saved_count}")
            
            if saved_count > 0:
                self.stdout.write(
                    f" All jobs have been saved to the database"
                )
                
                # Show some statistics
                from job_aggregator.app.models import Job
                total_jobs = Job.objects.count()
                linkedin_jobs = Job.objects.filter(source='linkedin').count()
                
                self.stdout.write(f"📈 Database statistics:")
                self.stdout.write(f"  Total jobs in database: {total_jobs}")
                self.stdout.write(f"  LinkedIn jobs: {linkedin_jobs}")
                self.stdout.write(f"  Jobs from this scrape: {saved_count}")
            else:
                self.stdout.write(
                    self.style.WARNING("⚠️  No jobs were scraped. This could mean:")
                )
                self.stdout.write("   - No jobs found for the given criteria")
                self.stdout.write("   - Scraping was blocked or failed")
                self.stdout.write("   - Check the logs for more details")

        except Exception as e:
            logger.error(f"LinkedIn scraping failed: {e}")
            self.stdout.write(
                self.style.ERROR(f"❌ LinkedIn scraping failed: {e}")
            )
            
            # Provide helpful error information
            if "rate limit" in str(e).lower():
                self.stdout.write(
                    self.style.WARNING("💡 This might be a rate limiting issue. Try:")
                )
                self.stdout.write("   - Increasing delays between requests")
                self.stdout.write("   - Reducing max_pages or max_jobs")
                self.stdout.write("   - Waiting a few minutes before retrying")
            
            elif "authentication" in str(e).lower():
                self.stdout.write(
                    self.style.WARNING("💡 This might be an authentication issue. Check:")
                )
                self.stdout.write("   - Your LinkedIn credentials")
                self.stdout.write("   - Whether LinkedIn requires additional verification")
            
            raise CommandError(f"Scraping failed: {e}")