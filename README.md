# Alternative Investments Document Intelligence Platform

A modern, AI-native platform for financial institutions to automate ingestion, classification, extraction, normalization, storage, and presentation of unstructured alternative-investment documents using RAG (Retrieval-Augmented Generation) with Weaviate as the vector database.

## 🚀 Features

- **Document Ingestion**: Automated PDF, TXT, and DOCX processing
- **AI Classification**: OpenAI-powered document type detection
- **Field Extraction**: Structured data extraction from financial documents
- **Vector Search**: Weaviate-powered semantic search and retrieval
- **RAG Intelligence**: Context-aware document querying and insights generation
- **Modern UI**: React-based frontend with real-time processing status
- **Scalable Architecture**: Microservices-based design with Docker support

## 📋 Supported Document Types

- **Capital Call Notices**: Fund ID, Call Date, LP ID, Call Amount, Currency, Call Number
- **Distribution Notices**: Fund ID, Distribution Date, LP ID, Distribution Amount, Type (ROC, CI)
- **Valuation Reports**: Valuation Date, Methodology, Inputs (Discount Rate, Multiples), Final Valuation
- **Quarterly Updates**: Relevant KPIs and narrative highlights

## 🏗️ Architecture

### High-Level Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   React UI      │    │   FastAPI       │    │   Weaviate      │
│   Frontend      │◄──►│   Backend       │◄──►│   Vector DB     │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │
                                ▼
                       ┌─────────────────┐
                       │   OpenAI API    │
                       │   (GPT-4 +      │
                       │   Embeddings)   │
                       └─────────────────┘
```

### Core Components

1. **Document Processor**: Handles PDF text extraction and validation
2. **Document Classifier**: AI-powered document type classification
3. **Field Extractor**: Structured data extraction using OpenAI
4. **Weaviate Service**: Vector database operations and similarity search
5. **RAG Service**: Retrieval-Augmented Generation for intelligent querying
6. **FastAPI Backend**: RESTful API with async processing
7. **React Frontend**: Modern UI with real-time updates

## 🛠️ Installation & Setup

### Prerequisites

- Docker and Docker Compose
- OpenAI API key
- Python 3.11+ (for local development)
- Node.js 18+ (for frontend development)

### Quick Start with Docker

1. **Clone the repository**
   ```bash
   git clone https://github.com/deliteser112/alt-invest-doc-intelligence-ai.git
   cd alt-invest-doc-intelligence
   ```

2. **Set up environment variables**
   ```bash
   cp env.example .env
   # Edit .env and add your OpenAI API key
   ```

3. **Start the platform**
   ```bash
   docker-compose up -d
   ```

4. **Access the application**
   - Frontend: http://localhost:8000
   - API Documentation: http://localhost:8000/docs
   - Weaviate Console: http://localhost:8080

### Local Development

1. **Start supporting services**
   ```bash
   docker-compose -f docker-compose.dev.yml up -d
   ```

2. **Install Python dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Install frontend dependencies**
   ```bash
   cd frontend
   npm install
   ```

4. **Start the backend**
   ```bash
   python -m uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
   ```

5. **Start the frontend** (in another terminal)
   ```bash
   cd frontend
   npm start
   ```

## 📖 Usage

### 1. Upload Documents

- Navigate to the "Upload Documents" tab
- Drag and drop or click to upload PDF, TXT, or DOCX files
- Monitor real-time processing status
- Documents are automatically classified and processed

### 2. Search Documents

- Use the "Search Documents" tab to perform semantic searches
- Enter natural language queries
- View similarity scores and matched fields
- Generate AI-powered insights from search results

### 3. View Analytics

- Check document collection statistics
- Monitor processing health
- View document type distribution

## 🔧 Configuration

### Environment Variables

```bash
# OpenAI Configuration
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-4-turbo-preview
OPENAI_EMBEDDING_MODEL=text-embedding-3-large

# Weaviate Configuration
WEAVIATE_URL=http://localhost:8080
WEAVIATE_API_KEY=your_weaviate_api_key_here

# Database Configuration
DATABASE_URL=postgresql://user:password@localhost:5432/alt_invest_db

# Application Configuration
DEBUG=True
LOG_LEVEL=INFO
MAX_FILE_SIZE_MB=50
```

### API Endpoints

- `POST /api/v1/documents/upload` - Upload documents
- `GET /api/v1/documents/{id}/status` - Check processing status
- `POST /api/v1/documents/search` - Search documents
- `POST /api/v1/documents/insights` - Generate insights
- `GET /api/v1/analytics` - Get collection analytics
- `GET /api/v1/health` - Health check

## 🧪 Testing

### Run Tests

```bash
# Backend tests
pytest tests/

# Frontend tests
cd frontend
npm test
```

### Test Data

The platform includes synthetic test data generation for development and testing purposes.

## 📊 Monitoring & Observability

### Health Checks

- Application health: `/api/v1/health`
- Weaviate connectivity monitoring
- Processing status tracking
- Error logging and alerting

### Metrics

- Document processing throughput
- Search query performance
- Classification accuracy
- Vector database statistics

## 🚀 Deployment

### Production Deployment

1. **Configure production environment**
   ```bash
   # Set production environment variables
   export DEBUG=False
   export LOG_LEVEL=WARNING
   export WEAVIATE_API_KEY=your_production_key
   ```

2. **Deploy with Docker Compose**
   ```bash
   docker-compose -f docker-compose.prod.yml up -d
   ```

3. **Set up reverse proxy** (Nginx recommended)
4. **Configure SSL certificates**
5. **Set up monitoring and alerting**

### Scaling Considerations

- **Horizontal scaling**: Multiple app instances behind load balancer
- **Database scaling**: Weaviate cluster for high availability
- **Caching**: Redis for improved performance
- **CDN**: For static frontend assets

## 🔒 Security

- API key management and rotation
- Input validation and sanitization
- File upload security
- CORS configuration
- Rate limiting (recommended for production)

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For support and questions:
- Create an issue in the repository
- Check the documentation
- Review the API documentation at `/docs`

## 📚 Additional Documentation

- **[Architecture Documentation](docs/architecture.md)**: Detailed system architecture and design decisions
- **[Lessons Learned](docs/lessons_learned.md)**: Analysis of past attempts and failure patterns in the industry
- **[Vision Exploration](docs/vision_exploration.md)**: Strategic expansion opportunities beyond document processing
- **[Best Practices](docs/best_practices.md)**: Coding, deployment, monitoring, and CI/CD practices for highest uptime
- **[Deployment Guide](docs/deployment.md)**: Production deployment and scaling considerations

## 🔮 Future Enhancements

- **Additional Document Types**: ESG reports, fund performance analytics
- **Advanced Analytics**: Trend analysis, predictive insights
- **Multi-language Support**: International document processing
- **API Integrations**: Third-party financial data sources
- **Advanced RAG**: Multi-modal document processing (images, tables)
- **Real-time Processing**: WebSocket-based live updates
- **Enterprise Features**: Multi-tenant support, advanced security

## 📈 Performance Optimization

- **Vector Indexing**: Optimized Weaviate configuration
- **Caching Strategy**: Redis-based result caching
- **Async Processing**: Background task processing
- **Database Optimization**: Connection pooling and query optimization
- **Frontend Optimization**: Code splitting and lazy loading

---

Built with ❤️ for the alternative investments industry
