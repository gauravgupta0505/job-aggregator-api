# Job Aggregator API

A distributed job aggregation platform built with Django REST Framework that automatically collects, processes, and serves job postings from multiple sources through a scalable microservices architecture.

## What This Is

This is a job aggregation API that solves the problem of manually checking multiple job boards. Instead of visiting LinkedIn, Naukri, and other sites individually, this platform automatically scrapes job postings and provides a clean API for your applications.

## Architecture Overview

This API implements a layered architecture with clear separation of concerns:

### Core Components

- **Web Scraping Engine**: Automated job collection from LinkedIn, Naukri, and other sources using Selenium WebDriver
- **REST API Layer**: Django REST Framework with Pydantic validation for type-safe request/response handling
- **Caching Layer**: Redis-based caching with custom cache handlers for optimal performance
- **Background Processing**: Celery task queue for asynchronous job processing and data maintenance
- **Database Layer**: PostgreSQL with optimized indexing and full-text search capabilities

### How Data Flows

1. **Scraping**: Selenium-based scrapers collect job data from multiple sources
2. **Processing**: Jobs are validated, deduplicated, and enriched with metadata
3. **Storage**: Data is stored in PostgreSQL with optimized indexes and search vectors
4. **Caching**: Redis caches frequently accessed data using custom cache handlers
5. **API**: REST endpoints serve data with Pydantic validation and pagination
6. **Background Tasks**: Celery workers handle data cleanup, cache warming, and maintenance

## Tech Stack

### Backend Framework

- **Django 5+**: Web framework with ORM and admin interface
- **Django REST Framework**: API development with serializers and viewsets
- **Pydantic**: Data validation and serialization for API models
- **Celery**: Asynchronous task processing with Redis broker
- **PostgreSQL**: Primary database with full-text search and JSON fields

### Development & Deployment

- **Python 3.13**
- **Docker**
- **Gunicorn**

### Monitoring & Logging

- **Celery Monitoring**: Task queue monitoring and management
- **Structured Logging**: Comprehensive logging with different levels
- **Health Checks**: API health monitoring endpoints

## Key Features

### Job Management

- **Multi-source Scraping**: Automated collection from LinkedIn, and Naukri
- **Smart Deduplication**: Prevents duplicate job entries across sources
- **Advanced Search**: Full-text search with filters (location, salary, experience, etc.)

### API Capabilities

- **RESTful Design**
- **Pagination**: Efficient data pagination for large datasets
- **Filtering**: Advanced filtering by multiple criteria
- **Export Functionality**: CSV export with background processing
- **Authentication**: Token-based authentication with user management

### Performance Optimizations

- **Redis Caching**: Multi-level caching for frequently accessed data (Normal, and Read-through caches)
- **Database Optimization**: Proper indexing and query optimization
- **Background Processing**: Asynchronous task execution
- **Connection Pooling**: Efficient resource utilization

## Getting Started

### Prerequisites

- Python 3.13+
- PostgreSQL 15+
- Redis 7+
- Chrome/Chromium (for web scraping)

### Setup Steps

1. **Clone and Setup**

```bash
git clone <your-repo-url>
cd job-aggregator-api

# Create virtual environment
python -m venv venv
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

2. **Database Setup**

```bash
# Run migrations
python manage.py migrate

# Create admin user
python manage.py createsuperuser
```

3. **Environment Configuration**

Create a `.env` file in the root directory:

```env
DEBUG=True
DJANGO_SECRET_KEY=your-secret-key-here
DB_NAME=job_aggregator
DB_USER=postgres
DB_PASSWORD=your-password
DB_HOST=localhost
DB_PORT=5432
REDIS_URL=redis://localhost:6379/0
```

4. **Start Services**

```bash
# Terminal 1: Start Redis
redis-server

# Terminal 2: Start Celery worker (Windows: add --pool=solo)
celery -A job_aggregator worker --loglevel=info --pool=solo

# Terminal 3: Start Django server
python manage.py runserver
```

5. **Test It Out**

- API: http://localhost:8000/job-aggregator/
- Admin: http://localhost:8000/admin/
- API Docs: http://localhost:8000/job-aggregator/docs/

## API Endpoints

### Authentication

- `POST /auth/login/` - User login
- `POST /auth/register/` - User registration
- `GET /auth/user/` - Get user profile

### Job Management

- `GET /jobs/` - Search jobs with filters
- `GET /jobs/{id}/` - Get job details
- `GET /jobs/recent/` - Get recent jobs
- `GET /jobs/stats/` - Get job statistics

### Saved Jobs

- `POST /jobs/{id}/save/` - Save a job
- `GET /jobs/saved/` - List saved jobs
- `PUT /jobs/saved/{id}/` - Update saved job
- `POST /jobs/saved/{id}/mark_applied/` - Mark job as applied

### Exports

- `POST /jobs/export/` - Create export job
- `GET /jobs/export/{id}/` - Get export status

## Development

### Project Structure

```
job-aggregator-api/
├── job_aggregator/
│   ├── app/
│   │   ├── scrapers/          # Web scraping logic
│   │   │   ├── base_scraper.py    # Abstract base scraper
│   │   │   ├── linkedin_scraper.py # LinkedIn scraper
│   │   │   └── naukri_scraper.py   # Naukri scraper
│   │   ├── views/             # API endpoints
│   │   │   ├── auth.py            # Authentication views
│   │   │   ├── jobs.py            # Job-related views
│   │   │   └── saved_jobs.py      # Saved job views
│   │   ├── controllers/       # Business logic layer
│   │   │   ├── jobs_controller.py     # Job operations
│   │   │   ├── saved_jobs_controller.py # Saved job operations
│   │   │   └── exports_controller.py   # Export operations
│   │   ├── models/            # Database models
│   │   │   ├── __init__.py
│   │   │   └── models.py          # DB models
│   │   ├── caches/            # Redis caching layer
│   │   │   ├── redis_wrapper.py       # Redis client wrapper
│   │   │   ├── view_cache_handlers.py # Cache handlers
│   │   │   └── abstract_cache_handler.py # Base cache handler
│   │   ├── schemas/           # Pydantic models
│   │   │   └── pydantic/          # API request/response models
│   │   ├── tasks.py
│   │   └── exceptions.py
│   ├── management/commands/
│   ├── celery.py
│   └── settings.py
├── requirements.txt
├── docker-compose.yml
└── README.md
```

### Adding New Scrapers

To add support for a new job site:

1. Create a new scraper file in `app/scrapers/`
2. Inherit from `BaseJobScraper`
3. Implement the required methods:
4. Add the scraper to the factory function in `base_scraper.py`

### Cache Handler Pattern

The application uses a custom cache handler pattern for consistent caching. Here's how it works:

```python
# Example cache handler usage
cache_wrapper = RedisWrapper()
job_search_handler = cache_wrapper.get_job_search_handler(search_params)
cached_data = job_search_handler.get_configuration()
```

This pattern ensures that all cache operations follow the same structure and can be easily managed and invalidated.

Additionaly support for read-through caches is also present.

## Production Deployment

### Docker (Recommended)

The easiest way to deploy is using Docker:

```bash
# Build and start services
docker-compose up -d

# View logs
docker-compose logs -f
```

### Manual Setup

For manual deployment:

```bash
# Install production dependencies
pip install gunicorn

# Run with Gunicorn
gunicorn job_aggregator.wsgi:application --bind 0.0.0.0:8000 --workers 4
```
