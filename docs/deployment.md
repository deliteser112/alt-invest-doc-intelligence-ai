# Deployment Guide

## Overview

This guide covers deploying the Alternative Investments Document Intelligence Platform in various environments.

## Prerequisites

- Docker and Docker Compose
- OpenAI API key
- Minimum 8GB RAM
- 50GB disk space
- Network access to OpenAI API

## Environment Setup

### 1. Development Environment

```bash
# Clone repository
git clone <repository-url>
cd alt-invest-doc-intelligence

# Copy environment file
cp env.example .env

# Edit environment variables
nano .env
```

Required environment variables:
```bash
OPENAI_API_KEY=your_openai_api_key_here
WEAVIATE_URL=http://localhost:8080
DATABASE_URL=postgresql://user:password@localhost:5432/alt_invest_db
REDIS_URL=redis://localhost:6379
DEBUG=True
```

### 2. Production Environment

```bash
# Set production environment variables
export OPENAI_API_KEY=your_production_key
export WEAVIATE_URL=https://your-weaviate-cluster.com
export DATABASE_URL=postgresql://user:password@prod-db:5432/alt_invest_db
export REDIS_URL=redis://prod-redis:6379
export DEBUG=False
export LOG_LEVEL=WARNING
```

## Docker Deployment

### Quick Start

```bash
# Start all services
docker-compose up -d

# Check service status
docker-compose ps

# View logs
docker-compose logs -f
```

### Production Deployment

1. **Create production compose file:**

```yaml
# docker-compose.prod.yml
version: '3.8'

services:
  app:
    build: .
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - WEAVIATE_URL=${WEAVIATE_URL}
      - DATABASE_URL=${DATABASE_URL}
      - REDIS_URL=${REDIS_URL}
      - DEBUG=False
      - LOG_LEVEL=WARNING
    restart: unless-stopped
    ports:
      - "8000:8000"
    depends_on:
      - weaviate
      - postgres
      - redis

  weaviate:
    image: semitechnologies/weaviate:1.21.0
    environment:
      QUERY_DEFAULTS_LIMIT: 25
      AUTHENTICATION_ANONYMOUS_ACCESS_ENABLED: 'false'
      AUTHENTICATION_APIKEY_ENABLED: 'true'
      AUTHENTICATION_APIKEY_ALLOWED_KEYS: ${WEAVIATE_API_KEY}
      PERSISTENCE_DATA_PATH: '/var/lib/weaviate'
      DEFAULT_VECTORIZER_MODULE: 'text2vec-openai'
      ENABLE_MODULES: 'text2vec-openai,generative-openai'
    volumes:
      - weaviate_data:/var/lib/weaviate
    restart: unless-stopped

  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_DB: alt_invest_db
      POSTGRES_USER: alt_invest_user
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data
    restart: unless-stopped

volumes:
  weaviate_data:
  postgres_data:
  redis_data:
```

2. **Deploy with production config:**

```bash
docker-compose -f docker-compose.prod.yml up -d
```

## Kubernetes Deployment

### 1. Create Namespace

```yaml
# k8s/namespace.yaml
apiVersion: v1
kind: Namespace
metadata:
  name: alt-invest-doc-intel
```

### 2. ConfigMap

```yaml
# k8s/configmap.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: app-config
  namespace: alt-invest-doc-intel
data:
  WEAVIATE_URL: "http://weaviate-service:8080"
  REDIS_URL: "redis://redis-service:6379"
  DEBUG: "False"
  LOG_LEVEL: "INFO"
```

### 3. Secret

```yaml
# k8s/secret.yaml
apiVersion: v1
kind: Secret
metadata:
  name: app-secrets
  namespace: alt-invest-doc-intel
type: Opaque
data:
  OPENAI_API_KEY: <base64-encoded-key>
  DATABASE_URL: <base64-encoded-url>
  WEAVIATE_API_KEY: <base64-encoded-key>
```

### 4. Deployment

```yaml
# k8s/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: alt-invest-app
  namespace: alt-invest-doc-intel
spec:
  replicas: 3
  selector:
    matchLabels:
      app: alt-invest-app
  template:
    metadata:
      labels:
        app: alt-invest-app
    spec:
      containers:
      - name: app
        image: alt-invest-doc-intel:latest
        ports:
        - containerPort: 8000
        envFrom:
        - configMapRef:
            name: app-config
        - secretRef:
            name: app-secrets
        resources:
          requests:
            memory: "512Mi"
            cpu: "250m"
          limits:
            memory: "2Gi"
            cpu: "1000m"
        livenessProbe:
          httpGet:
            path: /api/v1/health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /api/v1/health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
```

### 5. Service

```yaml
# k8s/service.yaml
apiVersion: v1
kind: Service
metadata:
  name: alt-invest-service
  namespace: alt-invest-doc-intel
spec:
  selector:
    app: alt-invest-app
  ports:
  - port: 80
    targetPort: 8000
  type: LoadBalancer
```

### 6. Ingress

```yaml
# k8s/ingress.yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: alt-invest-ingress
  namespace: alt-invest-doc-intel
  annotations:
    nginx.ingress.kubernetes.io/rewrite-target: /
    cert-manager.io/cluster-issuer: "letsencrypt-prod"
spec:
  tls:
  - hosts:
    - alt-invest.yourdomain.com
    secretName: alt-invest-tls
  rules:
  - host: alt-invest.yourdomain.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: alt-invest-service
            port:
              number: 80
```

## Database Setup

### PostgreSQL

1. **Create database:**

```sql
CREATE DATABASE alt_invest_db;
CREATE USER alt_invest_user WITH PASSWORD 'secure_password';
GRANT ALL PRIVILEGES ON DATABASE alt_invest_db TO alt_invest_user;
```

2. **Run migrations:**

