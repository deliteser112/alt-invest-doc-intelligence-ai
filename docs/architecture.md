# Architecture Documentation

## System Architecture Overview

The Alternative Investments Document Intelligence Platform is built using a modern microservices architecture with the following key components:

### High-Level Architecture

```mermaid
graph TB
    subgraph "Frontend Layer"
        UI[React Frontend]
    end
    
    subgraph "API Layer"
        API[FastAPI Backend]
    end
    
    subgraph "Processing Layer"
        PROC[Document Processor]
        CLASS[Document Classifier]
        EXTRACT[Field Extractor]
    end
    
    subgraph "AI Services"
        OPENAI[OpenAI API]
        EMBED[Embeddings Service]
    end
    
    subgraph "Data Layer"
        WEAVIATE[Weaviate Vector DB]
        POSTGRES[PostgreSQL]
        REDIS[Redis Cache]
    end
    
    UI --> API
    API --> PROC
    API --> CLASS
    API --> EXTRACT
    API --> WEAVIATE
    CLASS --> OPENAI
    EXTRACT --> OPENAI
    WEAVIATE --> EMBED
    API --> POSTGRES
    API --> REDIS
```

### Document Processing Pipeline

```mermaid
sequenceDiagram
    participant U as User
    participant F as Frontend
    participant A as API
    participant P as Processor
    participant C as Classifier
    participant E as Extractor
    participant W as Weaviate
    
    U->>F: Upload Document
    F->>A: POST /documents/upload
    A->>P: Process Document
    P-->>A: Extract Text
    A->>C: Classify Document
    C->>C: OpenAI Classification
    C-->>A: Document Type + Confidence
    A->>E: Extract Fields
    E->>E: OpenAI Extraction
    E-->>A: Structured Data
    A->>W: Store Document + Vectors
    W-->>A: Vector ID
    A-->>F: Processing Complete
    F-->>U: Success Notification
```

### RAG Query Flow

```mermaid
sequenceDiagram
    participant U as User
    participant F as Frontend
    participant A as API
    participant R as RAG Service
    participant W as Weaviate
    participant O as OpenAI
    
    U->>F: Enter Query
    F->>A: POST /documents/search
    A->>R: Process Query
    R->>W: Vector Search
    W-->>R: Similar Documents
    R->>O: Generate Insights
    O-->>R: AI Insights
    R-->>A: Search Results + Insights
    A-->>F: Formatted Response
    F-->>U: Display Results
```

## Component Details

### 1. Frontend (React)
- **Technology**: React 18 with Ant Design
- **Features**: Document upload, search interface, analytics dashboard
- **State Management**: React hooks and context
- **Real-time Updates**: Polling for processing status

### 2. API Layer (FastAPI)
- **Technology**: FastAPI with async/await
- **Features**: RESTful API, automatic OpenAPI docs, async processing
- **Authentication**: API key based (configurable)
- **Rate Limiting**: Configurable per endpoint

### 3. Document Processing Services

#### Document Processor
- **Purpose**: Extract text from various file formats
- **Supported Formats**: PDF, TXT, DOCX
- **Validation**: File size, type, and content validation
- **Error Handling**: Graceful failure with detailed error messages

#### Document Classifier
- **Purpose**: AI-powered document type classification
- **Technology**: OpenAI GPT-4
- **Types**: Capital Call, Distribution, Valuation, Quarterly Update
- **Confidence Scoring**: 0.0 to 1.0 confidence levels

#### Field Extractor
- **Purpose**: Extract structured data from documents
- **Technology**: OpenAI GPT-4 with structured prompts
- **Output**: JSON with confidence scores per field
- **Validation**: Type checking and range validation

### 4. Vector Database (Weaviate)
- **Purpose**: Semantic search and document retrieval
- **Vectorization**: OpenAI text-embedding-3-large
- **Features**: Hybrid search, filtering, similarity scoring
- **Scalability**: Horizontal scaling support

### 5. RAG Service
- **Purpose**: Intelligent document querying and insights
- **Features**: Context-aware search, relevance scoring, AI insights
- **Integration**: Combines vector search with LLM generation

## Data Flow

### Document Ingestion Flow
1. User uploads document via frontend
2. Document processor validates and extracts text
3. Classifier determines document type using AI
4. Field extractor pulls structured data
5. Document and vectors stored in Weaviate
6. Processing status updated in real-time

### Search and Query Flow
1. User enters natural language query
2. Query vectorized using OpenAI embeddings
3. Weaviate performs similarity search
4. Results ranked by similarity score
5. AI generates insights from context
6. Formatted results returned to user

## Scalability Considerations

### Horizontal Scaling
- **API Layer**: Multiple FastAPI instances behind load balancer
- **Vector Database**: Weaviate cluster for high availability
- **Caching**: Redis cluster for distributed caching

### Performance Optimization
- **Async Processing**: Background tasks for heavy operations
- **Caching Strategy**: Redis for frequently accessed data
- **Connection Pooling**: Database connection optimization
- **CDN**: Static asset delivery optimization

## Security Architecture

### Authentication & Authorization
- API key based authentication
- Role-based access control (configurable)
- CORS configuration for frontend access

### Data Protection
- Input validation and sanitization
- File upload security scanning
- Sensitive data encryption at rest
- Secure API communication (HTTPS)

### Monitoring & Observability
- Health check endpoints
- Application metrics collection
- Error logging and alerting
- Performance monitoring

## Deployment Architecture

### Development Environment
- Docker Compose for local services
- Hot reloading for development
- Mock services for testing

### Production Environment
- Kubernetes deployment (recommended)
- Load balancer configuration
- SSL/TLS termination
- Monitoring and alerting setup

## Technology Stack

### Backend
- **Framework**: FastAPI
- **Language**: Python 3.11+
- **Database**: PostgreSQL + Weaviate
- **Cache**: Redis
- **AI**: OpenAI GPT-4 + Embeddings

### Frontend
- **Framework**: React 18
- **UI Library**: Ant Design
- **State Management**: React Hooks
- **HTTP Client**: Axios

### Infrastructure
- **Containerization**: Docker
- **Orchestration**: Docker Compose / Kubernetes
- **Monitoring**: Prometheus + Grafana (recommended)
- **Logging**: Structured logging with JSON

## Future Enhancements

### Planned Features
- Multi-modal document processing (images, tables)
- Advanced analytics and reporting
- Real-time collaboration features
- Enterprise SSO integration
- Advanced RAG with multiple data sources

### Scalability Improvements
- Microservices decomposition
- Event-driven architecture
- Advanced caching strategies
- Database sharding
- CDN integration
