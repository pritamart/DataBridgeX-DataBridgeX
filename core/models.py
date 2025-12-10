from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()

CONNECTOR_CHOICES = [
    ("MySQL", "MySQL"),
    ("BigQuery", "BigQuery"),
    ("MSSQL", "MS SQL Server"),
    ("Postgres", "Postgres"),
    ("Redshift", "Redshift"),
    ("S3", "Amazon S3"),
    ("Snowflake", "Snowflake"),
    ("AWSLake", "AWS Datalake"),
    ("Hubspot", "Hubspot"),
    ("DynamoDB", "DynamoDB"),
    ("MongoDB", "MongoDB"),
    ("Dataverse", "Microsoft Dataverse"),
    ("Sheets", "Google Sheets"),
    ("Looker", "Looker"),
    ("JSON", "JSON Files"),
    ("CSV", "CSV Files"),
]

class Connection(models.Model):
    name = models.CharField(max_length=100, unique=True)
    connector_type = models.CharField(max_length=20, choices=CONNECTOR_CHOICES)
    params = models.JSONField(default=dict, help_text="Connection properties (host, port, db, username, password, url, etc.)")
    created_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} ({self.connector_type})"

    class Meta:
        ordering = ["-created_at"]