```bash
# The application will automatically create tables on startup
# Or run manually:
python scripts/migrate_database.py
```

### Weaviate

1. **Local setup:**
```bash
docker run -p 8080:8080 semitechnologies/weaviate:1.21.0
```

2. **Cloud setup:**
- Sign up at [Weaviate Cloud Services](https://console.weaviate.cloud/)
- Create a cluster
- Get API key and cluster URL

## Monitoring Setup

### Prometheus + Grafana

1. **Install Prometheus:**

```yaml
# monitoring/prometheus.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: prometheus-config
data:
  prometheus.yml: |
    global:
      scrape_interval: 15s
    scrape_configs:
    - job_name: 'alt-invest-app'
      static_configs:
      - targets: ['alt-invest-service:80']
```

2. **Install Grafana:**

```bash
helm install grafana grafana/grafana
```

3. **Configure dashboards:**
- Import dashboard templates
- Set up alerts for key metrics

### Application Monitoring

The application includes built-in monitoring:

- Health check endpoint: `/api/v1/health`
- Metrics endpoint: `/api/v1/metrics`
- Processing status tracking
- Error logging and alerting

## Security Configuration

### 1. API Security

```python
# Add to src/config.py
API_KEY_HEADER = "X-API-Key"
REQUIRED_API_KEY = "your-secure-api-key"
```

### 2. CORS Configuration

```python
# Update in src/main.py
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://yourdomain.com"],  # Production domains only
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)
```

### 3. Rate Limiting

```python
# Add rate limiting middleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Apply to endpoints
@limiter.limit("10/minute")
async def upload_document(...):
    pass
```

## Backup and Recovery

### 1. Database Backup

```bash
# PostgreSQL backup
pg_dump -h localhost -U alt_invest_user alt_invest_db > backup.sql

# Restore
psql -h localhost -U alt_invest_user alt_invest_db < backup.sql
```

### 2. Weaviate Backup

```bash
# Export schema and data
curl -X GET "http://localhost:8080/v1/schema" > schema.json
curl -X GET "http://localhost:8080/v1/objects" > objects.json

# Import
curl -X POST "http://localhost:8080/v1/schema" -d @schema.json
curl -X POST "http://localhost:8080/v1/batch/objects" -d @objects.json
```

### 3. Application Data

```bash
# Backup uploads and logs
tar -czf app-data-backup.tar.gz uploads/ logs/

# Restore
tar -xzf app-data-backup.tar.gz
```

## Scaling Considerations

### Horizontal Scaling

1. **Load Balancer Configuration:**
```nginx
upstream alt_invest_backend {
    server app1:8000;
    server app2:8000;
    server app3:8000;
}

server {
    listen 80;
    location / {
        proxy_pass http://alt_invest_backend;
    }
}
```

2. **Database Scaling:**
- Read replicas for PostgreSQL
- Weaviate cluster for high availability
- Redis cluster for distributed caching

3. **File Storage:**
- Use cloud storage (S3, GCS) for uploaded files
- Implement CDN for static assets

### Performance Optimization

1. **Caching Strategy:**
```python
# Redis caching for frequent queries
@cache(expire=300)  # 5 minutes
async def get_document_summary(document_id: str):
    pass
```

2. **Database Optimization:**
- Connection pooling
- Query optimization
- Indexing strategy

3. **Vector Search Optimization:**
- Weaviate index tuning
- Batch processing
- Async operations

## Troubleshooting

### Common Issues

1. **Weaviate Connection Issues:**
```bash
# Check Weaviate status
curl http://localhost:8080/v1/meta

# Check logs
docker logs weaviate-container
```

2. **Database Connection Issues:**
```bash
# Test database connection
psql -h localhost -U alt_invest_user -d alt_invest_db -c "SELECT 1;"

# Check connection pool
docker exec -it postgres-container psql -U alt_invest_user -d alt_invest_db -c "SELECT * FROM pg_stat_activity;"
```

3. **OpenAI API Issues:**
```bash
# Test API key
curl -H "Authorization: Bearer $OPENAI_API_KEY" https://api.openai.com/v1/models
```

### Log Analysis

```bash
# Application logs
docker-compose logs -f app

# Search for errors
docker-compose logs app | grep ERROR

# Monitor specific service
docker-compose logs -f weaviate
```

### Performance Monitoring

```bash
# Check resource usage
docker stats

# Monitor API response times
curl -w "@curl-format.txt" -o /dev/null -s "http://localhost:8000/api/v1/health"

# Database performance
docker exec -it postgres-container psql -U alt_invest_user -d alt_invest_db -c "SELECT * FROM pg_stat_statements;"
```

## Maintenance

### Regular Tasks

1. **Database Maintenance:**
```sql
-- Vacuum and analyze
VACUUM ANALYZE;

-- Check table sizes
SELECT schemaname,tablename,pg_size_pretty(size) as size
FROM (
  SELECT schemaname,tablename,pg_total_relation_size(schemaname||'.'||tablename) as size
  FROM pg_tables
  WHERE schemaname = 'public'
) t
ORDER BY size DESC;
```

2. **Log Rotation:**
```bash
# Configure logrotate
cat > /etc/logrotate.d/alt-invest << EOF
/var/log/alt-invest/*.log {
    daily
    missingok
    rotate 30
    compress
    delaycompress
    notifempty
    create 644 app app
}
EOF
```

3. **Backup Schedule:**
```bash
# Add to crontab
0 2 * * * /path/to/backup-script.sh
```

## Support

For deployment issues:
1. Check logs: `docker-compose logs -f`
2. Verify environment variables
3. Test individual services
4. Check network connectivity
5. Review resource usage

For production support:
- Monitor application metrics
- Set up alerting
- Implement automated backups
- Plan for disaster recovery
