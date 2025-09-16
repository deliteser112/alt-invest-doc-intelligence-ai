"""Monitoring and observability service for the platform."""

import logging
import time
from datetime import datetime
from typing import Dict, Any, Optional
from dataclasses import dataclass
from collections import defaultdict, deque
import asyncio

logger = logging.getLogger(__name__)


@dataclass
class Metric:
    """A metric measurement."""
    name: str
    value: float
    timestamp: datetime
    tags: Dict[str, str] = None


@dataclass
class HealthStatus:
    """Health status of a service."""
    service_name: str
    status: str  # healthy, degraded, unhealthy
    last_check: datetime
    error_message: Optional[str] = None
    response_time_ms: Optional[float] = None


class MonitoringService:
    """Service for monitoring platform health and performance."""
    
    def __init__(self):
        """Initialize monitoring service."""
        self.metrics_history = defaultdict(lambda: deque(maxlen=1000))
        self.health_status = {}
        self.alert_thresholds = {
            "response_time_ms": 5000,
            "error_rate": 0.1,
            "memory_usage_percent": 80
        }
    
    def record_metric(self, name: str, value: float, tags: Dict[str, str] = None):
        """Record a metric measurement."""
        metric = Metric(
            name=name,
            value=value,
            timestamp=datetime.utcnow(),
            tags=tags or {}
        )
        self.metrics_history[name].append(metric)
        logger.debug(f"Recorded metric {name}: {value}")
    
    def record_timing(self, operation: str, duration_ms: float, tags: Dict[str, str] = None):
        """Record timing metric for an operation."""
        self.record_metric(f"{operation}_duration_ms", duration_ms, tags)
    
    def record_error(self, operation: str, error_type: str, tags: Dict[str, str] = None):
        """Record an error occurrence."""
        self.record_metric(f"{operation}_errors", 1, {**tags or {}, "error_type": error_type})
    
    def update_health_status(self, service_name: str, status: str, 
                           error_message: str = None, response_time_ms: float = None):
        """Update health status of a service."""
        self.health_status[service_name] = HealthStatus(
            service_name=service_name,
            status=status,
            last_check=datetime.utcnow(),
            error_message=error_message,
            response_time_ms=response_time_ms
        )
        logger.info(f"Health status updated for {service_name}: {status}")
    
    def get_health_summary(self) -> Dict[str, Any]:
        """Get overall health summary."""
        if not self.health_status:
            return {"overall_status": "unknown", "services": {}}
        
        # Determine overall status
        statuses = [status.status for status in self.health_status.values()]
        if all(status == "healthy" for status in statuses):
            overall_status = "healthy"
        elif any(status == "unhealthy" for status in statuses):
            overall_status = "unhealthy"
        else:
            overall_status = "degraded"
        
        return {
            "overall_status": overall_status,
            "services": {
                name: {
                    "status": status.status,
                    "last_check": status.last_check.isoformat(),
                    "error_message": status.error_message,
                    "response_time_ms": status.response_time_ms
                }
                for name, status in self.health_status.items()
            }
        }
    
    def get_metrics_summary(self, time_window_minutes: int = 60) -> Dict[str, Any]:
        """Get metrics summary for the specified time window."""
        cutoff_time = datetime.utcnow().timestamp() - (time_window_minutes * 60)
        
        summary = {}
        for metric_name, metrics in self.metrics_history.items():
            # Filter metrics within time window
            recent_metrics = [
                m for m in metrics 
                if m.timestamp.timestamp() >= cutoff_time
            ]
            
            if recent_metrics:
                values = [m.value for m in recent_metrics]
                summary[metric_name] = {
                    "count": len(values),
                    "min": min(values),
                    "max": max(values),
                    "avg": sum(values) / len(values),
                    "latest": values[-1] if values else None
                }
        
        return summary
    
    def check_alerts(self) -> list[Dict[str, Any]]:
        """Check for alert conditions."""
        alerts = []
        
        # Check response time alerts
        response_time_metrics = self.metrics_history.get("api_response_time_ms", deque())
        if response_time_metrics:
            latest_response_time = response_time_metrics[-1].value
            if latest_response_time > self.alert_thresholds["response_time_ms"]:
                alerts.append({
                    "type": "high_response_time",
                    "message": f"API response time {latest_response_time}ms exceeds threshold",
                    "severity": "warning",
                    "timestamp": datetime.utcnow().isoformat()
                })
        
        # Check error rate alerts
        error_metrics = self.metrics_history.get("api_errors", deque())
        success_metrics = self.metrics_history.get("api_success", deque())
        
        if error_metrics and success_metrics:
            total_requests = len(error_metrics) + len(success_metrics)
            error_rate = len(error_metrics) / total_requests if total_requests > 0 else 0
            
            if error_rate > self.alert_thresholds["error_rate"]:
                alerts.append({
                    "type": "high_error_rate",
                    "message": f"Error rate {error_rate:.2%} exceeds threshold",
                    "severity": "critical",
                    "timestamp": datetime.utcnow().isoformat()
                })
        
        return alerts
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get performance statistics."""
        stats = {
            "total_metrics": sum(len(metrics) for metrics in self.metrics_history.values()),
            "active_services": len(self.health_status),
            "alerts": self.check_alerts(),
            "uptime": self._calculate_uptime()
        }
        
        return stats
    
    def _calculate_uptime(self) -> Optional[float]:
        """Calculate platform uptime in seconds."""
        # This would typically be tracked from application start
        # For now, return None as we don't track start time
        return None


# Global monitoring service instance
monitoring_service = MonitoringService()
