from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from job_aggregator.app.models import Job, SavedJob
from job_aggregator.app.caches.redis_wrapper import RedisWrapper


class Command(BaseCommand):
    help = "Prune old jobs that have no interactions"

    def add_arguments(self, parser):
        parser.add_argument(
            "--days",
            type=int,
            default=90,
            help="Remove jobs older than this many days (default: 90)",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Show what would be deleted without actually deleting",
        )

    def handle(self, *args, **options):
        days_old = options["days"]
        dry_run = options["dry_run"]

        cutoff_date = timezone.now() - timedelta(days=days_old)

        self.stdout.write(
            f"Looking for jobs older than {cutoff_date} ({days_old} days)"
        )
        old_jobs = Job.objects.filter(created_at__lt=cutoff_date)

        jobs_with_interactions = SavedJob.objects.values_list(
            "job_id", flat=True
        ).distinct()
        jobs_to_delete = old_jobs.exclude(id__in=jobs_with_interactions)
        count = jobs_to_delete.count()

        if count == 0:
            self.stdout.write(self.style.SUCCESS("No old jobs to prune"))
            return

        self.stdout.write(f"Found {count} old jobs to prune")

        if dry_run:
            self.stdout.write("DRY RUN - No jobs will be deleted")
            for job in jobs_to_delete[:10]:  # Show first 10
                self.stdout.write(
                    f"  - {job.title} at {job.company} ({job.created_at})"
                )
            if count > 10:
                self.stdout.write(f"  ... and {count - 10} more")
        else:
            # Show what will be deleted
            self.stdout.write("Jobs to be deleted:")
            for job in jobs_to_delete[:10]:
                self.stdout.write(
                    f"  - {job.title} at {job.company} ({job.created_at})"
                )
            if count > 10:
                self.stdout.write(f"  ... and {count - 10} more")

            # Confirm deletion
            confirm = input(f"\nDelete {count} old jobs? (yes/no): ")
            if confirm.lower() == "yes":
                # Delete jobs
                jobs_to_delete.delete()

                # Invalidate caches
                cache_wrapper = RedisWrapper()
                
                # Invalidate job search caches - use a default search params for invalidation
                default_search_params = {"keywords": "", "page": 1, "limit": 20}
                job_search_handler = cache_wrapper.get_job_search_handler(default_search_params)
                job_search_handler.invalidate_configuration()

                recent_jobs_handler = cache_wrapper.get_recent_jobs_handler()
                recent_jobs_handler.invalidate_configuration()

                job_stats_handler = cache_wrapper.get_job_stats_handler()
                job_stats_handler.invalidate_configuration()

                self.stdout.write(
                    self.style.SUCCESS(f"Successfully pruned {count} old jobs")
                )
            else:
                self.stdout.write("Operation cancelled")
