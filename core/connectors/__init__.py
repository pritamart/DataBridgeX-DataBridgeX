from .mysql import MySQLConnector
from .postgres import PostgresConnector
from .csv import CSVConnector
from .json import JSONConnector
from .mongo import MongoDBConnector

CONNECTOR_REGISTRY = {
    "MySQL": MySQLConnector,
    "Postgres": PostgresConnector,
    "CSV": CSVConnector,
    "JSON": JSONConnector,
    "MongoDB": MongoDBConnector,
}
