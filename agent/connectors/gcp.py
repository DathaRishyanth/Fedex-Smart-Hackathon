"""Stub behind the same interface. Not implemented and not tested against GCP.
Planned mapping (read-only IAM roles only):
  runs         -> BigQuery INFORMATION_SCHEMA.JOBS (referenced_tables, destination_table); roles/bigquery.resourceViewer
  logs         -> Cloud Logging entries.list; roles/logging.viewer
  metrics      -> Cloud Monitoring timeSeries.list; roles/monitoring.viewer
  orchestrator -> Composer/Airflow REST GET endpoints only
  git, config  -> read-only repository token; Cloud Audit Logs
"""
from agent.connectors.base import Connector

class GCPConnector(Connector):
    def _fetch(self, source, params):
        raise NotImplementedError(f"GCP source '{source}' is not implemented yet")
