import React, { useState, useEffect } from 'react';
import { Layout, Menu, Card, Upload, Button, Input, Table, Tag, Progress, message, Tabs, Statistic, Row, Col } from 'antd';
import { UploadOutlined, SearchOutlined, FileTextOutlined, BarChartOutlined, HomeOutlined } from '@ant-design/icons';
import axios from 'axios';
import './index.css';

const { Header, Content, Sider } = Layout;
const { Search } = Input;
const { TabPane } = Tabs;

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1';

function App() {
  const [currentTab, setCurrentTab] = useState('upload');
  const [documents, setDocuments] = useState([]);
  const [searchResults, setSearchResults] = useState([]);
  const [insights, setInsights] = useState('');
  const [analytics, setAnalytics] = useState({});
  const [loading, setLoading] = useState(false);
  const [processingStatus, setProcessingStatus] = useState({});

  useEffect(() => {
    fetchAnalytics();
  }, []);

  const fetchAnalytics = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/analytics`);
      setAnalytics(response.data);
    } catch (error) {
      console.error('Failed to fetch analytics:', error);
    }
  };

  const handleUpload = async (file) => {
    const formData = new FormData();
    formData.append('file', file);

    try {
      setLoading(true);
      const response = await axios.post(`${API_BASE_URL}/documents/upload`, formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });

      message.success('Document uploaded successfully!');
      
      // Start polling for processing status
      pollProcessingStatus(response.data.document_id);
      
      // Refresh analytics
      fetchAnalytics();
    } catch (error) {
      message.error('Upload failed: ' + (error.response?.data?.detail || error.message));
    } finally {
      setLoading(false);
    }
  };

  const pollProcessingStatus = async (documentId) => {
    const pollInterval = setInterval(async () => {
      try {
        const response = await axios.get(`${API_BASE_URL}/documents/${documentId}/status`);
        const status = response.data;
        
        setProcessingStatus(prev => ({
          ...prev,
          [documentId]: status
        }));

        if (status.status === 'completed' || status.status === 'failed') {
          clearInterval(pollInterval);
          if (status.status === 'completed') {
            message.success('Document processing completed!');
          } else {
            message.error('Document processing failed: ' + status.errors.join(', '));
          }
        }
      } catch (error) {
        console.error('Failed to fetch processing status:', error);
        clearInterval(pollInterval);
      }
    }, 2000);
  };

  const handleSearch = async (query) => {
    if (!query.trim()) return;

    try {
      setLoading(true);
      const response = await axios.post(`${API_BASE_URL}/documents/search`, {
        query_text: query,
        limit: 10,
        similarity_threshold: 0.7
      });

      setSearchResults(response.data);
    } catch (error) {
      message.error('Search failed: ' + (error.response?.data?.detail || error.message));
    } finally {
      setLoading(false);
    }
  };

  const handleInsights = async (query) => {
    if (!query.trim()) return;

    try {
      setLoading(true);
      const response = await axios.post(`${API_BASE_URL}/documents/insights`, {
        query_text: query,
        limit: 10,
        similarity_threshold: 0.7
      });

      setInsights(response.data.insights);
      setSearchResults(response.data.search_results);
    } catch (error) {
      message.error('Insights generation failed: ' + (error.response?.data?.detail || error.message));
    } finally {
      setLoading(false);
    }
  };

  const getDocumentTypeColor = (type) => {
    const colors = {
      'capital_call_notice': 'blue',
      'distribution_notice': 'green',
      'valuation_report': 'orange',
      'quarterly_update': 'purple',
      'unknown': 'default'
    };
    return colors[type] || 'default';
  };

  const searchColumns = [
    {
      title: 'Document',
      dataIndex: 'document',
      key: 'document',
      render: (doc) => (
        <div>
          <div style={{ fontWeight: 'bold' }}>{doc.metadata.filename}</div>
          <div style={{ fontSize: '12px', color: '#666' }}>
            {doc.metadata.document_type}
          </div>
        </div>
      ),
    },
    {
      title: 'Type',
      dataIndex: 'document',
      key: 'type',
      render: (doc) => (
        <Tag color={getDocumentTypeColor(doc.metadata.document_type)}>
          {doc.metadata.document_type?.replace('_', ' ').toUpperCase()}
        </Tag>
      ),
    },
    {
      title: 'Similarity',
      dataIndex: 'similarity_score',
      key: 'similarity',
      render: (score) => (
        <span className="similarity-score">
          {(score * 100).toFixed(1)}%
        </span>
      ),
    },
    {
      title: 'Matched Fields',
      dataIndex: 'matched_fields',
      key: 'matched_fields',
      render: (fields) => (
        <div className="matched-fields">
          {fields.map(field => (
            <span key={field} className="matched-field">{field}</span>
          ))}
        </div>
      ),
    },
  ];

  const menuItems = [
    {
      key: 'upload',
      icon: <UploadOutlined />,
      label: 'Upload Documents',
    },
    {
      key: 'search',
      icon: <SearchOutlined />,
      label: 'Search Documents',
    },
    {
      key: 'analytics',
      icon: <BarChartOutlined />,
      label: 'Analytics',
    },
  ];

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Header style={{ background: '#001529', padding: '0 24px' }}>
        <div style={{ color: 'white', fontSize: '20px', fontWeight: 'bold' }}>
          Alternative Investments Document Intelligence
        </div>
      </Header>
      
      <Layout>
        <Sider width={200} style={{ background: '#fff' }}>
          <Menu
            mode="inline"
            selectedKeys={[currentTab]}
            style={{ height: '100%', borderRight: 0 }}
            items={menuItems}
            onClick={({ key }) => setCurrentTab(key)}
          />
        </Sider>
        
        <Layout style={{ padding: '24px' }}>
          <Content>
            <Tabs activeKey={currentTab} onChange={setCurrentTab}>
              <TabPane tab="Upload Documents" key="upload">
                <Card title="Upload New Document" style={{ marginBottom: 24 }}>
                  <Upload.Dragger
                    name="file"
                    multiple={false}
                    accept=".pdf,.txt,.docx"
                    customRequest={({ file }) => handleUpload(file)}
                    showUploadList={false}
                  >
                    <p className="ant-upload-drag-icon">
                      <UploadOutlined />
                    </p>
                    <p className="ant-upload-text">
                      Click or drag file to this area to upload
                    </p>
                    <p className="ant-upload-hint">
                      Support for PDF, TXT, and DOCX files
                    </p>
                  </Upload.Dragger>
                </Card>

                {Object.keys(processingStatus).length > 0 && (
                  <Card title="Processing Status">
                    {Object.entries(processingStatus).map(([docId, status]) => (
                      <div key={docId} style={{ marginBottom: 16 }}>
                        <div style={{ marginBottom: 8 }}>
                          <strong>Document ID:</strong> {docId}
                        </div>
                        <Progress
                          percent={status.progress_percentage}
                          status={status.status === 'failed' ? 'exception' : 'active'}
                        />
                        <div style={{ marginTop: 8, fontSize: '12px', color: '#666' }}>
                          {status.current_step}
                        </div>
                        {status.errors.length > 0 && (
                          <div style={{ marginTop: 8, color: '#ff4d4f' }}>
                            Errors: {status.errors.join(', ')}
                          </div>
                        )}
                      </div>
                    ))}
                  </Card>
                )}
              </TabPane>

              <TabPane tab="Search Documents" key="search">
                <Card title="Search Documents" style={{ marginBottom: 24 }}>
                  <Search
                    placeholder="Enter your search query..."
                    enterButton="Search"
                    size="large"
                    onSearch={handleSearch}
                    loading={loading}
                  />
                </Card>

                <Card title="Generate Insights" style={{ marginBottom: 24 }}>
                  <Search
                    placeholder="Enter query for insights generation..."
                    enterButton="Generate Insights"
                    size="large"
                    onSearch={handleInsights}
                    loading={loading}
                  />
                </Card>

                {searchResults.length > 0 && (
                  <Card title="Search Results">
                    <Table
                      columns={searchColumns}
                      dataSource={searchResults}
                      rowKey={(record) => record.document.metadata.document_id}
                      pagination={false}
                    />
                  </Card>
                )}

                {insights && (
                  <Card title="Insights" className="insights-section">
                    <div style={{ whiteSpace: 'pre-wrap' }}>{insights}</div>
                  </Card>
                )}
              </TabPane>

              <TabPane tab="Analytics" key="analytics">
                <Row gutter={16}>
                  <Col span={8}>
                    <Card className="analytics-card">
                      <Statistic
                        title="Total Documents"
                        value={analytics.total_documents || 0}
                        className="analytics-number"
                      />
                    </Card>
                  </Col>
                  <Col span={8}>
                    <Card className="analytics-card">
                      <Statistic
                        title="Collection Health"
                        value={analytics.collection_health || 'Unknown'}
                        className="analytics-number"
                      />
                    </Card>
                  </Col>
                  <Col span={8}>
                    <Card className="analytics-card">
                      <Button onClick={fetchAnalytics} loading={loading}>
                        Refresh Analytics
                      </Button>
                    </Card>
                  </Col>
                </Row>

                {analytics.document_types && Object.keys(analytics.document_types).length > 0 && (
                  <Card title="Document Types Distribution" style={{ marginTop: 24 }}>
                    <Row gutter={16}>
                      {Object.entries(analytics.document_types).map(([type, count]) => (
                        <Col span={6} key={type}>
                          <Card size="small">
                            <Statistic
                              title={type.replace('_', ' ').toUpperCase()}
                              value={count}
                            />
                          </Card>
                        </Col>
                      ))}
                    </Row>
                  </Card>
                )}
              </TabPane>
            </Tabs>
          </Content>
        </Layout>
      </Layout>
    </Layout>
  );
}

export default App;
